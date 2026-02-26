"""DeployAgent — specialized agent for analyzing recent deployments.

Exposed as a @tool so the Orchestrator can call it like any other function.
"""

from strands import Agent, tool

from settings import get_model
from skills.loader import get_system_prompt
from tools.deploy_tools import check_deploy_status, get_recent_deployments


@tool
def deploy_agent(service: str, environment: str, alert_description: str) -> str:
    """Investigate recent deployments to identify a likely culprit for an alert.

    Args:
        service: The name of the affected service.
        environment: Deployment environment (e.g. 'production').
        alert_description: Brief description of the active alert.

    Returns:
        A structured deployment findings report as a string.
    """
    agent = Agent(
        model=get_model(),
        system_prompt=get_system_prompt("deploy"),
        tools=[get_recent_deployments, check_deploy_status],
    )

    prompt = (
        f"Review recent deployments for service '{service}' in '{environment}'.\n"
        f"Active alert: {alert_description}\n\n"
        f"Fetch recent deployments, check the latest rollout status, "
        f"and determine whether a deployment is the likely cause."
    )

    try:
        response = agent(prompt)
        return str(response)
    except Exception as exc:
        return f"DeployAgent error: {exc}"
