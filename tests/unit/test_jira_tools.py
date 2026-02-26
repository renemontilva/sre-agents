"""Unit tests for jira_tools — stub path and mocked Jira REST API path."""

from unittest.mock import MagicMock, patch

import tools.jira_tools as jt


# ── Stub path (JIRA_URL is empty) ─────────────────────────────────────────────

class TestCreateJiraTicketStub:
    def test_returns_string(self):
        result = jt.create_jira_ticket("SRE", "High error rate", "Description text")
        assert isinstance(result, str)

    def test_contains_project_key(self):
        result = jt.create_jira_ticket("SRE", "High error rate", "desc")
        assert "SRE" in result

    def test_contains_stub_ticket_key(self):
        result = jt.create_jira_ticket("SRE", "High error rate", "desc")
        assert "SRE-" in result

    def test_contains_ticket_url(self):
        result = jt.create_jira_ticket("SRE", "High error rate", "desc")
        assert "url=" in result or "http" in result

    def test_contains_summary(self):
        summary = "High error rate on order-service"
        result = jt.create_jira_ticket("SRE", summary, "desc")
        # Summary is truncated to 60 chars in stub output
        assert summary[:30] in result

    def test_default_priority_high(self):
        result = jt.create_jira_ticket("SRE", "summary", "desc")
        assert "High" in result

    def test_custom_priority_reflected(self):
        result = jt.create_jira_ticket("SRE", "summary", "desc", priority="Critical")
        assert "Critical" in result

    def test_labels_included_when_provided(self):
        result = jt.create_jira_ticket("SRE", "summary", "desc", labels=["sre", "p1"])
        assert "sre" in result or "labels" in result.lower()

    def test_empty_labels_does_not_crash(self):
        result = jt.create_jira_ticket("SRE", "summary", "desc", labels=[])
        assert isinstance(result, str)

    def test_summary_truncated_at_60_chars(self):
        long_summary = "A" * 200
        result = jt.create_jira_ticket("SRE", long_summary, "desc")
        # The displayed summary should not exceed 60 chars
        assert "A" * 61 not in result

    def test_custom_issue_type_reflected(self):
        result = jt.create_jira_ticket("SRE", "summary", "desc", issue_type="Bug")
        assert "Bug" in result


class TestSearchJiraIssuesStub:
    def test_returns_string(self):
        result = jt.search_jira_issues("SRE", "order-service error")
        assert isinstance(result, str)

    def test_contains_project_key(self):
        result = jt.search_jira_issues("SRE", "order-service error")
        assert "SRE" in result

    def test_stub_returns_related_issues(self):
        result = jt.search_jira_issues("SRE", "order-service")
        assert "SRE-" in result

    def test_stub_marker_present(self):
        result = jt.search_jira_issues("SRE", "anything")
        assert "stub" in result.lower()


# ── Jira REST API path (mocked requests) ──────────────────────────────────────

class TestCreateJiraTicketRealPath:
    def _mock_create_response(self, key="SRE-9999"):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"key": key, "id": "12345"}
        return mock_resp

    def test_posts_to_jira_api(self):
        mock_resp = self._mock_create_response()
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", return_value=mock_resp) as mock_post:
                jt.create_jira_ticket("SRE", "High error rate", "desc")
        assert mock_post.called
        called_url = mock_post.call_args[0][0]
        assert "/rest/api/2/issue" in called_url

    def test_result_contains_ticket_key(self):
        mock_resp = self._mock_create_response("SRE-9999")
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", return_value=mock_resp):
                result = jt.create_jira_ticket("SRE", "High error rate", "desc")
        assert "SRE-9999" in result

    def test_result_contains_ticket_url(self):
        mock_resp = self._mock_create_response("SRE-9999")
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", return_value=mock_resp):
                result = jt.create_jira_ticket("SRE", "High error rate", "desc")
        assert "browse/SRE-9999" in result

    def test_api_error_returns_error_string(self):
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", side_effect=ConnectionError("refused")):
                result = jt.create_jira_ticket("SRE", "summary", "desc")
        assert "Error" in result or "error" in result.lower()

    def test_payload_includes_project_key(self):
        mock_resp = self._mock_create_response()
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", return_value=mock_resp) as mock_post:
                jt.create_jira_ticket("OPS", "summary", "desc")
        payload = mock_post.call_args[1]["json"]
        assert payload["fields"]["project"]["key"] == "OPS"

    def test_summary_truncated_to_255_chars_in_payload(self):
        long_summary = "B" * 300
        mock_resp = self._mock_create_response()
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", return_value=mock_resp) as mock_post:
                jt.create_jira_ticket("SRE", long_summary, "desc")
        payload = mock_post.call_args[1]["json"]
        assert len(payload["fields"]["summary"]) <= 255


class TestSearchJiraIssuesRealPath:
    def test_no_issues_returns_not_found_message(self):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {"issues": [], "total": 0}
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", return_value=mock_resp):
                result = jt.search_jira_issues("SRE", "order-service")
        assert "No existing issues" in result

    def test_found_issues_listed(self):
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.json.return_value = {
            "total": 1,
            "issues": [
                {
                    "key": "SRE-100",
                    "fields": {
                        "summary": "Order service latency spike",
                        "status": {"name": "Open"},
                    },
                }
            ],
        }
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", return_value=mock_resp):
                result = jt.search_jira_issues("SRE", "order-service")
        assert "SRE-100" in result
        assert "Open" in result

    def test_api_error_returns_error_string(self):
        with patch.object(jt, "JIRA_URL", "http://jira.example.com"):
            with patch("requests.post", side_effect=ConnectionError("refused")):
                result = jt.search_jira_issues("SRE", "query")
        assert "Error" in result or "error" in result.lower()
