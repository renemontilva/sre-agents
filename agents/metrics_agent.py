"""MetricsAgent — specialized agent for analyzing service metrics.

Exposed as a @tool so the Orchestrator can call it like any other function.
"""

from strands import Agent, tool

from settings import get_model
from skills.loader import get_system_prompt
from tools.metrics_tools import get_metric_anomalies, query_metrics


@tool
def metrics_agent(service: str, environment: str, alert_description: str) -> str:
    """Investigate service metrics to identify anomalies during an alert.

    Args:
        service: The name of the affected service.
        environment: Deployment environment (e.g. 'production').
        alert_description: Brief description of the active alert.

    Returns:
        A structured metrics findings report as a string.
    """
    agent = Agent(
        model=get_model(),
        system_prompt=get_system_prompt("metrics"),
        tools=[query_metrics, get_metric_anomalies],
    )

    prompt = (
        f"Investigate metrics for service '{service}' in '{environment}'.\n"
        f"Active alert: {alert_description}\n\n"
        f"Query the most relevant metrics and anomalies, then produce your finding."
    )

    try:
        response = agent(prompt)
        return str(response)
    except Exception as exc:
        return f"MetricsAgent error: {exc}"
