"""order-service — intentionally buggy Flask service for SRE simulation.

Generates realistic HTTP 500 errors and high latency so Prometheus alert
rules fire and the SRE agent pipeline can be exercised end-to-end.

Control endpoints (no auth — simulation only):
  GET /break    → raise error_rate to 80 %
  GET /fix      → lower error_rate to 1 %
  GET /health   → liveness probe
  GET /metrics  → Prometheus scrape endpoint
"""

from __future__ import annotations

import json
import logging
import os
import random
import threading
import time

import requests as http
from flask import Flask, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)

# ── Logging ────────────────────────────────────────────────────────────────────

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("order-service")


def emit(level: str, msg: str, **extra) -> None:
    """Emit a structured JSON log line (parsed by Promtail pipeline)."""
    record = {"level": level, "service": "order-service", "msg": msg, **extra}
    print(json.dumps(record), flush=True)


# ── Config ─────────────────────────────────────────────────────────────────────

error_rate: float = float(os.getenv("ERROR_RATE", "0.35"))
extra_latency_ms: int = int(os.getenv("LATENCY_MS", "250"))

# ── Prometheus metrics ─────────────────────────────────────────────────────────

http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests by method, endpoint, and status",
    ["method", "endpoint", "status"],
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0],
)

# ── Flask app ──────────────────────────────────────────────────────────────────

app = Flask(__name__)


def _simulate_request(endpoint: str):
    """Shared logic: apply configured latency and random failure."""
    global error_rate, extra_latency_ms

    start = time.perf_counter()
    base_latency = extra_latency_ms / 1000
    jitter = random.uniform(0, 0.1)
    time.sleep(base_latency + jitter)

    if random.random() < error_rate:
        duration = time.perf_counter() - start
        http_requests_total.labels(request.method, endpoint, "500").inc()
        http_request_duration_seconds.labels(endpoint).observe(duration)

        # Rotate through realistic error types
        errors = [
            ("NullPointerException in OrderService.process()", {"line": 142}),
            ("DB connection timeout after 5000ms", {"db_host": "postgres:5432"}),
            ("External payment-gateway returned HTTP 503", {"gateway": "stripe"}),
        ]
        err_msg, extra = random.choice(errors)
        trace_id = f"{random.randint(0xA000, 0xFFFF):X}{random.randint(0x0000, 0xFFFF):X}"
        emit("error", err_msg, endpoint=endpoint, trace_id=trace_id, **extra)
        return None, 500

    duration = time.perf_counter() - start
    http_requests_total.labels(request.method, endpoint, "200").inc()
    http_request_duration_seconds.labels(endpoint).observe(duration)
    return {"ok": True}, 200


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.route("/health")
def health():
    return jsonify({"status": "ok", "error_rate": error_rate})


@app.route("/order", methods=["POST", "GET"])
def create_order():
    data, status = _simulate_request("/order")
    if status == 500:
        return jsonify({"error": "Internal server error"}), 500
    order_id = f"ORD-{random.randint(10000, 99999)}"
    emit("info", "Order created", order_id=order_id)
    return jsonify({"order_id": order_id}), 200


@app.route("/payment", methods=["POST", "GET"])
def process_payment():
    data, status = _simulate_request("/payment")
    if status == 500:
        return jsonify({"error": "Payment processing failed"}), 500
    emit("info", "Payment processed", amount=round(random.uniform(10, 500), 2))
    return jsonify({"payment_id": f"PAY-{random.randint(10000, 99999)}"}), 200


# ── Control endpoints (simulation helpers) ─────────────────────────────────────

@app.route("/break")
def break_service():
    global error_rate
    error_rate = 0.80
    emit("warn", "Service set to BROKEN mode", error_rate=error_rate)
    return jsonify({"msg": "Service is now broken", "error_rate": error_rate})


@app.route("/fix")
def fix_service():
    global error_rate
    error_rate = 0.01
    emit("info", "Service RECOVERED", error_rate=error_rate)
    return jsonify({"msg": "Service is now healthy", "error_rate": error_rate})


@app.route("/set-error-rate")
def set_error_rate():
    global error_rate
    rate = float(request.args.get("rate", error_rate))
    rate = max(0.0, min(1.0, rate))
    error_rate = rate
    emit("info", "Error rate updated", error_rate=error_rate)
    return jsonify({"error_rate": error_rate})


# ── Background traffic generator ───────────────────────────────────────────────

def _generate_traffic() -> None:
    """Continuously hit /order and /payment so metrics are always populated."""
    time.sleep(3)  # let Flask start first
    emit("info", "Background traffic generator started")
    while True:
        try:
            endpoint = random.choice(["/order", "/payment"])
            http.get(f"http://localhost:8080{endpoint}", timeout=5)
        except Exception:
            pass
        time.sleep(random.uniform(0.3, 0.8))


# ── Main ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    emit("info", "order-service starting", error_rate=error_rate, latency_ms=extra_latency_ms)
    t = threading.Thread(target=_generate_traffic, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=8080)
