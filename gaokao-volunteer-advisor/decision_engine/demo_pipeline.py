"""Run a minimal end-to-end decision-engine demo on a sample case."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import list_from_payload, load_data, validate_schema, write_json
from .final_reviewer import review_plan
from .hard_filter import evaluate_units
from .plan_generator import generate_plan
from .risk_ranker import rank_units
from .validate_candidate import validate_candidate
from .validate_source import validate_sources


def run_demo(case_payload: dict[str, Any]) -> dict[str, Any]:
    candidate = case_payload["candidate_profile"]
    admission_units = list_from_payload(case_payload, "admission_units")
    source_documents = list_from_payload(case_payload, "source_documents")

    candidate_validation = validate_candidate(candidate).to_dict()
    source_validation = validate_sources(source_documents) if source_documents else {
        "valid": False,
        "source_count": 0,
        "results": [],
    }

    unit_schema_errors = {
        unit.get("unit_id", f"unit_{index}"): validate_schema(unit, "admission_unit")
        for index, unit in enumerate(admission_units, start=1)
    }
    hard_filter_results = evaluate_units(candidate, admission_units)
    risk_results = rank_units(candidate, admission_units, hard_filter_results)
    volunteer_plan = generate_plan(candidate, admission_units, hard_filter_results, risk_results)
    final_review = review_plan(
        volunteer_plan,
        hard_filter_results,
        risk_results,
        candidate_validation,
        source_validation,
    )

    return {
        "case_id": case_payload.get("case_id"),
        "candidate_validation": candidate_validation,
        "source_validation": source_validation,
        "unit_schema_errors": unit_schema_errors,
        "hard_filter_results": hard_filter_results,
        "risk_results": risk_results,
        "volunteer_plan": volunteer_plan,
        "final_review": final_review,
        "summary": {
            "candidate_valid": candidate_validation["valid"],
            "sources_valid": source_validation["valid"],
            "admission_unit_count": len(admission_units),
            "excluded_count": sum(1 for item in hard_filter_results if item["status"] == "exclude"),
            "final_plan_blocked_count": sum(1 for item in hard_filter_results if item["status"] == "not_final_plan"),
            "safety_candidate_count": sum(1 for item in risk_results if item["can_be_safety"]),
            "manual_review_count": sum(1 for item in hard_filter_results if item["review_required"]),
            "plan_count": len(volunteer_plan.get("plans") or []),
            "volunteer_plan_schema_error_count": len(volunteer_plan.get("schema_errors") or []),
            "final_review_passed": final_review["passed"],
            "final_review_blocking_count": len(final_review.get("blocking_issues") or []),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the minimal Gaokao advisor demo pipeline.")
    parser.add_argument("--case", required=True, help="Sample case JSON path.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()

    result = run_demo(load_data(args.case))
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    has_schema_errors = any(result["unit_schema_errors"].values())
    has_plan_errors = bool(result["volunteer_plan"].get("schema_errors"))
    return 0 if result["candidate_validation"]["valid"] and not has_schema_errors and not has_plan_errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
