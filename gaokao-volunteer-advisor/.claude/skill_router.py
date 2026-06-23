"""Skill router for Gaokao Volunteer Advisor Claude Code plugin.

Reads a skill's SKILL.md and outputs JSON for UserPromptSubmit hooks.
Usage: python .claude/skill_router.py <skill-name>
"""

import json
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent / "skills"

_ENCODING = (getattr(sys.stdout, "encoding", None) or "").lower().replace("-", "")
if _ENCODING and _ENCODING not in ("utf8", "utf8sig") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
del _ENCODING


def route_skill(skill_name: str, user_request: str = "") -> str:
    """Read skill SKILL.md and return the modified prompt as JSON."""
    skill_md = SKILLS_DIR / skill_name / "SKILL.md"
    if not skill_md.exists():
        return json.dumps({
            "decision": "block",
            "reason": f"Skill '{skill_name}' not found at {skill_md}"
        })

    skill_content = skill_md.read_text(encoding="utf-8")

    # The skill content is prepended as system context, with the user's
    # original prompt (without the slash command prefix) preserved.
    instruction = (
        f"<gaokao-skill name=\"{skill_name}\">\n"
        f"{skill_content}\n"
        f"</gaokao-skill>\n\n"
        f"Execute the above skill instructions. Follow all rules, "
        f"use the deterministic Python scripts where applicable, "
        f"and never promise guaranteed admission."
    )
    if user_request:
        instruction += (
            "\n\n"
            "Original user request after the slash command:\n"
            f"{user_request}"
        )

    return json.dumps({
        "decision": "allow",
        "modifiedPrompt": instruction
    }, ensure_ascii=False)


def route_master_controller() -> str:
    """Special handler for the master controller - runs full workflow."""
    return route_skill("gaokao-master-controller")


if __name__ == "__main__":
    # Read the hook input from stdin
    hook_input = json.loads(sys.stdin.read())
    user_prompt = hook_input.get("prompt", "")
    stripped_prompt = user_prompt.strip()

    # Determine which skill to route to based on the prompt
    skill_map = {
        "/gaokao-master-controller": "gaokao-master-controller",
        "/gaokao-intake-diagnostic": "gaokao-intake-diagnostic",
        "/gaokao-major-funnel": "gaokao-major-funnel",
        "/gaokao-candidate-profiler": "gaokao-candidate-profiler",
        "/gaokao-province-rules": "gaokao-province-rules",
        "/gaokao-source-governance": "gaokao-source-governance",
        "/gaokao-admission-unit": "gaokao-admission-unit",
        "/gaokao-hard-filter": "gaokao-hard-filter",
        "/gaokao-risk-ranker": "gaokao-risk-ranker",
        "/gaokao-fit-scorer": "gaokao-fit-scorer",
        "/gaokao-major-exit": "gaokao-major-exit",
        "/gaokao-major-confusion-guard": "gaokao-major-confusion-guard",
        "/gaokao-career-path": "gaokao-career-path",
        "/gaokao-city-industry": "gaokao-city-industry",
        "/gaokao-university-profile": "gaokao-university-profile",
        "/gaokao-annual-data-builder": "gaokao-annual-data-builder",
        "/gaokao-plan-generator": "gaokao-plan-generator",
        "/gaokao-explanation-builder": "gaokao-explanation-builder",
        "/gaokao-final-reviewer": "gaokao-final-reviewer",
        "/gaokao-report-writer": "gaokao-report-writer",
        "/gaokao-holland-test": "gaokao-holland-test",
        "/gaokao-vocational-upgrade-path": "gaokao-vocational-upgrade-path",
        "/gaokao-stakeholder-alignment": "gaokao-stakeholder-alignment",
    }

    # Find the matching skill
    matched_skill = None
    trailing_request = ""
    for prefix, skill_name in skill_map.items():
        if stripped_prompt.startswith(prefix):
            matched_skill = skill_name
            trailing_request = stripped_prompt[len(prefix):].strip()
            break

    if matched_skill:
        result = route_skill(matched_skill, trailing_request)
        print(result)
    else:
        # Not a gaokao command, pass through unchanged
        print(json.dumps({"decision": "allow"}, ensure_ascii=False))
