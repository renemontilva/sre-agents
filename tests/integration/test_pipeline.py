"""Integration tests for the full handle_alert() pipeline.

AI agent testing principle: mock the LLM boundary (run_orchestrator and
jira_agent) and verify that business logic around Decision Policy routing,
Jira invocation, and error handling is correct.

Scenarios tested:
  ESCALATE    → critical + high confidence → jira_agent called
  AUTO_REMEDIATE → deploy culprit + high/medium → jira_agent called
  CREATE_TICKET → medium/high severity → jira_agent called
  MONITOR     → low severity → jira_agent NOT called
  Error path  → orchestrator returns low-confidence fallback report
"""

import json
from io import StringIO
from unittest.mock import MagicMock, patch, call

import pytest

from models.alert import AlertEvent, AlertSeverity
from models.report import DeployFinding, InvestigationReport, LogsFinding, MetricsFinding
from tests.conftest import VALID_ORCHESTRATOR_JSON


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def critical_alert():
    return AlertEvent(
        alert_id="ALERT-CRIT-001",
        title="Critical: High Error Rate",
        severity=AlertSeverity.CRITICAL,
        service="order-service",
        environment="production",
        description="Error rate 4.2% for 15 minutes",
    )


@pytest.fixture
def low_alert():
    return AlertEvent(
        alert_id="ALERT-LOW-001",
        title="Low: Memory pressure",
        severity=AlertSeverity.LOW,
        service="cache-service",
        environment="staging",
        description="Memory at 70%",
    )


@pytest.fixture
def high_alert_with_culprit():
    return AlertEvent(
        alert_id="ALERT-HIGH-001",
        title="High: Payment latency",
        severity=AlertSeverity.HIGH,
        service="payment-service",
        environment="production",
        description="P99 latency 820ms",
    )


def _make_report(alert, confidence="high", culprit="v2.4.1"):
    deploy = DeployFinding(
        summary="Recent deploy found",
        likely_culprit=culprit,
        raw="",
    ) if culprit else None
    return InvestigationReport(
        alert_id=alert.alert_id,
        service=alert.service,
        environment=alert.environment,
        severity=alert.severity.value,
        metrics=MetricsFinding(summary="Metrics summary", raw=""),
        logs=LogsFinding(summary="Logs summary", raw=""),
        deploy=deploy,
        root_cause_hypothesis="Faulty deployment",
        recommended_action="Rollback",
        confidence=confidence,
    )


# ── ESCALATE path ─────────────────────────────────────────────────────────────

class TestEscalatePath:
    def test_jira_agent_called_on_escalate(self, critical_alert):
        report = _make_report(critical_alert, confidence="high")
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent", return_value="Created SRE-999") as mock_jira:
                from main import handle_alert
                handle_alert(critical_alert)
        mock_jira.assert_called_once()

    def test_jira_agent_receives_correct_project_key(self, critical_alert):
        report = _make_report(critical_alert, confidence="high")
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent", return_value="Created SRE-999") as mock_jira:
                from main import handle_alert
                handle_alert(critical_alert)
        call_kwargs = mock_jira.call_args[1]
        assert call_kwargs.get("project_key") == "SRE"

    def test_jira_agent_receives_alert_id(self, critical_alert):
        report = _make_report(critical_alert, confidence="high")
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent", return_value="ok") as mock_jira:
                from main import handle_alert
                handle_alert(critical_alert)
        call_kwargs = mock_jira.call_args[1]
        assert call_kwargs.get("alert_id") == critical_alert.alert_id

    def test_jira_agent_receives_root_cause(self, critical_alert):
        report = _make_report(critical_alert, confidence="high")
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent", return_value="ok") as mock_jira:
                from main import handle_alert
                handle_alert(critical_alert)
        call_kwargs = mock_jira.call_args[1]
        assert call_kwargs.get("root_cause_hypothesis") == report.root_cause_hypothesis


# ── AUTO_REMEDIATE path ───────────────────────────────────────────────────────

