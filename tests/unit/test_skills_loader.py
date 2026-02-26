"""Unit tests for skills/loader.py — SKILL.md parsing and prompt loading.

Tests verify:
  - get_system_prompt() returns the body of an existing SKILL.md
  - get_skill_meta() returns the YAML frontmatter dict
  - FileNotFoundError for missing skills
  - Frontmatter parsing handles no-frontmatter and malformed cases
"""

import pytest

from skills.loader import _parse_frontmatter, get_skill_meta, get_system_prompt


# ── Frontmatter parser unit tests ─────────────────────────────────────────────

class TestParseFrontmatter:
    def test_no_frontmatter_returns_empty_meta_and_full_body(self):
        content = "You are an SRE expert."
        meta, body = _parse_frontmatter(content)
        assert meta == {}
        assert body == "You are an SRE expert."

    def test_frontmatter_extracted_correctly(self):
        content = "---\nname: orchestrator\ndescription: SRE master agent\n---\nPrompt body here."
        meta, body = _parse_frontmatter(content)
        assert meta["name"] == "orchestrator"
        assert meta["description"] == "SRE master agent"
        assert body == "Prompt body here."

    def test_body_stripped_of_whitespace(self):
        content = "---\nname: test\n---\n\n  Prompt body.  \n"
        _, body = _parse_frontmatter(content)
        assert body == "Prompt body."

    def test_quoted_values_unquoted(self):
        content = "---\nname: 'my-skill'\ndescription: \"an agent\"\n---\nbody"
        meta, _ = _parse_frontmatter(content)
        assert meta["name"] == "my-skill"
        assert meta["description"] == "an agent"

    def test_incomplete_frontmatter_returns_full_content_as_body(self):
        content = "---\nname: broken"  # no closing ---
        meta, body = _parse_frontmatter(content)
        assert meta == {}
        assert content.strip() in body

    def test_multiline_body_preserved(self):
        content = "---\nname: x\n---\nLine one.\nLine two.\nLine three."
        _, body = _parse_frontmatter(content)
        assert "Line one." in body
        assert "Line two." in body
        assert "Line three." in body


# ── get_system_prompt integration with real SKILL.md files ────────────────────

class TestGetSystemPrompt:
    @pytest.mark.parametrize("skill_name", ["orchestrator", "metrics", "logs", "deploy", "jira"])
    def test_known_skill_returns_non_empty_string(self, skill_name):
        prompt = get_system_prompt(skill_name)
        assert isinstance(prompt, str)
        assert len(prompt) > 20

    def test_orchestrator_prompt_mentions_workflow(self):
        prompt = get_system_prompt("orchestrator")
        assert "workflow" in prompt.lower() or "agent" in prompt.lower()

    def test_metrics_prompt_mentions_metrics(self):
        prompt = get_system_prompt("metrics")
        assert "metric" in prompt.lower() or "anomal" in prompt.lower()

    def test_logs_prompt_mentions_logs(self):
        prompt = get_system_prompt("logs")
        assert "log" in prompt.lower() or "error" in prompt.lower()

    def test_deploy_prompt_mentions_deployment(self):
        prompt = get_system_prompt("deploy")
        assert "deploy" in prompt.lower() or "rollout" in prompt.lower()

    def test_jira_prompt_mentions_ticket(self):
        prompt = get_system_prompt("jira")
        assert "jira" in prompt.lower() or "ticket" in prompt.lower() or "issue" in prompt.lower()

    def test_missing_skill_raises_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            get_system_prompt("nonexistent_skill_xyz")


# ── get_skill_meta integration with real SKILL.md files ──────────────────────

class TestGetSkillMeta:
    @pytest.mark.parametrize("skill_name", ["orchestrator", "metrics", "logs", "deploy", "jira"])
    def test_known_skill_returns_dict(self, skill_name):
        meta = get_skill_meta(skill_name)
        assert isinstance(meta, dict)

    @pytest.mark.parametrize("skill_name", ["orchestrator", "metrics", "logs", "deploy", "jira"])
    def test_meta_has_name_field(self, skill_name):
        meta = get_skill_meta(skill_name)
        assert "name" in meta

    @pytest.mark.parametrize("skill_name", ["orchestrator", "metrics", "logs", "deploy", "jira"])
    def test_meta_has_description_field(self, skill_name):
        meta = get_skill_meta(skill_name)
        assert "description" in meta

    def test_orchestrator_name_matches_skill(self):
        meta = get_skill_meta("orchestrator")
        assert meta["name"] == "orchestrator"

    def test_missing_skill_raises_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            get_skill_meta("nonexistent_skill_xyz")
