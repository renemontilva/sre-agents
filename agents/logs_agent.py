"""LogsAgent — specialized agent for analyzing service logs.

Exposed as a @tool so the Orchestrator can call it like any other function.
"""

from strands import Agent, tool

from settings import get_model
from skills.loader import get_system_prompt
from tools.logs_tools import get_error_patterns, search_logs


@tool
def logs_agent(service: str, environment: str, alert_description: str) -> str:
    """Investigate service logs to identify error patterns during an alert.

    Args:
        service: The name of the affected service.
        environment: Deployment environment (e.g. 'production').
        alert_description: Brief description of the active alert.

    Returns:
        A structured log findings report as a string.
    """
    agent = Agent(
        model=get_model(),
        system_prompt=get_system_prompt("logs"),
        tools=[search_logs, get_error_patterns],
    )

    prompt = (
        f"Analyze logs for service '{service}' in '{environment}'.\n"
        f"Active alert: {alert_description}\n\n"
        f"Search for errors and extract recurring patterns, then produce your finding."
    )

    try:
        response = agent(prompt)
        return str(response)
    except Exception as exc:
        return f"LogsAgent error: {exc}"
