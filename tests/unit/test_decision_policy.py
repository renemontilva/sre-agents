"""Unit tests for DecisionPolicy — all 4 rule branches with boundary values.

Scoring reference:
  Severity  : CRITICAL=4, HIGH=3, MEDIUM=2, LOW=1
  Confidence: high=3, medium=2, low=1

Rule priority (first match wins):
  1. ESCALATE       sev >= 4 AND conf >= 3
  2. AUTO_REMEDIATE has_culprit AND conf >= 2 AND sev >= 3
  3. CREATE_TICKET  sev >= 2 AND conf >= 1
  4. MONITOR        (everything else)
"""

import pytest

from models.report import DeployFinding, InvestigationReport
from policies.decision_policy import DecisionPolicy, PolicyAction


# ── Helpers ────────────────────────────────────────────────────────────────────

def _report(severity="low", confidence="low", culprit=None) -> InvestigationReport:
    deploy = None
    if culprit is not None:
        deploy = DeployFinding(summary="recent deploy", likely_culprit=culprit)
    return InvestigationReport(
        alert_id="a1",
        service="svc",
        environment="production",
        severity=severity,
        confidence=confidence,
        root_cause_hypothesis="test hypothesis",
        recommended_action="test action",
        deploy=deploy,
    )


@pytest.fixture
def policy():
    return DecisionPolicy()


# ── Rule 1: ESCALATE ──────────────────────────────────────────────────────────

class TestEscalate:
    def test_critical_high_triggers_escalate(self, policy):
        outcome = policy.evaluate(_report("critical", "high"))
        assert outcome.action == PolicyAction.ESCALATE

    def test_escalate_creates_jira(self, policy):
        outcome = policy.evaluate(_report("critical", "high"))
        assert outcome.create_jira is True

    def test_escalate_notifies_oncall(self, policy):
        outcome = policy.evaluate(_report("critical", "high"))
        assert outcome.notify_oncall is True

    def test_escalate_priority_is_critical(self, policy):
        outcome = policy.evaluate(_report("critical", "high"))
        assert outcome.jira_priority == "Critical"

    def test_escalate_project_key_is_sre(self, policy):
        outcome = policy.evaluate(_report("critical", "high"))
        assert outcome.jira_project_key == "SRE"

    def test_escalate_reason_is_non_empty(self, policy):
        outcome = policy.evaluate(_report("critical", "high"))
        assert len(outcome.reason) > 0

    # Boundary: critical + medium confidence must NOT escalate (conf_score=2 < 3)
    def test_critical_medium_confidence_does_not_escalate(self, policy):
        outcome = policy.evaluate(_report("critical", "medium"))
        assert outcome.action != PolicyAction.ESCALATE

    # Boundary: high + high confidence must NOT escalate (sev_score=3 < 4)
    def test_high_severity_high_confidence_does_not_escalate(self, policy):
        outcome = policy.evaluate(_report("high", "high"))
        assert outcome.action != PolicyAction.ESCALATE


# ── Rule 2: AUTO_REMEDIATE ────────────────────────────────────────────────────

class TestAutoRemediate:
    def test_high_sev_medium_conf_with_culprit(self, policy):
        outcome = policy.evaluate(_report("high", "medium", culprit="v2.4.1"))
        assert outcome.action == PolicyAction.AUTO_REMEDIATE

    def test_high_sev_high_conf_with_culprit(self, policy):
        outcome = policy.evaluate(_report("high", "high", culprit="v2.4.1"))
        assert outcome.action == PolicyAction.AUTO_REMEDIATE

    def test_auto_remediate_includes_rollback_metadata(self, policy):
        outcome = policy.evaluate(_report("high", "medium", culprit="v2.4.1"))
        assert outcome.metadata.get("rollback_target") == "v2.4.1"

    def test_auto_remediate_creates_jira(self, policy):
        outcome = policy.evaluate(_report("high", "medium", culprit="v2.4.1"))
        assert outcome.create_jira is True

    def test_auto_remediate_notifies_oncall(self, policy):
        outcome = policy.evaluate(_report("high", "medium", culprit="v2.4.1"))
        assert outcome.notify_oncall is True

    # critical + medium + culprit: not ESCALATE (conf<3), yes AUTO_REMEDIATE
    def test_critical_medium_conf_with_culprit_auto_remediates(self, policy):
        outcome = policy.evaluate(_report("critical", "medium", culprit="v2.4.1"))
        assert outcome.action == PolicyAction.AUTO_REMEDIATE

    # Boundary: no culprit → no AUTO_REMEDIATE
    def test_no_culprit_does_not_auto_remediate(self, policy):
        outcome = policy.evaluate(_report("high", "medium", culprit=None))
        assert outcome.action != PolicyAction.AUTO_REMEDIATE

    # Boundary: culprit is literal "none" string → treated as falsy
    def test_culprit_none_string_does_not_auto_remediate(self, policy):
        outcome = policy.evaluate(_report("high", "medium", culprit="none"))
        assert outcome.action != PolicyAction.AUTO_REMEDIATE

    # Boundary: culprit present but confidence too low (low=1 < 2)
    def test_low_confidence_with_culprit_does_not_auto_remediate(self, policy):
        outcome = policy.evaluate(_report("high", "low", culprit="v2.4.1"))
        assert outcome.action != PolicyAction.AUTO_REMEDIATE

    # Boundary: culprit present but severity too low (medium=2 < 3 for AUTO_REMEDIATE)
    def test_medium_severity_with_culprit_does_not_auto_remediate(self, policy):
        outcome = policy.evaluate(_report("medium", "medium", culprit="v2.4.1"))
        assert outcome.action != PolicyAction.AUTO_REMEDIATE


