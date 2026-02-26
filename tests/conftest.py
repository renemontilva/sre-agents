"""Shared pytest fixtures for unit and integration tests.

Fixtures here are available to all test files without explicit import.
"""

from datetime import datetime

import pytest

from models.alert import AlertEvent, AlertSeverity
from models.report import DeployFinding, InvestigationReport, LogsFinding, MetricsFinding

# ── Alert fixtures ─────────────────────────────────────────────────────────────


@pytest.fixture
def critical_alert():
    return AlertEvent(
        alert_id="alert-critical-001",
        title="High Error Rate — order-service",
        severity=AlertSeverity.CRITICAL,
        service="order-service",
        environment="production",
        description="Error rate has exceeded 5% threshold for 15 minutes.",
        timestamp=datetime(2024, 1, 15, 10, 30, 0),
        labels={"team": "platform", "region": "us-east-1"},
    )


@pytest.fixture
def high_alert():
    return AlertEvent(
        alert_id="alert-high-001",
        title="Elevated Latency — payment-service",
        severity=AlertSeverity.HIGH,
        service="payment-service",
        environment="production",
        description="P99 latency exceeds 800ms (baseline 120ms).",
        timestamp=datetime(2024, 1, 15, 11, 0, 0),
    )


@pytest.fixture
def low_alert():
    return AlertEvent(
        alert_id="alert-low-001",
        title="Memory pressure — cache-service",
        severity=AlertSeverity.LOW,
        service="cache-service",
        environment="staging",
        description="Memory usage at 70%, below warning threshold.",
        timestamp=datetime(2024, 1, 15, 9, 0, 0),
    )


# ── Report fixtures ────────────────────────────────────────────────────────────


@pytest.fixture
def high_confidence_report():
    """Report with a clear deployment culprit and corroborating evidence."""
    return InvestigationReport(
        alert_id="alert-critical-001",
        service="order-service",
        environment="production",
        severity="critical",
        metrics=MetricsFinding(
            summary="Error rate spike: 4.2% at T-15m, p99 latency 850ms",
            anomalies=["error_rate spike at T-15m (4.2% vs baseline 0.3%)", "p99 spike to 850ms"],
            raw="[metrics-stub] ...",
        ),
        logs=LogsFinding(
            summary="187 NullPointerException occurrences in last 30m",
            error_patterns=["NullPointerException x187", "DB connection timeout x94"],
            raw="[logs-stub] ...",
        ),
        deploy=DeployFinding(
            summary="v2.4.1 deployed 18m ago by alice@example.com",
            recent_deployments=["v2.4.1 deployed 18m ago by alice@example.com (PR #883)"],
            likely_culprit="v2.4.1",
            raw="[deploy-stub] ...",
        ),
        root_cause_hypothesis="Faulty deployment v2.4.1 introduced NullPointerException in order processing",
        recommended_action="Rollback to v2.4.0 immediately",
        confidence="high",
    )


@pytest.fixture
def low_confidence_report():
    """Report with no clear culprit and conflicting signals."""
    return InvestigationReport(
        alert_id="alert-low-001",
        service="cache-service",
        environment="staging",
        severity="low",
        root_cause_hypothesis="Insufficient data to determine root cause",
        recommended_action="Continue monitoring",
        confidence="low",
    )


@pytest.fixture
def medium_report():
    """Report with partial evidence, no deployment culprit."""
    return InvestigationReport(
        alert_id="alert-high-001",
        service="payment-service",
        environment="production",
        severity="high",
        metrics=MetricsFinding(
            summary="P99 latency elevated at 820ms",
            anomalies=["p99 latency above 800ms threshold"],
            raw="",
        ),
        logs=LogsFinding(
            summary="External payment gateway returning 503 errors",
            error_patterns=["HTTP 503 from payment-gateway x61"],
            raw="",
        ),
        root_cause_hypothesis="External payment gateway degradation",
        recommended_action="Monitor gateway status; escalate to vendor if persists > 30m",
        confidence="medium",
    )


# ── Orchestrator JSON payloads ─────────────────────────────────────────────────

VALID_ORCHESTRATOR_JSON = {
    "root_cause_hypothesis": "Deployment v2.4.1 introduced a NullPointerException",
    "recommended_action": "Rollback to v2.4.0",
    "confidence": "high",
    "metrics_summary": "Error rate 4.2%, p99 latency 850ms",
    "metrics_anomalies": ["error_rate spike", "p99 spike"],
    "logs_summary": "187 NullPointerException events",
    "logs_error_patterns": ["NullPointerException x187"],
    "deploy_summary": "v2.4.1 deployed 18m ago",
    "deploy_likely_culprit": "v2.4.1",
}
