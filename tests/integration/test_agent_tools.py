"""Integration tests for the four specialist agent tools.

AI agent testing principle: mock strands.Agent so the agent function's
business logic (prompt construction, error handling, return shaping) is
exercised without making real LLM calls.

Each agent is tested for:
  1. Correct invocation — Agent is instantiated with the right tools list
  2. Response passthrough — the LLM response is returned to the caller
  3. Error resilience — exceptions are caught and returned as error strings
"""

from unittest.mock import MagicMock, call, patch

import pytest


# ── Helpers ────────────────────────────────────────────────────────────────────

def _patch_agent(module_path: str, response: str = "SUMMARY: ok\nANOMALIES: none"):
    """Patch `Agent` in the given module to return a controlled response."""
    mock_instance = MagicMock()
    mock_instance.return_value = response
    mock_class = MagicMock(return_value=mock_instance)
    return patch(f"{module_path}.Agent", mock_class), mock_class, mock_instance


# ── MetricsAgent ───────────────────────────────────────────────────────────────

class TestMetricsAgent:
    def test_returns_string_response(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.metrics_agent")
        with ctx:
            with patch("agents.metrics_agent.get_model"):
                from agents.metrics_agent import metrics_agent
                result = metrics_agent("order-service", "production", "High error rate")
        assert isinstance(result, str)

    def test_response_contains_llm_output(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.metrics_agent", "SUMMARY: error spike detected")
        with ctx:
            with patch("agents.metrics_agent.get_model"):
                from agents.metrics_agent import metrics_agent
                result = metrics_agent("order-service", "production", "alert")
        assert "error spike detected" in result

    def test_agent_instantiated_with_metrics_tools(self):
        from tools.metrics_tools import get_metric_anomalies, query_metrics

        ctx, mock_cls, _ = _patch_agent("agents.metrics_agent")
        with ctx:
            with patch("agents.metrics_agent.get_model"):
                from agents.metrics_agent import metrics_agent
                metrics_agent("order-service", "production", "alert")

        init_kwargs = mock_cls.call_args[1]
        tools = init_kwargs.get("tools", [])
        tool_names = [t.__name__ for t in tools]
        assert "query_metrics" in tool_names
        assert "get_metric_anomalies" in tool_names

    def test_agent_error_returns_error_string(self):
        mock_instance = MagicMock()
        mock_instance.side_effect = RuntimeError("LLM unavailable")
        with patch("agents.metrics_agent.Agent", return_value=mock_instance):
            with patch("agents.metrics_agent.get_model"):
                from agents.metrics_agent import metrics_agent
                result = metrics_agent("svc", "prod", "alert")
        assert "MetricsAgent error" in result or "error" in result.lower()

    def test_prompt_includes_service_name(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.metrics_agent")
        with ctx:
            with patch("agents.metrics_agent.get_model"):
                from agents.metrics_agent import metrics_agent
                metrics_agent("special-service-xyz", "production", "alert")
        prompt_arg = str(mock_inst.call_args)
        assert "special-service-xyz" in prompt_arg

    def test_prompt_includes_environment(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.metrics_agent")
        with ctx:
            with patch("agents.metrics_agent.get_model"):
                from agents.metrics_agent import metrics_agent
                metrics_agent("svc", "staging", "alert")
        prompt_arg = str(mock_inst.call_args)
        assert "staging" in prompt_arg


# ── LogsAgent ─────────────────────────────────────────────────────────────────

class TestLogsAgent:
    def test_returns_string_response(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.logs_agent")
        with ctx:
            with patch("agents.logs_agent.get_model"):
                from agents.logs_agent import logs_agent
                result = logs_agent("order-service", "production", "High error rate")
        assert isinstance(result, str)

    def test_agent_instantiated_with_logs_tools(self):
        ctx, mock_cls, _ = _patch_agent("agents.logs_agent")
        with ctx:
            with patch("agents.logs_agent.get_model"):
                from agents.logs_agent import logs_agent
                logs_agent("svc", "prod", "alert")

        init_kwargs = mock_cls.call_args[1]
        tools = init_kwargs.get("tools", [])
        tool_names = [t.__name__ for t in tools]
        assert "search_logs" in tool_names
        assert "get_error_patterns" in tool_names

    def test_agent_error_returns_error_string(self):
        mock_instance = MagicMock()
        mock_instance.side_effect = RuntimeError("LLM unavailable")
        with patch("agents.logs_agent.Agent", return_value=mock_instance):
            with patch("agents.logs_agent.get_model"):
                from agents.logs_agent import logs_agent
                result = logs_agent("svc", "prod", "alert")
        assert "LogsAgent error" in result or "error" in result.lower()

    def test_prompt_includes_alert_description(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.logs_agent")
        with ctx:
            with patch("agents.logs_agent.get_model"):
                from agents.logs_agent import logs_agent
                logs_agent("svc", "prod", "unique-alert-description-xyz")
        prompt_arg = str(mock_inst.call_args)
        assert "unique-alert-description-xyz" in prompt_arg


# ── DeployAgent ───────────────────────────────────────────────────────────────

class TestDeployAgent:
    def test_returns_string_response(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.deploy_agent", "SUMMARY: v2.4.1 is culprit")
        with ctx:
            with patch("agents.deploy_agent.get_model"):
                with patch("agents.deploy_agent.get_system_prompt", return_value="system prompt"):
                    from agents.deploy_agent import deploy_agent
                    result = deploy_agent("order-service", "production", "alert")
        assert "v2.4.1 is culprit" in result

    def test_agent_instantiated_with_deploy_tools(self):
        ctx, mock_cls, _ = _patch_agent("agents.deploy_agent")
        with ctx:
            with patch("agents.deploy_agent.get_model"):
                with patch("agents.deploy_agent.get_system_prompt", return_value="prompt"):
                    from agents.deploy_agent import deploy_agent
                    deploy_agent("svc", "prod", "alert")

        init_kwargs = mock_cls.call_args[1]
        tools = init_kwargs.get("tools", [])
        tool_names = [t.__name__ for t in tools]
        assert "get_recent_deployments" in tool_names
        assert "check_deploy_status" in tool_names

    def test_uses_system_prompt_from_skill_loader(self):
        ctx, mock_cls, _ = _patch_agent("agents.deploy_agent")
        with ctx:
            with patch("agents.deploy_agent.get_model"):
                with patch("agents.deploy_agent.get_system_prompt", return_value="loaded prompt") as mock_loader:
                    from agents.deploy_agent import deploy_agent
                    deploy_agent("svc", "prod", "alert")
        mock_loader.assert_called_once_with("deploy")

    def test_agent_error_returns_error_string(self):
        mock_instance = MagicMock()
        mock_instance.side_effect = RuntimeError("LLM unavailable")
        with patch("agents.deploy_agent.Agent", return_value=mock_instance):
            with patch("agents.deploy_agent.get_model"):
                with patch("agents.deploy_agent.get_system_prompt", return_value="prompt"):
                    from agents.deploy_agent import deploy_agent
                    result = deploy_agent("svc", "prod", "alert")
        assert "DeployAgent error" in result or "error" in result.lower()


# ── JiraAgent ─────────────────────────────────────────────────────────────────

class TestJiraAgent:
    def test_returns_string_response(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.jira_agent", "Created SRE-9999: https://jira.example.com/browse/SRE-9999")
        with ctx:
            with patch("agents.jira_agent.get_model"):
                with patch("agents.jira_agent.get_system_prompt", return_value="prompt"):
                    from agents.jira_agent import jira_agent
                    result = jira_agent(
                        project_key="SRE",
                        alert_id="alert-001",
                        service="order-service",
                        severity="critical",
                        investigation_summary="Summary",
                        root_cause_hypothesis="hypothesis",
                        recommended_action="rollback",
                    )
        assert "SRE-9999" in result

    def test_agent_instantiated_with_jira_tools(self):
        ctx, mock_cls, _ = _patch_agent("agents.jira_agent")
        with ctx:
            with patch("agents.jira_agent.get_model"):
                with patch("agents.jira_agent.get_system_prompt", return_value="prompt"):
                    from agents.jira_agent import jira_agent
                    jira_agent("SRE", "a1", "svc", "critical", "summary", "hypo", "action")

        init_kwargs = mock_cls.call_args[1]
        tools = init_kwargs.get("tools", [])
        tool_names = [t.__name__ for t in tools]
        assert "search_jira_issues" in tool_names
        assert "create_jira_ticket" in tool_names

    def test_prompt_includes_alert_id(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.jira_agent")
        with ctx:
            with patch("agents.jira_agent.get_model"):
                with patch("agents.jira_agent.get_system_prompt", return_value="prompt"):
                    from agents.jira_agent import jira_agent
                    jira_agent("SRE", "ALERT-UNIQUE-ID-XYZ", "svc", "critical", "summary", "hypo", "action")
        prompt_arg = str(mock_inst.call_args)
        assert "ALERT-UNIQUE-ID-XYZ" in prompt_arg

    def test_prompt_includes_root_cause_hypothesis(self):
        ctx, mock_cls, mock_inst = _patch_agent("agents.jira_agent")
        with ctx:
            with patch("agents.jira_agent.get_model"):
                with patch("agents.jira_agent.get_system_prompt", return_value="prompt"):
                    from agents.jira_agent import jira_agent
                    jira_agent("SRE", "a1", "svc", "critical", "summary", "unique-root-cause-xyz", "action")
        prompt_arg = str(mock_inst.call_args)
        assert "unique-root-cause-xyz" in prompt_arg

    def test_uses_system_prompt_from_skill_loader(self):
        ctx, _, _ = _patch_agent("agents.jira_agent")
        with ctx:
            with patch("agents.jira_agent.get_model"):
                with patch("agents.jira_agent.get_system_prompt", return_value="prompt") as mock_loader:
                    from agents.jira_agent import jira_agent
                    jira_agent("SRE", "a1", "svc", "critical", "s", "h", "a")
        mock_loader.assert_called_once_with("jira")

    def test_agent_error_returns_error_string(self):
        mock_instance = MagicMock()
        mock_instance.side_effect = RuntimeError("Jira unreachable")
        with patch("agents.jira_agent.Agent", return_value=mock_instance):
            with patch("agents.jira_agent.get_model"):
                with patch("agents.jira_agent.get_system_prompt", return_value="prompt"):
                    from agents.jira_agent import jira_agent
                    result = jira_agent("SRE", "a1", "svc", "critical", "s", "h", "a")
        assert "JiraAgent error" in result or "error" in result.lower()
