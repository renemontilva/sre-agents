"""Prometheus / metrics-backend tooling for the MetricsAgent.

When PROMETHEUS_URL is set the tools perform real Prometheus instant queries.
Otherwise they fall back to static stubs (useful for local dev without Docker).
"""

from __future__ import annotations

import os
import time
from typing import Any

from strands import tool

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "").rstrip("/")


# ── Helpers ────────────────────────────────────────────────────────────────────

def _prom_query(promql: str) -> str:
    """Run an instant Prometheus query; return a compact result string."""
    import requests

    try:
        resp = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": promql},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json().get("data", {}).get("result", [])
        if not data:
            return "no data returned"
        lines = []
        for item in data[:10]:
            metric = item.get("metric", {})
            value = item.get("value", [None, "N/A"])[1]
            label_str = ", ".join(f"{k}={v}" for k, v in metric.items() if k != "__name__")
            lines.append(f"{label_str or '(scalar)'} = {value}")
        return " | ".join(lines)
    except Exception as exc:
        return f"prometheus query error: {exc}"


def _prom_range_query(promql: str, window_minutes: int) -> str:
    """Run a range query and return a summary of min/max/last values."""
    import requests

    end_ts = int(time.time())
    start_ts = end_ts - window_minutes * 60
    try:
        resp = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query_range",
            params={
                "query": promql,
                "start": start_ts,
                "end": end_ts,
                "step": max(15, window_minutes * 60 // 40),
            },
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("data", {}).get("result", [])
        if not results:
            return "no range data"
        summaries = []
        for series in results[:5]:
            values = [float(v[1]) for v in series.get("values", []) if v[1] != "NaN"]
            if values:
                summaries.append(
                    f"min={min(values):.4f} max={max(values):.4f} last={values[-1]:.4f}"
                )
        return " | ".join(summaries) or "no numeric values"
    except Exception as exc:
        return f"prometheus range query error: {exc}"


# ── Tools ──────────────────────────────────────────────────────────────────────

@tool
def query_metrics(service: str, metric_name: str, window_minutes: int = 30) -> str:
    """Query time-series metrics for a service over the given window.

    Args:
        service: Name of the service to query.
        metric_name: Metric to inspect (e.g. 'error_rate', 'cpu_usage', 'latency').
        window_minutes: Look-back window in minutes.

    Returns:
        JSON-like string with metric data points.
    """
    if PROMETHEUS_URL:
        # Map friendly metric names to PromQL expressions
        promql_map: dict[str, str] = {
            "error_rate": (
                f'rate(http_requests_total{{job="{service}",status=~"5.."}}[{window_minutes}m])'
                f' / rate(http_requests_total{{job="{service}"}}[{window_minutes}m])'
            ),
            "request_rate": f'rate(http_requests_total{{job="{service}"}}[{window_minutes}m])',
            "latency_p99": (
                f'histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{{job="{service}"}}[{window_minutes}m]))'
            ),
            "latency_p95": (
                f'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{{job="{service}"}}[{window_minutes}m]))'
            ),
            "latency_p50": (
                f'histogram_quantile(0.50, rate(http_request_duration_seconds_bucket{{job="{service}"}}[{window_minutes}m]))'
            ),
        }
        promql = promql_map.get(
            metric_name,
            f'{{job="{service}",__name__=~".*{metric_name}.*"}}',
        )
        result = _prom_range_query(promql, window_minutes)
        return f"[prometheus] service={service} metric={metric_name} window={window_minutes}m | {result}"

    # ── Stub ──────────────────────────────────────────────────────────────────
    return (
        f"[metrics-stub] service={service} metric={metric_name} window={window_minutes}m | "
        f"p50=45ms p95=320ms p99=850ms error_rate=4.2% cpu=78% mem=62%"
    )


@tool
def get_metric_anomalies(service: str, window_minutes: int = 60) -> str:
    """Detect metric anomalies for a service using statistical thresholds.

    Args:
        service: Name of the service to analyze.
        window_minutes: Look-back window in minutes.

    Returns:
        List of detected anomalies as a formatted string.
    """
    if PROMETHEUS_URL:
        anomalies: list[str] = []

        # Error rate > 5 %
        err = _prom_query(
            f'rate(http_requests_total{{job="{service}",status=~"5.."}}[5m])'
            f' / rate(http_requests_total{{job="{service}"}}[5m]) > 0.05'
        )
        if "no data" not in err and "error" not in err:
            anomalies.append(f"HIGH ERROR RATE: {err}")

        # P99 > 500 ms
        lat = _prom_query(
            f'histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{{job="{service}"}}[5m])) > 0.5'
        )
        if "no data" not in lat and "error" not in lat:
            anomalies.append(f"HIGH P99 LATENCY: {lat}")

        if not anomalies:
            return f"[prometheus] service={service} | No anomalies detected"
        return f"[prometheus] service={service} | " + "; ".join(anomalies)

    # ── Stub ──────────────────────────────────────────────────────────────────
    return (
        f"[anomalies-stub] service={service} window={window_minutes}m | "
        f"ANOMALY: error_rate spike at T-15m (4.2% vs baseline 0.3%), "
        f"ANOMALY: p99 latency spike at T-15m (850ms vs baseline 120ms)"
    )
