"""Decision Policy — evaluates the InvestigationReport and decides next actions.

The policy runs after the Orchestrator produces an InvestigationReport.
It decides whether to:
  - AUTO_REMEDIATE  : trigger automated rollback / fix
  - CREATE_TICKET   : create a Jira ticket and page on-call
  - MONITOR         : watch and re-evaluate (low confidence / low severity)
  - ESCALATE        : page management + create P1 ticket
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from models.alert import AlertSeverity
from models.report import InvestigationReport


class PolicyAction(str, Enum):
    AUTO_REMEDIATE = "auto_remediate"
    CREATE_TICKET = "create_ticket"
    MONITOR = "monitor"
    ESCALATE = "escalate"


@dataclass
class DecisionOutcome:
    action: PolicyAction
    reason: str
    create_jira: bool
    jira_project_key: str = "SRE"
    jira_priority: str = "High"
    notify_oncall: bool = False
    metadata: dict = field(default_factory=dict)


class DecisionPolicy:
    """Rule-based decision policy for SRE alert remediation.

    Rules are evaluated in priority order; the first matching rule wins.
    Replace or extend `_rules` with ML-based scoring if desired.
    """

    SEVERITY_WEIGHT: dict[str, int] = {
        AlertSeverity.CRITICAL: 4,
        AlertSeverity.HIGH: 3,
        AlertSeverity.MEDIUM: 2,
        AlertSeverity.LOW: 1,
    }

    CONFIDENCE_WEIGHT: dict[str, int] = {
        "high": 3,
        "medium": 2,
        "low": 1,
    }

    def evaluate(self, report: InvestigationReport) -> DecisionOutcome:
        """Evaluate an InvestigationReport and return a DecisionOutcome.

        Args:
            report: The synthesised investigation report from the Orchestrator.

        Returns:
            A DecisionOutcome prescribing the next action.
        """
        sev_score = self.SEVERITY_WEIGHT.get(report.severity, 1)
        conf_score = self.CONFIDENCE_WEIGHT.get(report.confidence, 1)
        has_culprit = bool(
            report.deploy and report.deploy.likely_culprit
            and report.deploy.likely_culprit.lower() != "none"
        )

        # Rule 1 — ESCALATE: critical severity + high confidence
        if sev_score >= 4 and conf_score >= 3:
            return DecisionOutcome(
                action=PolicyAction.ESCALATE,
                reason=(
                    f"Critical severity with high-confidence root cause "
                    f"({report.root_cause_hypothesis[:120]}). "
                    f"Escalating to management and creating P1 ticket."
                ),
                create_jira=True,
                jira_project_key="SRE",
                jira_priority="Critical",
                notify_oncall=True,
            )

        # Rule 2 — AUTO_REMEDIATE: clear deployment culprit + high/medium confidence
        if has_culprit and conf_score >= 2 and sev_score >= 3:
            return DecisionOutcome(
                action=PolicyAction.AUTO_REMEDIATE,
                reason=(
                    f"Deployment '{report.deploy.likely_culprit}' identified as culprit "
                    f"with {report.confidence} confidence. "
                    f"Triggering automated rollback."
                ),
                create_jira=True,
                jira_project_key="SRE",
                jira_priority="High",
                notify_oncall=True,
                metadata={"rollback_target": report.deploy.likely_culprit},
            )

        # Rule 3 — CREATE_TICKET: medium/high severity, any confidence
        if sev_score >= 2 and conf_score >= 1:
            return DecisionOutcome(
                action=PolicyAction.CREATE_TICKET,
                reason=(
                    f"{report.severity.upper()} severity alert requires human review. "
                    f"Creating Jira ticket for on-call team."
                ),
                create_jira=True,
                jira_project_key="SRE",
                jira_priority="Medium" if sev_score == 2 else "High",
                notify_oncall=sev_score >= 3,
            )

        # Rule 4 — MONITOR: low severity / low confidence → watch and wait
        return DecisionOutcome(
            action=PolicyAction.MONITOR,
            reason=(
                f"Low severity ({report.severity}) and/or low confidence "
                f"({report.confidence}). Monitoring without immediate action."
            ),
            create_jira=False,
            notify_oncall=False,
        )
