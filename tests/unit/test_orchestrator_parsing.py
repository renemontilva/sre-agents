"""Unit tests for the JSON parsing logic inside run_orchestrator().

AI agent testing principle: isolate the LLM response parsing from
actual LLM calls by mocking strands.Agent to return controlled strings.

Covers:
  - Valid JSON response → correct InvestigationReport
  - JSON wrapped in markdown fences → still parsed correctly
  - Invalid / non-JSON response → graceful fallback report
  - Missing optional fields → safe defaults
  - Null deploy_likely_culprit → preserved as None
"""

import json
from unittest.mock import MagicMock, patch

import pytest

from models.alert import AlertEvent, AlertSeverity
from models.report import InvestigationReport
from tests.conftest import VALID_ORCHESTRATOR_JSON


@pytest.fixture
def sample_alert():
    return AlertEvent(
        alert_id="alert-001",
        title="High Error Rate",
        severity=AlertSeverity.CRITICAL,
        service="order-service",
        environment="production",
        description="Error rate exceeded 5%",
    )


def _mock_orchestrator_agent(response_text: str):
    """Return a context manager that patches agents.orchestrator.Agent to respond
    with response_text when called."""
    mock_agent_instance = MagicMock()
    mock_agent_instance.return_value = response_text

    mock_agent_class = MagicMock(return_value=mock_agent_instance)
    return patch("agents.orchestrator.Agent", mock_agent_class)


# ── Happy path ────────────────────────────────────────────────────────────────

class TestOrchestratorParsingHappyPath:
    def test_valid_json_returns_investigation_report(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert isinstance(report, InvestigationReport)

    def test_report_contains_alert_id(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.alert_id == sample_alert.alert_id

    def test_report_contains_service(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.service == sample_alert.service

    def test_report_root_cause_hypothesis(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.root_cause_hypothesis == VALID_ORCHESTRATOR_JSON["root_cause_hypothesis"]

    def test_report_recommended_action(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.recommended_action == VALID_ORCHESTRATOR_JSON["recommended_action"]

    def test_report_confidence(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.confidence == "high"

    def test_metrics_summary_parsed(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.metrics is not None
        assert report.metrics.summary == VALID_ORCHESTRATOR_JSON["metrics_summary"]

    def test_metrics_anomalies_parsed(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.metrics.anomalies == VALID_ORCHESTRATOR_JSON["metrics_anomalies"]

    def test_logs_summary_parsed(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.logs is not None
        assert report.logs.summary == VALID_ORCHESTRATOR_JSON["logs_summary"]

    def test_deploy_culprit_parsed(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent(json.dumps(VALID_ORCHESTRATOR_JSON)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.deploy is not None
        assert report.deploy.likely_culprit == VALID_ORCHESTRATOR_JSON["deploy_likely_culprit"]


# ── Markdown-fenced JSON ───────────────────────────────────────────────────────

class TestMarkdownFencedJSON:
    def test_json_in_backtick_fence_parsed(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        fenced = f"```\n{json.dumps(VALID_ORCHESTRATOR_JSON)}\n```"
        with _mock_orchestrator_agent(fenced):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert isinstance(report, InvestigationReport)
        assert report.confidence == "high"

    def test_json_in_json_fence_parsed(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        fenced = f"```json\n{json.dumps(VALID_ORCHESTRATOR_JSON)}\n```"
        with _mock_orchestrator_agent(fenced):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.root_cause_hypothesis == VALID_ORCHESTRATOR_JSON["root_cause_hypothesis"]


# ── Null culprit ───────────────────────────────────────────────────────────────

class TestNullCulprit:
    def test_null_culprit_becomes_none(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        payload = {**VALID_ORCHESTRATOR_JSON, "deploy_likely_culprit": None}
        with _mock_orchestrator_agent(json.dumps(payload)):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.deploy.likely_culprit is None


# ── Fallback on invalid JSON ───────────────────────────────────────────────────

class TestInvalidJSONFallback:
    def test_invalid_json_returns_report_not_exception(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent("This is plain English, not JSON."):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert isinstance(report, InvestigationReport)

    def test_fallback_report_has_low_confidence(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent("not json at all"):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.confidence == "low"

    def test_fallback_report_preserves_alert_id(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent("invalid response"):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.alert_id == sample_alert.alert_id

    def test_fallback_report_preserves_service(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        with _mock_orchestrator_agent("{}"):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert report.service == sample_alert.service

    def test_empty_json_object_handled(self, sample_alert):
        from agents.orchestrator import run_orchestrator

        # Empty JSON is technically valid but missing all fields → safe defaults
        with _mock_orchestrator_agent("{}"):
            with patch("agents.orchestrator.get_model"):
                report = run_orchestrator(sample_alert)

        assert isinstance(report, InvestigationReport)
        assert report.confidence in ("low", "medium", "high")
