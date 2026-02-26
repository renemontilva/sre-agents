"""Unit tests for the FastAPI webhook endpoints.

Uses FastAPI's TestClient (synchronous) so no async test runner is needed.
handle_alert() is mocked to prevent real LLM calls; we only verify that
the HTTP layer correctly parses payloads and dispatches background threads.
"""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from webhook import app, _am_alert_to_event
from models.alert import AlertSeverity


@pytest.fixture
def client():
    return TestClient(app)


# ── /health ────────────────────────────────────────────────────────────────────

class TestHealthEndpoint:
    def test_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_returns_ok_status(self, client):
        resp = client.get("/health")
        assert resp.json()["status"] == "ok"


# ── POST /webhook/test ─────────────────────────────────────────────────────────

class TestWebhookTestEndpoint:
    def test_returns_202_or_200(self, client):
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/test")
        assert resp.status_code in (200, 202)

    def test_returns_accepted_status(self, client):
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/test")
        assert resp.json()["status"] == "accepted"

    def test_returns_alert_id(self, client):
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/test")
        assert "alert_id" in resp.json()

    def test_endpoint_responds_synchronously_without_blocking(self, client):
        """Webhook must return before the background pipeline finishes."""
        with patch("webhook.handle_alert"):
            import time
            start = time.monotonic()
            resp = client.post("/webhook/test")
            elapsed = time.monotonic() - start
        # The endpoint should return quickly (background thread is non-blocking)
        assert resp.status_code in (200, 202)
        assert elapsed < 2.0


# ── POST /webhook/alert ────────────────────────────────────────────────────────

_FIRING_PAYLOAD = {
    "version": "4",
    "groupKey": "{}:{alertname='HighErrorRate'}",
    "status": "firing",
    "receiver": "sre-agent",
    "groupLabels": {"alertname": "HighErrorRate"},
    "commonLabels": {"alertname": "HighErrorRate"},
    "commonAnnotations": {},
    "externalURL": "http://alertmanager:9093",
    "alerts": [
        {
            "status": "firing",
            "labels": {
                "alertname": "HighErrorRate",
                "service": "order-service",
                "severity": "critical",
                "environment": "production",
            },
            "annotations": {
                "summary": "Error rate above 5% threshold",
                "description": "Error rate 4.2% for 15m on order-service",
            },
            "startsAt": "2024-01-15T10:30:00Z",
            "fingerprint": "abc123fingerprint",
        }
    ],
}

_RESOLVED_PAYLOAD = {
    **_FIRING_PAYLOAD,
    "status": "resolved",
    "alerts": [
        {**_FIRING_PAYLOAD["alerts"][0], "status": "resolved"}
    ],
}

_MIXED_PAYLOAD = {
    **_FIRING_PAYLOAD,
    "alerts": [
        _FIRING_PAYLOAD["alerts"][0],
        {**_FIRING_PAYLOAD["alerts"][0], "status": "resolved"},
    ],
}


class TestWebhookAlertEndpoint:
    def test_returns_200_for_firing_alert(self, client):
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/alert", json=_FIRING_PAYLOAD)
        assert resp.status_code == 200

    def test_returns_accepted_status(self, client):
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/alert", json=_FIRING_PAYLOAD)
        assert resp.json()["status"] == "accepted"

    def test_dispatched_contains_alert_id(self, client):
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/alert", json=_FIRING_PAYLOAD)
        dispatched = resp.json().get("dispatched", [])
        assert len(dispatched) == 1
        assert "abc123fingerprint" in dispatched

    def test_resolved_alerts_not_dispatched(self, client):
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/alert", json=_RESOLVED_PAYLOAD)
        dispatched = resp.json().get("dispatched", [])
        assert len(dispatched) == 0

    def test_mixed_payload_only_dispatches_firing(self, client):
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/alert", json=_MIXED_PAYLOAD)
        dispatched = resp.json().get("dispatched", [])
        assert len(dispatched) == 1

    def test_empty_alerts_list_accepted(self, client):
        payload = {**_FIRING_PAYLOAD, "alerts": []}
        with patch("webhook.handle_alert"):
            resp = client.post("/webhook/alert", json=payload)
        assert resp.status_code == 200
        assert resp.json()["dispatched"] == []

    def test_invalid_json_returns_422(self, client):
        resp = client.post(
            "/webhook/alert",
            content=b"not json",
            headers={"Content-Type": "application/json"},
        )
        assert resp.status_code == 422


# ── _am_alert_to_event conversion ─────────────────────────────────────────────

class TestAmAlertToEvent:
    def _make_am_alert(self, **label_overrides):
        from webhook import AMAlert
        labels = {
            "alertname": "HighErrorRate",
            "service": "order-service",
            "severity": "critical",
            "environment": "production",
        }
        labels.update(label_overrides)
        return AMAlert(
            status="firing",
            labels=labels,
            annotations={"summary": "Error rate high", "description": "Details here"},
            fingerprint="fp123",
        )

    def test_alert_id_from_fingerprint(self):
        am = self._make_am_alert()
        event = _am_alert_to_event(am)
        assert event.alert_id == "fp123"

    def test_alert_id_falls_back_to_alertname(self):
        from webhook import AMAlert
        am = AMAlert(
            status="firing",
            labels={"alertname": "HighErrorRate", "service": "svc", "severity": "high"},
            fingerprint="",  # empty fingerprint
        )
        event = _am_alert_to_event(am)
        assert event.alert_id == "HighErrorRate"

    def test_service_extracted_from_labels(self):
        am = self._make_am_alert()
        event = _am_alert_to_event(am)
        assert event.service == "order-service"

    def test_service_falls_back_to_job_label(self):
        from webhook import AMAlert
        am = AMAlert(
            status="firing",
            labels={"job": "order-service-job", "severity": "high"},
        )
        event = _am_alert_to_event(am)
        assert event.service == "order-service-job"

    def test_critical_severity_mapped(self):
        am = self._make_am_alert(severity="critical")
        event = _am_alert_to_event(am)
        assert event.severity == AlertSeverity.CRITICAL

    def test_warning_severity_mapped_to_high(self):
        am = self._make_am_alert(severity="warning")
        event = _am_alert_to_event(am)
        assert event.severity == AlertSeverity.HIGH

    def test_unknown_severity_defaults_to_medium(self):
        am = self._make_am_alert(severity="unknown_level")
        event = _am_alert_to_event(am)
        assert event.severity == AlertSeverity.MEDIUM

    def test_environment_extracted(self):
        am = self._make_am_alert(environment="staging")
        event = _am_alert_to_event(am)
        assert event.environment == "staging"

    def test_environment_defaults_to_production(self):
        from webhook import AMAlert
        am = AMAlert(status="firing", labels={"severity": "high"})
        event = _am_alert_to_event(am)
        assert event.environment == "production"

    def test_description_from_annotations(self):
        am = self._make_am_alert()
        event = _am_alert_to_event(am)
        assert event.description == "Details here"

    def test_title_from_summary_annotation(self):
        am = self._make_am_alert()
        event = _am_alert_to_event(am)
        assert event.title == "Error rate high"
