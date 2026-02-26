"""Orchestrator — master SRE agent that coordinates the investigation pipeline.

Flow:
  AlertEvent
    → Orchestrator
      → calls metrics_agent (tool)
      → calls logs_agent    (tool)
      → calls deploy_agent  (tool)
    → synthesizes InvestigationReport
    → returns report for Decision Policy evaluation
"""

import json
from datetime import datetime

from strands import Agent

from agents.deploy_agent import deploy_agent
from agents.logs_agent import logs_agent
from agents.metrics_agent import metrics_agent
from models.alert import AlertEvent
from models.report import DeployFinding, InvestigationReport, LogsFinding, MetricsFinding
from settings import get_model
from skills.loader import get_system_prompt
from skills.tools import SHARABLE_SKILL_TOOLS

def run_orchestrator(alert: AlertEvent) -> InvestigationReport:
    """Run the full SRE investigation pipeline for an alert event.

    Args:
        alert: The incoming AlertEvent to investigate.

    Returns:
        A synthesised InvestigationReport.
    """
    orchestrator = Agent(
        model=get_model(),
        system_prompt=get_system_prompt("orchestrator"),
        tools=[metrics_agent, logs_agent, deploy_agent, *SHARABLE_SKILL_TOOLS],
    )

    prompt = (
        f"A new alert has been triggered. Investigate it fully.\n\n"
        f"{alert.to_context_string()}\n\n"
        f"Use all three specialist agents, then return the JSON report."
    )

    raw_response = str(orchestrator(prompt))

    # Parse the JSON the orchestrator returns and map it to our report model.
    try:
        # Extract JSON block if the model wrapped it in markdown fences.
        json_str = raw_response
        if "```" in json_str:
            json_str = json_str.split("```")[1]
            if json_str.startswith("json"):
                json_str = json_str[4:]

        data = json.loads(json_str.strip())

        report = InvestigationReport(
            alert_id=alert.alert_id,
            service=alert.service,
            environment=alert.environment,
            severity=alert.severity.value,
            metrics=MetricsFinding(
                summary=data.get("metrics_summary", ""),
                anomalies=data.get("metrics_anomalies", []),
                raw=raw_response,
            ),
            logs=LogsFinding(
                summary=data.get("logs_summary", ""),
                error_patterns=data.get("logs_error_patterns", []),
                raw=raw_response,
            ),
            deploy=DeployFinding(
                summary=data.get("deploy_summary", ""),
                likely_culprit=data.get("deploy_likely_culprit"),
                raw=raw_response,
            ),
            root_cause_hypothesis=data.get("root_cause_hypothesis", ""),
            recommended_action=data.get("recommended_action", ""),
            confidence=data.get("confidence", "low"),
        )
    except (json.JSONDecodeError, KeyError):
        # Fallback: store the raw text and flag low confidence.
        report = InvestigationReport(
            alert_id=alert.alert_id,
            service=alert.service,
            environment=alert.environment,
            severity=alert.severity.value,
            root_cause_hypothesis="Unable to parse orchestrator response.",
            recommended_action="Manual review required.",
            confidence="low",
        )
        report.metrics = MetricsFinding(summary=raw_response, raw=raw_response)

    return report
