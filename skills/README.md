# Native Agent Skills (Filesystem-based)

This folder holds **native agent skills** for the SRE multi-agent pipeline. Each skill is a directory with a `SKILL.md` file (YAML frontmatter + system prompt body). Prompts are loaded at runtime via `skills.loader.get_system_prompt("<skill_name>")`.

## Conventions

- **One folder per skill**, one `SKILL.md` per folder.
- **SKILL.md**: YAML frontmatter (`name`, `description`) followed by the system prompt text. The body is what agents use as their system prompt.

## Skill types

- **Agent-only skills** (orchestrator, metrics, logs, deploy, jira): Provide only a system prompt. The agent module in `agents/` loads it and is itself exposed as a tool to the orchestrator.
- **Sharable skills as tools**: Provide a system prompt plus a Python `@tool` in this folder. Register the tool in `skills/tools.py` as `SHARABLE_SKILL_TOOLS` so any agent (orchestrator or specialist) can attach it via `tools=[..., *SHARABLE_SKILL_TOOLS]`.

## Adding a skill

1. **Agent-only**: Create `skills/<name>/SKILL.md` with frontmatter and prompt body. In the agent code, use `get_system_prompt("<name>")` when building the `Agent`. If it’s a new specialist, add it to the orchestrator’s `tools` and to `CLAUDE.md`.
2. **Sharable**: Same as above, plus add a module under `skills/` that defines a `@tool` function (wrapping an inner Agent with `get_system_prompt("<name>")`), then add that tool to `SHARABLE_SKILL_TOOLS` in `skills/tools.py`.
