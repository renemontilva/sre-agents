"""FastAPI webhook receiver for Alertmanager.

Alertmanager POSTs fired alerts here; each alert is converted to an
AlertEvent and processed through the full SRE agent pipeline.

Run:  python webhook.py
      (or via Docker: CMD ["python", "webhook.py"])
"""

from __future__ import annotations

import logging
import os
import threading
from datetime import datetime
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from main import handle_alert
from models.alert import AlertEvent, AlertSeverity

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
log = logging.getLogger("sre-webhook")

app = FastAPI(title="SRE Agent Webhook", version="1.0.0")


# ── Alertmanager payload schema ────────────────────────────────────────────────

class AMAlert(BaseModel):
    status: str  # "firing" | "resolved"
    labels: dict[str, str] = {}
    annotations: dict[str, str] = {}
    startsAt: str = ""
    endsAt: str = ""
    generatorURL: str = ""
    fingerprint: str = ""


class AMWebhookPayload(BaseModel):
    version: str = "4"
    groupKey: str = ""
    truncatedAlerts: int = 0
    status: str = ""
    receiver: str = ""
    groupLabels: dict[str, str] = {}
    commonLabels: dict[str, str] = {}
    commonAnnotations: dict[str, str] = {}
    externalURL: str = ""
    alerts: list[AMAlert] = []


# ── Severity mapping ────────────────────────────────────────────────────────────

_SEVERITY_MAP: dict[str, AlertSeverity] = {
    "critical": AlertSeverity.CRITICAL,
    "high": AlertSeverity.HIGH,
    "warning": AlertSeverity.HIGH,
    "medium": AlertSeverity.MEDIUM,
    "low": AlertSeverity.LOW,
    "info": AlertSeverity.LOW,
}


def _am_alert_to_event(am: AMAlert) -> AlertEvent:
    labels = am.labels
    annotations = am.annotations

    severity_str = labels.get("severity", "medium").lower()
    severity = _SEVERITY_MAP.get(severity_str, AlertSeverity.MEDIUM)

    return AlertEvent(
        alert_id=am.fingerprint or labels.get("alertname", "unknown"),
        title=annotations.get("summary", labels.get("alertname", "Unknown Alert")),
        severity=severity,
        service=labels.get("service", labels.get("job", "unknown-service")),
        environment=labels.get("environment", "production"),
        description=annotations.get("description", annotations.get("summary", "")),
        labels=labels,
        source=labels.get("source", "prometheus"),
        timestamp=datetime.utcnow(),
    )


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/webhook/alert")
async def receive_alert(payload: AMWebhookPayload) -> JSONResponse:
    """Receive an Alertmanager webhook and dispatch the SRE pipeline."""
    firing = [a for a in payload.alerts if a.status == "firing"]
    log.info("Received webhook: %d firing / %d total alerts", len(firing), len(payload.alerts))

    dispatched: list[str] = []
    for am_alert in firing:
        event = _am_alert_to_event(am_alert)
        log.info("Dispatching pipeline for alert %s (%s)", event.alert_id, event.title)
        # Run pipeline in a background thread so the webhook returns immediately.
        t = threading.Thread(target=handle_alert, args=(event,), daemon=True)
        t.start()
        dispatched.append(event.alert_id)

    return JSONResponse({"status": "accepted", "dispatched": dispatched})


@app.post("/webhook/test")
async def test_alert() -> JSONResponse:
    """Fire a synthetic test alert through the full pipeline (no Alertmanager needed)."""
    from models.alert import AlertSeverity

    test_event = AlertEvent(
        alert_id="TEST-001",
        title="[TEST] High error rate on order-service",
        severity=AlertSeverity.HIGH,
        service="order-service",
        environment="production",
        description=(
            "Synthetic test alert: error rate 35%, p99 latency 850ms. "
            "Recent deploy v2.4.1 is suspected culprit."
        ),
        labels={"team": "platform", "region": "us-east-1"},
        source="manual",
    )

    t = threading.Thread(target=handle_alert, args=(test_event,), daemon=True)
    t.start()
    return JSONResponse({"status": "accepted", "alert_id": test_event.alert_id})


# ── Entrypoint ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
