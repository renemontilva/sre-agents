"""Unit tests for metrics_tools — stub path (no PROMETHEUS_URL) and
mocked Prometheus HTTP path.

AI agent testing principle: test each tool in isolation; stub path requires
no mocking since the env var is unset by default in the test environment.
"""

from unittest.mock import MagicMock, patch

import pytest

import tools.metrics_tools as mt


# ── Stub path (PROMETHEUS_URL is empty string) ─────────────────────────────────

class TestQueryMetricsStub:
    def test_returns_string(self):
        result = mt.query_metrics("order-service", "error_rate")
        assert isinstance(result, str)

    def test_contains_service_name(self):
        result = mt.query_metrics("order-service", "error_rate")
        assert "order-service" in result

    def test_contains_metric_name(self):
        result = mt.query_metrics("order-service", "error_rate")
        assert "error_rate" in result

    def test_contains_window_minutes(self):
        result = mt.query_metrics("order-service", "error_rate", window_minutes=60)
        assert "60" in result

    def test_stub_marker_present(self):
        result = mt.query_metrics("order-service", "cpu_usage")
        assert "stub" in result.lower()

    def test_different_services_return_different_results(self):
        r1 = mt.query_metrics("order-service", "error_rate")
        r2 = mt.query_metrics("payment-service", "error_rate")
        assert "order-service" in r1
        assert "payment-service" in r2


class TestGetMetricAnomaliesStub:
    def test_returns_string(self):
        result = mt.get_metric_anomalies("order-service")
        assert isinstance(result, str)

    def test_contains_service_name(self):
        result = mt.get_metric_anomalies("order-service")
        assert "order-service" in result

    def test_contains_anomaly_data(self):
        result = mt.get_metric_anomalies("order-service")
        # Stub output includes "ANOMALY" keyword
        assert "ANOMALY" in result or "anomaly" in result.lower() or "spike" in result

    def test_stub_marker_present(self):
        result = mt.get_metric_anomalies("order-service")
        assert "stub" in result.lower()


# ── Prometheus HTTP path (mocked requests) ─────────────────────────────────────

class TestQueryMetricsRealPath:
    def _make_range_response(self, values=None):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "data": {
                "result": [
                    {"values": values or [[1700000000, "0.042"], [1700000060, "0.051"]]}
                ]
            }
        }
        return mock_resp

    def test_calls_prometheus_with_service_name(self):
        mock_resp = self._make_range_response()
        with patch.object(mt, "PROMETHEUS_URL", "http://prom:9090"):
            with patch("requests.get", return_value=mock_resp) as mock_get:
                mt.query_metrics("order-service", "error_rate")
        called_url = mock_get.call_args[0][0]
        assert "prom:9090" in called_url

    def test_result_contains_prometheus_label(self):
        mock_resp = self._make_range_response()
        with patch.object(mt, "PROMETHEUS_URL", "http://prom:9090"):
            with patch("requests.get", return_value=mock_resp):
                result = mt.query_metrics("order-service", "error_rate")
        assert "prometheus" in result.lower()

    def test_empty_prometheus_result_handled(self):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"data": {"result": []}}
        with patch.object(mt, "PROMETHEUS_URL", "http://prom:9090"):
            with patch("requests.get", return_value=mock_resp):
                result = mt.query_metrics("order-service", "error_rate")
        assert isinstance(result, str)

    def test_request_exception_returns_error_string(self):
        with patch.object(mt, "PROMETHEUS_URL", "http://prom:9090"):
            with patch("requests.get", side_effect=ConnectionError("timeout")):
                result = mt.query_metrics("order-service", "error_rate")
        assert "error" in result.lower() or "prometheus" in result.lower()


class TestGetMetricAnomaliesRealPath:
    def _make_instant_response(self, results=None):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "data": {"result": results or []}
        }
        return mock_resp

    def test_no_anomalies_when_prometheus_returns_empty(self):
        mock_resp = self._make_instant_response(results=[])
        with patch.object(mt, "PROMETHEUS_URL", "http://prom:9090"):
            with patch("requests.get", return_value=mock_resp):
                result = mt.get_metric_anomalies("order-service")
        assert "No anomalies" in result

    def test_high_error_rate_anomaly_detected(self):
        # First call (error rate check) returns data → anomaly
        # Second call (latency check) returns empty
        responses = [
            self._make_instant_response(results=[{"metric": {}, "value": [0, "0.08"]}]),
            self._make_instant_response(results=[]),
        ]
        with patch.object(mt, "PROMETHEUS_URL", "http://prom:9090"):
            with patch("requests.get", side_effect=responses):
                result = mt.get_metric_anomalies("order-service")
        assert "HIGH ERROR RATE" in result

    def test_high_latency_anomaly_detected(self):
        # First call (error rate) empty, second call (latency) has data
        responses = [
            self._make_instant_response(results=[]),
            self._make_instant_response(results=[{"metric": {}, "value": [0, "0.9"]}]),
        ]
        with patch.object(mt, "PROMETHEUS_URL", "http://prom:9090"):
            with patch("requests.get", side_effect=responses):
                result = mt.get_metric_anomalies("order-service")
        assert "HIGH P99 LATENCY" in result
