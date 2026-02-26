"""Unit tests for deploy_tools.

All tools here are stub-only (no real backend), so no HTTP mocking needed.
Tests verify the stub output contract: structure, content, and service scoping.
"""

from tools.deploy_tools import check_deploy_status, get_recent_deployments


class TestGetRecentDeployments:
    def test_returns_string(self):
        result = get_recent_deployments("order-service")
        assert isinstance(result, str)

    def test_contains_service_name(self):
        result = get_recent_deployments("order-service")
        assert "order-service" in result

    def test_contains_version_information(self):
        result = get_recent_deployments("order-service")
        # Stub always returns versioned deployments
        assert "v2." in result

    def test_contains_author_email(self):
        result = get_recent_deployments("order-service")
        assert "@example.com" in result

    def test_default_limit_three_deployments(self):
        result = get_recent_deployments("order-service")
        # Stub returns 3 entries labelled [0], [1], [2]
        assert "[0]" in result
        assert "[1]" in result
        assert "[2]" in result

    def test_custom_limit_accepted(self):
        result = get_recent_deployments("order-service", limit=3)
        assert "order-service" in result

    def test_different_services_scoped_correctly(self):
        r1 = get_recent_deployments("order-service")
        r2 = get_recent_deployments("payment-service")
        assert "order-service" in r1
        assert "payment-service" in r2

    def test_deployments_label_present(self):
        result = get_recent_deployments("order-service")
        assert "deployments" in result.lower()


class TestCheckDeployStatus:
    def test_returns_string(self):
        result = check_deploy_status("order-service", "v2.4.1")
        assert isinstance(result, str)

    def test_contains_service_name(self):
        result = check_deploy_status("order-service", "v2.4.1")
        assert "order-service" in result

    def test_contains_version(self):
        result = check_deploy_status("order-service", "v2.4.1")
        assert "v2.4.1" in result

    def test_contains_pod_status(self):
        result = check_deploy_status("order-service", "v2.4.1")
        assert "pods_ready" in result or "status" in result

    def test_contains_error_information(self):
        result = check_deploy_status("order-service", "v2.4.1")
        # Stub surfaces crash / OOM info to help the agent identify culprits
        assert "OOMKilled" in result or "error" in result.lower()

    def test_deploy_status_label_present(self):
        result = check_deploy_status("order-service", "v2.4.1")
        assert "deploy-status" in result or "status" in result
