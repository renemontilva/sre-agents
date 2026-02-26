"""Jira integration tooling for the JiraAgent.

When JIRA_URL is set the tools call the real (or WireMock-simulated) Jira
REST API.  Otherwise they fall back to static stubs.
"""

from __future__ import annotations

import os

from strands import tool

JIRA_URL = os.getenv("JIRA_URL", "").rstrip("/")
JIRA_AUTH = (
    os.getenv("JIRA_USER", "sre-agent"),
    os.getenv("JIRA_TOKEN", "simulated-token"),
)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _jira_post(path: str, payload: dict) -> dict:
    import requests

    resp = requests.post(
        f"{JIRA_URL}{path}",
        json=payload,
        auth=JIRA_AUTH,
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def _jira_get_search(path: str, payload: dict) -> dict:
    import requests

    resp = requests.post(
        f"{JIRA_URL}{path}",
        json=payload,
        auth=JIRA_AUTH,
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


# ── Tools ──────────────────────────────────────────────────────────────────────

@tool
def create_jira_ticket(
    project_key: str,
    summary: str,
    description: str,
    issue_type: str = "Incident",
    priority: str = "High",
    labels: list[str] | None = None,
) -> str:
    """Create a new Jira issue for an incident or remediation task.

    Args:
        project_key: Jira project key (e.g. 'SRE', 'OPS').
        summary: Short one-line summary for the ticket title.
        description: Full issue description (supports Jira markdown).
        issue_type: Issue type (e.g. 'Incident', 'Bug', 'Task').
        priority: Priority level ('Critical', 'High', 'Medium', 'Low').
        labels: Optional list of labels to attach.

    Returns:
        Created ticket URL and key as a string.
    """
    if JIRA_URL:
        payload: dict = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary[:255],
                "description": description,
                "issuetype": {"name": issue_type},
                "priority": {"name": priority},
            }
        }
        if labels:
            payload["fields"]["labels"] = labels

        try:
            data = _jira_post("/rest/api/2/issue", payload)
            key = data.get("key", "UNKNOWN")
            url = f"{JIRA_URL}/browse/{key}"
            return (
                f"[jira] Created {key} ({issue_type}, {priority}): {url} — '{summary[:60]}'"
            )
        except Exception as exc:
            return f"[jira] Error creating ticket: {exc}"

    # ── Stub ──────────────────────────────────────────────────────────────────
    label_str = ", ".join(labels or [])
    return (
        f"[jira-stub] project={project_key} type={issue_type} priority={priority} "
        f"labels=[{label_str}] | "
        f"key={project_key}-4217 url=https://jira.example.com/browse/{project_key}-4217 "
        f"summary='{summary[:60]}'"
    )


@tool
def search_jira_issues(project_key: str, query: str, max_results: int = 5) -> str:
    """Search Jira for existing issues related to a service or error pattern.

    Args:
        project_key: Jira project key to scope the search.
        query: Free-text or JQL query string.
        max_results: Maximum number of results to return.

    Returns:
        Matching Jira issues as a formatted string.
    """
    if JIRA_URL:
        jql = (
            f'project = "{project_key}" AND text ~ "{query}" '
            f'AND status != Resolved ORDER BY created DESC'
        )
        payload = {"jql": jql, "maxResults": max_results, "fields": ["summary", "status", "priority"]}

        try:
            data = _jira_get_search("/rest/api/2/search", payload)
            issues = data.get("issues", [])
            total = data.get("total", 0)
            if not issues:
                return f"[jira] No existing issues found for query '{query}' in {project_key}"
            parts = []
            for iss in issues:
                key = iss["key"]
                summary = iss["fields"]["summary"]
                status = iss["fields"]["status"]["name"]
                parts.append(f"{key} ({status}): {summary}")
            return (
                f"[jira] Found {total} issues (showing {len(issues)}): "
                + " | ".join(parts)
            )
        except Exception as exc:
            return f"[jira] Error searching issues: {exc}"

    # ── Stub ──────────────────────────────────────────────────────────────────
    return (
        f"[jira-stub] project={project_key} query='{query}' max={max_results} | "
        f"Found 2 related issues: "
        f"{project_key}-4198 (Open) 'OrderService latency spike', "
        f"{project_key}-4102 (Resolved) 'Payment gateway 503 errors'"
    )
