"""Log-aggregation tooling for the LogsAgent.

When LOKI_URL is set the tools perform real LogQL queries against Loki.
Otherwise they fall back to static stubs.
"""

from __future__ import annotations

import os
import time

from strands import tool

LOKI_URL = os.getenv("LOKI_URL", "").rstrip("/")


# ── Helpers ────────────────────────────────────────────────────────────────────

def _loki_query(logql: str, window_minutes: int, limit: int = 20) -> list[str]:
    """Run a Loki query_range and return a list of log line strings."""
    import requests

    end_ns = int(time.time() * 1e9)
    start_ns = int((time.time() - window_minutes * 60) * 1e9)
    try:
        resp = requests.get(
            f"{LOKI_URL}/loki/api/v1/query_range",
            params={
                "query": logql,
                "start": start_ns,
                "end": end_ns,
                "limit": limit,
                "direction": "backward",
            },
            timeout=10,
        )
        resp.raise_for_status()
        streams = resp.json().get("data", {}).get("result", [])
        lines: list[str] = []
        for stream in streams:
            for _, line in stream.get("values", []):
                lines.append(line)
        return lines
    except Exception as exc:
        return [f"loki query error: {exc}"]


# ── Tools ──────────────────────────────────────────────────────────────────────

@tool
def search_logs(service: str, query: str, window_minutes: int = 30) -> str:
    """Search application logs for a service matching the given query.

    Args:
        service: Name of the service whose logs to search.
        query: Free-text search string (case-insensitive substring match).
        window_minutes: Look-back window in minutes.

    Returns:
        Relevant log lines as a formatted string.
    """
    if LOKI_URL:
        # Loki label selectors: try both `app` and `service` labels
        logql = f'{{app="{service}"}} |= `{query}`'
        lines = _loki_query(logql, window_minutes, limit=30)

        if not lines or (len(lines) == 1 and "error" in lines[0]):
            # Fallback: try the `service` label
            logql = f'{{service="{service}"}} |= `{query}`'
            lines = _loki_query(logql, window_minutes, limit=30)

        count = len([l for l in lines if "error" not in l.lower()])
        sample = lines[:5]
        return (
            f"[loki] service={service} query='{query}' window={window_minutes}m | "
            f"Found {len(lines)} lines. "
            + " | ".join(sample)
        )

    # ── Stub ──────────────────────────────────────────────────────────────────
    return (
        f"[logs-stub] service={service} query='{query}' window={window_minutes}m | "
        f"Found 342 matching lines. "
        f"Sample: 'ERROR NullPointerException at OrderService.process():142', "
        f"'ERROR DB connection timeout after 5000ms', "
        f"'WARN High memory pressure detected (85%)'"
    )


@tool
def get_error_patterns(service: str, window_minutes: int = 30) -> str:
    """Extract and rank recurring error patterns from service logs.

    Args:
        service: Name of the service to analyze.
        window_minutes: Look-back window in minutes.

    Returns:
        Top error patterns ranked by occurrence count.
    """
    if LOKI_URL:
        logql = f'{{app="{service}"}} |= `"level":"error"`'
        lines = _loki_query(logql, window_minutes, limit=100)

        if not lines or (len(lines) == 1 and "error" in lines[0].lower() and "loki" in lines[0].lower()):
            logql = f'{{service="{service}"}} |~ `(?i)error|exception|timeout`'
            lines = _loki_query(logql, window_minutes, limit=100)

        # Naive pattern ranking: count lines containing key terms
        patterns: dict[str, int] = {}
        keywords = ["NullPointerException", "timeout", "503", "OOM", "connection refused", "panic"]
        for line in lines:
            for kw in keywords:
                if kw.lower() in line.lower():
                    patterns[kw] = patterns.get(kw, 0) + 1

        if patterns:
            ranked = sorted(patterns.items(), key=lambda x: -x[1])
            pattern_str = ", ".join(f"#{i+1} ({cnt}x): {pat}" for i, (pat, cnt) in enumerate(ranked[:5]))
        else:
            pattern_str = f"No structured error patterns found in {len(lines)} lines"

        return (
            f"[loki] service={service} window={window_minutes}m | "
            f"Total error lines: {len(lines)}. Patterns: {pattern_str}"
        )

    # ── Stub ──────────────────────────────────────────────────────────────────
    return (
        f"[error-patterns-stub] service={service} window={window_minutes}m | "
        f"#1 (187x): NullPointerException in OrderService.process(), "
        f"#2 (94x): DB connection timeout, "
        f"#3 (61x): External payment-gateway HTTP 503"
    )
