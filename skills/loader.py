"""Load filesystem-based skill definitions (SKILL.md) for multi-agent prompts.

Each skill lives under skills/<skill_name>/SKILL.md with YAML frontmatter and
a body used as the system prompt. No extra dependencies; frontmatter parsed
with stdlib.
"""

import re
from pathlib import Path

SKILLS_ROOT = Path(__file__).resolve().parent


def _parse_frontmatter(content: str) -> tuple[dict, str]:
    """Split frontmatter and body. Returns (meta_dict, body_str)."""
    if not content.strip().startswith("---"):
        return {}, content.strip()
    parts = content.strip().split("---", 2)
    if len(parts) < 3:
        return {}, content.strip()
    meta_block = parts[1].strip()
    body = parts[2].strip()
    meta: dict[str, str] = {}
    for line in meta_block.splitlines():
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            meta[m.group(1)] = m.group(2).strip().strip("'\"").strip()
    return meta, body


def get_system_prompt(skill_name: str) -> str:
    """Load the system prompt body for a skill from skills/<skill_name>/SKILL.md.

    Args:
        skill_name: Directory name under skills/ (e.g. 'orchestrator', 'metrics').

    Returns:
        The prompt text (body after frontmatter).

    Raises:
        FileNotFoundError: If skills/<skill_name>/SKILL.md does not exist.
    """
    path = SKILLS_ROOT / skill_name / "SKILL.md"
    if not path.is_file():
        raise FileNotFoundError(f"Skill not found: {path}")
    text = path.read_text(encoding="utf-8")
    _, body = _parse_frontmatter(text)
    return body


def get_skill_meta(skill_name: str) -> dict[str, str]:
    """Load frontmatter (name, description) for a skill.

    Args:
        skill_name: Directory name under skills/.

    Returns:
        Dict with at least 'name' and 'description' if present in SKILL.md.
    """
    path = SKILLS_ROOT / skill_name / "SKILL.md"
    if not path.is_file():
        raise FileNotFoundError(f"Skill not found: {path}")
    text = path.read_text(encoding="utf-8")
    meta, _ = _parse_frontmatter(text)
    return meta