# ── Rule 3: CREATE_TICKET ─────────────────────────────────────────────────────

class TestCreateTicket:
    def test_medium_severity_low_confidence(self, policy):
        outcome = policy.evaluate(_report("medium", "low"))
        assert outcome.action == PolicyAction.CREATE_TICKET

    def test_high_severity_low_confidence(self, policy):
        outcome = policy.evaluate(_report("high", "low"))
        assert outcome.action == PolicyAction.CREATE_TICKET

    def test_medium_severity_medium_confidence(self, policy):
        outcome = policy.evaluate(_report("medium", "medium"))
        assert outcome.action == PolicyAction.CREATE_TICKET

    def test_create_ticket_always_creates_jira(self, policy):
        outcome = policy.evaluate(_report("medium", "low"))
        assert outcome.create_jira is True

    def test_medium_severity_sets_medium_jira_priority(self, policy):
        outcome = policy.evaluate(_report("medium", "low"))
        assert outcome.jira_priority == "Medium"

    def test_high_severity_sets_high_jira_priority(self, policy):
        outcome = policy.evaluate(_report("high", "low"))
        assert outcome.jira_priority == "High"

    def test_medium_severity_no_oncall(self, policy):
        # sev_score=2 < 3 → notify_oncall=False
        outcome = policy.evaluate(_report("medium", "low"))
        assert outcome.notify_oncall is False

    def test_high_severity_pages_oncall(self, policy):
        # sev_score=3 >= 3 → notify_oncall=True
        outcome = policy.evaluate(_report("high", "low"))
        assert outcome.notify_oncall is True


# ── Rule 4: MONITOR ────────────────────────────────────────────────────────────

class TestMonitor:
    def test_low_severity_low_confidence(self, policy):
        outcome = policy.evaluate(_report("low", "low"))
        assert outcome.action == PolicyAction.MONITOR

    def test_monitor_does_not_create_jira(self, policy):
        outcome = policy.evaluate(_report("low", "low"))
        assert outcome.create_jira is False

    def test_monitor_does_not_notify_oncall(self, policy):
        outcome = policy.evaluate(_report("low", "low"))
        assert outcome.notify_oncall is False

    def test_monitor_reason_is_non_empty(self, policy):
        outcome = policy.evaluate(_report("low", "low"))
        assert isinstance(outcome.reason, str)
        assert len(outcome.reason) > 0


# ── DecisionOutcome contract ──────────────────────────────────────────────────

class TestDecisionOutcomeContract:
    @pytest.mark.parametrize("sev,conf,culprit", [
        ("critical", "high", None),
        ("high", "medium", "v2.4.1"),
        ("medium", "low", None),
        ("low", "low", None),
    ])
    def test_outcome_always_has_reason(self, policy, sev, conf, culprit):
        outcome = policy.evaluate(_report(sev, conf, culprit))
        assert isinstance(outcome.reason, str)
        assert len(outcome.reason) > 0

    @pytest.mark.parametrize("sev,conf,culprit", [
        ("critical", "high", None),
        ("high", "medium", "v2.4.1"),
        ("medium", "low", None),
        ("low", "low", None),
    ])
    def test_outcome_action_is_valid_enum(self, policy, sev, conf, culprit):
        outcome = policy.evaluate(_report(sev, conf, culprit))
        assert outcome.action in PolicyAction

    def test_weight_tables_cover_all_severities(self):
        from models.alert import AlertSeverity
        for sev in AlertSeverity:
            assert sev in DecisionPolicy.SEVERITY_WEIGHT

    def test_confidence_weight_covers_all_levels(self):
        for level in ("high", "medium", "low"):
            assert level in DecisionPolicy.CONFIDENCE_WEIGHT
