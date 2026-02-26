"""JiraAgent — specialized agent for creating and searching Jira tickets.

Exposed as a @tool so the Orchestrator / Decision Policy can invoke it.
"""

from strands import Agent, tool

from settings import get_model
from skills.loader import get_system_prompt
from tools.jira_tools import create_jira_ticket, search_jira_issues


@tool
def jira_agent(
    project_key: str,
    alert_id: str,
    service: str,
    severity: str,
    investigation_summary: str,
    root_cause_hypothesis: str,
    recommended_action: str,
) -> str:
    """Create or update a Jira incident ticket for an alert.

    Args:
        project_key: Jira project key (e.g. 'SRE').
        alert_id: The originating alert identifier.
        service: Affected service name.
        severity: Alert severity level.
        investigation_summary: Full investigation report text.
        root_cause_hypothesis: Orchestrator's best guess at root cause.
        recommended_action: Suggested remediation steps.

    Returns:
        Jira ticket URL and key as a string.
    """
    agent = Agent(
        model=get_model(),
        system_prompt=get_system_prompt("jira"),
        tools=[search_jira_issues, create_jira_ticket],
    )

    prompt = (
        f"Handle incident ticketing for the following alert.\n\n"
        f"Alert ID  : {alert_id}\n"
        f"Service   : {service}\n"
        f"Severity  : {severity}\n"
        f"Project   : {project_key}\n\n"
        f"Root Cause Hypothesis:\n{root_cause_hypothesis}\n\n"
        f"Recommended Action:\n{recommended_action}\n\n"
        f"Investigation Summary:\n{investigation_summary}\n\n"
        f"First search for any existing related tickets, then create a new "
        f"incident ticket if no recent open duplicate exists."
    )

    try:
        response = agent(prompt)
        return str(response)
    except Exception as exc:
        return f"JiraAgent error: {exc}"
