"""Validate candidate profile payloads."""

from __future__ import annotations

import argparse
from typing import Any

from .common import CliResult, add_io_args, load_data, validate_schema, write_json


def validate_candidate(candidate: dict[str, Any]) -> CliResult:
    errors = validate_schema(candidate, "candidate_profile")
    warnings: list[str] = []

    if candidate.get("score") is None:
        errors.append("score: required for formal planning")
    if candidate.get("rank") is None:
        errors.append("rank: required for formal planning")
    if not candidate.get("province"):
        errors.append("province: required for province adapter loading")
    if not candidate.get("target_batch"):
        errors.append("target_batch: required for admission unit matching")

    exam_model = str(candidate.get("exam_model") or "")
    if exam_model in {"3+1+2", "3+3"} and not candidate.get("selected_subjects"):
        errors.append("selected_subjects: required when exam_model is 3+1+2 or 3+3")

    preferred = set(candidate.get("preferred_majors") or [])
    rejected = set(candidate.get("absolutely_rejected_majors") or [])
    conflict = sorted(preferred.intersection(rejected))
    if conflict:
        errors.append(f"major_preferences: preferred and absolutely rejected overlap: {', '.join(conflict)}")

    if candidate.get("budget_per_year") is not None and not candidate.get("budget_type"):
        warnings.append("budget_type: budget_per_year is set but budget_type is missing")
    if candidate.get("can_accept_adjustment") is None:
        warnings.append("can_accept_adjustment: missing; adjustment risk cannot be fully evaluated")
    if not candidate.get("career_goals"):
        warnings.append("career_goals: missing; career-path fit explanation will be weak")

    return CliResult(valid=not errors, errors=errors, warnings=warnings)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a candidate profile.")
    add_io_args(parser)
    args = parser.parse_args()
    payload = load_data(args.input)
    candidate = payload.get("candidate_profile", payload) if isinstance(payload, dict) else payload
    result = validate_candidate(candidate)
    output = result.to_dict()
    if args.output:
        write_json(args.output, output)
    else:
        print_json(output)
    return 0 if result.valid else 1


def print_json(data: Any) -> None:
    import json

    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
