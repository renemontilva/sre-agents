"""SRE Multi-Agent Alert Review System — entrypoint.

Pipeline:
  AlertEvent
    → Orchestrator
        → MetricsAgent (tool)
        → LogsAgent    (tool)
        → DeployAgent  (tool)
    → InvestigationReport
    → DecisionPolicy
        → JiraAgent (tool, if ticket required)
"""

import sys
from datetime import datetime

from agents.jira_agent import jira_agent
from agents.orchestrator import run_orchestrator
from models.alert import AlertEvent, AlertSeverity
from policies.decision_policy import DecisionPolicy, PolicyAction


def handle_alert(alert: AlertEvent) -> None:
    """Run the full SRE pipeline for a single alert event."""
    print("\n" + "=" * 60)
    print("SRE ALERT REVIEW SYSTEM")
    print("=" * 60)
    print(alert.to_context_string())
    print("=" * 60)

    # ------------------------------------------------------------------ #
    # Step 1 — Orchestrator: parallel investigation via sub-agent tools   #
    # ------------------------------------------------------------------ #
    print("\n[1/3] Running Orchestrator (MetricsAgent + LogsAgent + DeployAgent)...")
    report = run_orchestrator(alert)

    print("\n" + report.to_summary())

    # ------------------------------------------------------------------ #
    # Step 2 — Decision Policy                                            #
    # ------------------------------------------------------------------ #
    print("\n[2/3] Evaluating Decision Policy...")
    policy = DecisionPolicy()
    outcome = policy.evaluate(report)

    print(f"\n  Action  : {outcome.action.value.upper()}")
    print(f"  Reason  : {outcome.reason}")
    print(f"  Jira    : {'yes' if outcome.create_jira else 'no'}")
    print(f"  On-call : {'paged' if outcome.notify_oncall else 'not paged'}")

    # ------------------------------------------------------------------ #
    # Step 3 — JiraAgent (conditional)                                    #
    # ------------------------------------------------------------------ #
    if outcome.create_jira:
        print(f"\n[3/3] Running JiraAgent (project={outcome.jira_project_key})...")
        ticket_result = jira_agent(
            project_key=outcome.jira_project_key,
            alert_id=alert.alert_id,
            service=alert.service,
            severity=alert.severity.value,
            investigation_summary=report.to_summary(),
            root_cause_hypothesis=report.root_cause_hypothesis,
            recommended_action=report.recommended_action,
        )
        print(f"\n  {ticket_result}")
    else:
        print("\n[3/3] JiraAgent skipped (policy: MONITOR).")

    print("\n" + "=" * 60)
    print("PIPELINE COMPLETE")
    print("=" * 60 + "\n")


def main() -> None:
    # Example alert — swap this for your real alert source
    # (webhook, SNS, PagerDuty, Prometheus Alertmanager, etc.)
    sample_alert = AlertEvent(
        alert_id="ALERT-20260225-0042",
        title="High error rate on order-service",
        severity=AlertSeverity.HIGH,
        service="order-service",
        environment="production",
        description=(
            "Error rate has exceeded 4% (threshold: 1%) for the past 15 minutes. "
            "P99 latency has risen from 120ms to 850ms. "
            "Multiple NullPointerException and DB connection timeout errors observed."
        ),
        labels={
            "team": "platform",
            "region": "us-east-1",
            "cluster": "prod-eks-01",
        },
        source="prometheus",
        timestamp=datetime.utcnow(),
    )

    handle_alert(sample_alert)


if __name__ == "__main__":
    main()
