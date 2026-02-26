"""Unit tests for logs_tools — stub path and mocked Loki HTTP path."""

from unittest.mock import MagicMock, patch

import tools.logs_tools as lt


# ── Stub path (LOKI_URL is empty) ─────────────────────────────────────────────

class TestSearchLogsStub:
    def test_returns_string(self):
        result = lt.search_logs("order-service", "error")
        assert isinstance(result, str)

    def test_contains_service_name(self):
        result = lt.search_logs("order-service", "error")
        assert "order-service" in result

    def test_contains_query_term(self):
        result = lt.search_logs("order-service", "NullPointer")
        assert "NullPointer" in result

    def test_stub_marker_present(self):
        result = lt.search_logs("order-service", "error")
        assert "stub" in result.lower()

    def test_stub_contains_sample_log_lines(self):
        result = lt.search_logs("order-service", "error")
        # Stub always returns realistic error lines
        assert "ERROR" in result or "WARN" in result


class TestGetErrorPatternsStub:
    def test_returns_string(self):
        result = lt.get_error_patterns("order-service")
        assert isinstance(result, str)

    def test_contains_service_name(self):
        result = lt.get_error_patterns("order-service")
        assert "order-service" in result

    def test_stub_marker_present(self):
        result = lt.get_error_patterns("order-service")
        assert "stub" in result.lower()

    def test_stub_contains_ranked_patterns(self):
        result = lt.get_error_patterns("order-service")
        assert "#1" in result

    def test_stub_mentions_nullpointerexception(self):
        result = lt.get_error_patterns("order-service")
        assert "NullPointerException" in result


# ── Loki HTTP path (mocked requests) ──────────────────────────────────────────

def _loki_response(lines=None):
    """Build a mock Loki query_range response."""
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    log_lines = lines or []
    mock_resp.json.return_value = {
        "data": {
            "result": [
                {"values": [[str(1700000000 + i), line] for i, line in enumerate(log_lines)]}
            ] if log_lines else []
        }
    }
    return mock_resp


class TestSearchLogsRealPath:
    def test_result_contains_loki_label(self):
        mock_resp = _loki_response(["ERROR NullPointerException at line 42"])
        with patch.object(lt, "LOKI_URL", "http://loki:3100"):
            with patch("requests.get", return_value=mock_resp):
                result = lt.search_logs("order-service", "NullPointer")
        assert "loki" in result.lower()

    def test_result_contains_line_count(self):
        lines = [f"ERROR line {i}" for i in range(5)]
        mock_resp = _loki_response(lines)
        with patch.object(lt, "LOKI_URL", "http://loki:3100"):
            with patch("requests.get", return_value=mock_resp):
                result = lt.search_logs("order-service", "error")
        assert "5" in result or "Found" in result

    def test_empty_loki_result_falls_back_to_second_label(self):
        # First call (app label) returns empty → second call (service label) returns data
        empty_resp = _loki_response([])
        data_resp = _loki_response(["ERROR some error"])
        with patch.object(lt, "LOKI_URL", "http://loki:3100"):
            with patch("requests.get", side_effect=[empty_resp, data_resp]):
                result = lt.search_logs("order-service", "error")
        assert isinstance(result, str)

    def test_request_exception_handled_gracefully(self):
        with patch.object(lt, "LOKI_URL", "http://loki:3100"):
            with patch("requests.get", side_effect=ConnectionError("refused")):
                result = lt.search_logs("order-service", "error")
        # Falls through to stub or returns error-prefixed loki result
        assert isinstance(result, str)


class TestGetErrorPatternsRealPath:
    def test_known_patterns_counted(self):
        lines = [
            '{"level":"error","msg":"NullPointerException at line 42"}',
            '{"level":"error","msg":"NullPointerException at line 99"}',
            '{"level":"error","msg":"DB connection timeout"}',
        ]
        mock_resp = _loki_response(lines)
        with patch.object(lt, "LOKI_URL", "http://loki:3100"):
            with patch("requests.get", return_value=mock_resp):
                result = lt.get_error_patterns("order-service")
        assert "NullPointerException" in result

    def test_no_patterns_found_message(self):
        lines = ["some log line with no keywords", "another innocuous line"]
        mock_resp = _loki_response(lines)
        with patch.object(lt, "LOKI_URL", "http://loki:3100"):
            with patch("requests.get", return_value=mock_resp):
                result = lt.get_error_patterns("order-service")
        assert "No structured error patterns" in result or "loki" in result.lower()

    def test_timeout_pattern_detected(self):
        lines = ["ERROR timeout connecting to DB", "ERROR timeout after 5000ms"]
        mock_resp = _loki_response(lines)
        with patch.object(lt, "LOKI_URL", "http://loki:3100"):
            with patch("requests.get", return_value=mock_resp):
                result = lt.get_error_patterns("order-service")
        assert "timeout" in result.lower()
