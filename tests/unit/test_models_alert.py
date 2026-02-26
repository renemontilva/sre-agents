"""Unit tests for AlertEvent and AlertSeverity models."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from models.alert import AlertEvent, AlertSeverity


class TestAlertSeverity:
    def test_enum_values(self):
        assert AlertSeverity.CRITICAL == "critical"
        assert AlertSeverity.HIGH == "high"
        assert AlertSeverity.MEDIUM == "medium"
        assert AlertSeverity.LOW == "low"

    def test_is_str_subclass(self):
        # AlertSeverity(str, Enum) means instances are strings
        assert isinstance(AlertSeverity.HIGH, str)

    def test_all_members(self):
        members = {s.value for s in AlertSeverity}
        assert members == {"critical", "high", "medium", "low"}


class TestAlertEventConstruction:
    def test_required_fields_accepted(self):
        alert = AlertEvent(
            alert_id="a1",
            title="Test Alert",
            severity=AlertSeverity.HIGH,
            service="my-service",
            description="Something went wrong",
        )
        assert alert.alert_id == "a1"
        assert alert.title == "Test Alert"
        assert alert.severity == AlertSeverity.HIGH
        assert alert.service == "my-service"
        assert alert.description == "Something went wrong"

    def test_default_environment_is_production(self):
        alert = AlertEvent(
            alert_id="a1", title="T", severity=AlertSeverity.LOW,
            service="svc", description="desc",
        )
        assert alert.environment == "production"

    def test_custom_environment(self):
        alert = AlertEvent(
            alert_id="a1", title="T", severity=AlertSeverity.LOW,
            service="svc", description="desc", environment="staging",
        )
        assert alert.environment == "staging"

    def test_default_source_is_prometheus(self):
        alert = AlertEvent(
            alert_id="a1", title="T", severity=AlertSeverity.LOW,
            service="svc", description="desc",
        )
        assert alert.source == "prometheus"

    def test_default_labels_empty_dict(self):
        alert = AlertEvent(
            alert_id="a1", title="T", severity=AlertSeverity.LOW,
            service="svc", description="desc",
        )
        assert alert.labels == {}

    def test_custom_labels(self):
        alert = AlertEvent(
            alert_id="a1", title="T", severity=AlertSeverity.LOW,
            service="svc", description="desc",
            labels={"team": "platform", "region": "us-east-1"},
        )
        assert alert.labels["team"] == "platform"
        assert alert.labels["region"] == "us-east-1"

    def test_timestamp_auto_generated_when_omitted(self):
        before = datetime.utcnow()
        alert = AlertEvent(
            alert_id="a1", title="T", severity=AlertSeverity.LOW,
            service="svc", description="desc",
        )
        after = datetime.utcnow()
        assert before <= alert.timestamp <= after

    def test_custom_timestamp_preserved(self):
        ts = datetime(2024, 6, 15, 12, 0, 0)
        alert = AlertEvent(
            alert_id="a1", title="T", severity=AlertSeverity.LOW,
            service="svc", description="desc", timestamp=ts,
        )
        assert alert.timestamp == ts

    def test_invalid_severity_raises_validation_error(self):
        with pytest.raises(ValidationError):
            AlertEvent(
                alert_id="a1", title="T", severity="UNKNOWN",
                service="svc", description="desc",
            )

    def test_missing_required_field_raises(self):
        with pytest.raises(ValidationError):
            AlertEvent(alert_id="a1", severity=AlertSeverity.LOW)  # missing title, service, description


class TestAlertEventToContextString:
    def test_contains_alert_id(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert critical_alert.alert_id in ctx

    def test_contains_title(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert critical_alert.title in ctx

    def test_severity_is_uppercased(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert "CRITICAL" in ctx

    def test_contains_service(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert critical_alert.service in ctx

    def test_contains_environment(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert critical_alert.environment in ctx

    def test_contains_description(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert critical_alert.description in ctx

    def test_contains_source(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert critical_alert.source in ctx

    def test_labels_included_when_present(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert "team=platform" in ctx
        assert "region=us-east-1" in ctx

    def test_labels_section_absent_when_empty(self):
        alert = AlertEvent(
            alert_id="a1", title="T", severity=AlertSeverity.LOW,
            service="svc", description="desc",
        )
        ctx = alert.to_context_string()
        assert "Labels" not in ctx

    def test_returns_multiline_string(self, critical_alert):
        ctx = critical_alert.to_context_string()
        assert "\n" in ctx