class TestAutoRemediatePath:
    def test_jira_agent_called_on_auto_remediate(self, high_alert_with_culprit):
        report = _make_report(high_alert_with_culprit, confidence="medium", culprit="v2.4.1")
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent", return_value="Created SRE-888") as mock_jira:
                from main import handle_alert
                handle_alert(high_alert_with_culprit)
        mock_jira.assert_called_once()

    def test_auto_remediate_passes_investigation_summary(self, high_alert_with_culprit):
        report = _make_report(high_alert_with_culprit, confidence="medium", culprit="v2.4.1")
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent", return_value="ok") as mock_jira:
                from main import handle_alert
                handle_alert(high_alert_with_culprit)
        call_kwargs = mock_jira.call_args[1]
        assert "investigation_summary" in call_kwargs
        assert len(call_kwargs["investigation_summary"]) > 0


# ── CREATE_TICKET path ────────────────────────────────────────────────────────

class TestCreateTicketPath:
    def test_jira_agent_called_for_medium_severity(self):
        alert = AlertEvent(
            alert_id="ALERT-MED-001",
            title="Medium alert",
            severity=AlertSeverity.MEDIUM,
            service="auth-service",
            environment="production",
            description="Elevated latency",
        )
        report = _make_report(alert, confidence="low", culprit=None)
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent", return_value="Created SRE-777") as mock_jira:
                from main import handle_alert
                handle_alert(alert)
        mock_jira.assert_called_once()


# ── MONITOR path ──────────────────────────────────────────────────────────────

class TestMonitorPath:
    def test_jira_agent_not_called_on_monitor(self, low_alert):
        report = _make_report(low_alert, confidence="low", culprit=None)
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent") as mock_jira:
                from main import handle_alert
                handle_alert(low_alert)
        mock_jira.assert_not_called()

    def test_pipeline_completes_without_error_on_monitor(self, low_alert):
        report = _make_report(low_alert, confidence="low", culprit=None)
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent"):
                from main import handle_alert
                # Should not raise
                handle_alert(low_alert)


# ── Orchestrator fallback ─────────────────────────────────────────────────────

class TestOrchestratorFallback:
    def test_pipeline_handles_low_confidence_fallback_report(self, critical_alert):
        """When the orchestrator can't parse LLM output it returns a low-confidence
        placeholder. The pipeline should still run without crashing."""
        fallback_report = InvestigationReport(
            alert_id=critical_alert.alert_id,
            service=critical_alert.service,
            environment=critical_alert.environment,
            severity=critical_alert.severity.value,
            root_cause_hypothesis="Unable to parse orchestrator response.",
            recommended_action="Manual review required.",
            confidence="low",
        )
        with patch("main.run_orchestrator", return_value=fallback_report):
            with patch("main.jira_agent", return_value="ok"):
                from main import handle_alert
                handle_alert(critical_alert)  # Must not raise

    def test_low_severity_in_fallback_does_not_call_jira(self, low_alert):
        """A low-severity alert with a fallback report should land on MONITOR."""
        fallback_report = InvestigationReport(
            alert_id=low_alert.alert_id,
            service=low_alert.service,
            environment=low_alert.environment,
            severity=low_alert.severity.value,
            root_cause_hypothesis="Unable to parse orchestrator response.",
            recommended_action="Manual review required.",
            confidence="low",
        )
        with patch("main.run_orchestrator", return_value=fallback_report):
            with patch("main.jira_agent") as mock_jira:
                from main import handle_alert
                handle_alert(low_alert)
        mock_jira.assert_not_called()


# ── Decision Policy action wiring ─────────────────────────────────────────────

class TestPolicyActionWiring:
    """Verify that the correct PolicyAction enum values flow through handle_alert."""

    @pytest.mark.parametrize("severity,confidence,culprit,expected_action", [
        ("critical", "high", None, "ESCALATE"),
        ("high", "medium", "v2.4.1", "AUTO_REMEDIATE"),
        ("medium", "low", None, "CREATE_TICKET"),
        ("low", "low", None, "MONITOR"),
    ])
    def test_correct_action_logged(self, capsys, severity, confidence, culprit, expected_action):
        alert = AlertEvent(
            alert_id="a1",
            title="Test",
            severity=AlertSeverity(severity),
            service="svc",
            environment="production",
            description="desc",
        )
        report = _make_report(alert, confidence=confidence, culprit=culprit)
        with patch("main.run_orchestrator", return_value=report):
            with patch("main.jira_agent", return_value="ok"):
                from main import handle_alert
                handle_alert(alert)
        captured = capsys.readouterr()
        assert expected_action in captured.out
