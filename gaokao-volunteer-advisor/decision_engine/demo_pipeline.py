"""Run a minimal end-to-end decision-engine demo on a sample case.

Supports an optional --package-manifest argument. When provided, source
validation is extended with package cross-referencing via source_linker, and
the final review receives the cross-validation result.
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import list_from_payload, load_data, validate_schema, write_json
from .explanation_builder import build_explanations
from .final_reviewer import review_plan
from .fit_scorer import score_units
from .hard_filter import evaluate_units
from .major_exit_analyzer import analyze_units
from .plan_generator import generate_plan
from .risk_ranker import rank_units
from .validate_candidate import validate_candidate
from .validate_source import validate_sources, validate_sources_with_package


def run_demo(
    case_payload: dict[str, Any],
    package: dict[str, Any] | None = None,
) -> dict[str, Any]:
    candidate = case_payload["candidate_profile"]
    admission_units = list_from_payload(case_payload, "admission_units")
    source_documents = list_from_payload(case_payload, "source_documents")

    candidate_validation = validate_candidate(candidate).to_dict()

    package_link_result: dict[str, Any] | None = None
    if package:
        from .source_linker import validate_case_against_package
        pkg_xref = validate_case_against_package(case_payload, package)
        source_validation = validate_sources_with_package(case_payload, package)
        package_link_result = pkg_xref
    elif source_documents:
        source_validation = validate_sources(source_documents)
    else:
        # No source documents provided. Valid only when there are also no admission units
        # (profiler-only / draft mode). If units exist without sources, treat as invalid.
        source_validation = {
            "valid": len(admission_units) == 0,
            "source_count": 0,
            "results": [],
        }

    unit_schema_errors = {
        unit.get("unit_id", f"unit_{index}"): validate_schema(unit, "admission_unit")
        for index, unit in enumerate(admission_units, start=1)
    }
    hard_filter_results = evaluate_units(candidate, admission_units)
    risk_results = rank_units(candidate, admission_units, hard_filter_results)
    fit_scores = score_units(candidate, admission_units, hard_filter_results, risk_results)
    major_exit_profiles = analyze_units(admission_units, candidate=candidate)
    volunteer_plan = generate_plan(candidate, admission_units, hard_filter_results, risk_results, fit_scores)
    explanation_result = build_explanations(
        candidate,
        admission_units,
        hard_filter_results,
        risk_results,
        fit_scores,
        major_exit_profiles,
        volunteer_plan,
    )
    final_review = review_plan(
        volunteer_plan,
        hard_filter_results,
        risk_results,
        candidate_validation,
        source_validation,
        package_link_result=package_link_result,
    )

    result: dict[str, Any] = {
        "case_id": case_payload.get("case_id"),
        "candidate_validation": candidate_validation,
        "source_validation": source_validation,
        "unit_schema_errors": unit_schema_errors,
        "hard_filter_results": hard_filter_results,
        "risk_results": risk_results,
        "fit_scores": fit_scores,
        "major_exit_profiles": major_exit_profiles,
        "volunteer_plan": volunteer_plan,
        "explanation_result": explanation_result,
        "final_review": final_review,
        "summary": {
            "candidate_valid": candidate_validation["valid"],
            "sources_valid": source_validation["valid"],
            "admission_unit_count": len(admission_units),
            "excluded_count": sum(1 for item in hard_filter_results if item["status"] == "exclude"),
            "final_plan_blocked_count": sum(1 for item in hard_filter_results if item["status"] == "not_final_plan"),
            "safety_candidate_count": sum(1 for item in risk_results if item["can_be_safety"]),
            "manual_review_count": sum(1 for item in hard_filter_results if item["review_required"]),
            "plan_count": sum(1 for p in (volunteer_plan.get("plans") or []) if p.get("volunteers")),
            "total_strategy_count": len(volunteer_plan.get("plans") or []),
            "volunteer_plan_schema_error_count": len(volunteer_plan.get("schema_errors") or []),
            "final_review_passed": final_review["passed"],
            "final_review_blocking_count": len(final_review.get("blocking_issues") or []),
            "scored_unit_count": len(fit_scores),
            "major_exit_kb_gap_count": sum(
                1 for p in major_exit_profiles if p.get("evidence", {}).get("gaps")
            ),
            "explanation_unit_count": len(explanation_result.get("unit_explanations") or []),
            "explanation_excluded_count": len(explanation_result.get("excluded_unit_explanations") or []),
            "volatile_unit_note_count": len(explanation_result.get("volatile_unit_notes") or []),
        },
    }
    if package_link_result:
        result["package_xref"] = package_link_result
        result["summary"]["package_id"] = package_link_result.get("package_id")
        result["summary"]["package_valid"] = package_link_result.get("valid")
        result["summary"]["unresolved_source_count"] = len(
            (package_link_result.get("link_result") or {}).get("unresolved_ids") or []
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the minimal Gaokao advisor demo pipeline.")
    parser.add_argument("--case", required=True, help="Sample case JSON path.")
    parser.add_argument("--output", help="Optional output JSON path.")
    parser.add_argument(
        "--package-manifest",
        help="Optional path to data package manifest.json for source cross-validation.",
    )
    args = parser.parse_args()

    package: dict[str, Any] | None = None
    if args.package_manifest:
        from .data_builder import load_package
        package = load_package(args.package_manifest)

    result = run_demo(load_data(args.case), package=package)
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    has_schema_errors = any(result["unit_schema_errors"].values())
    has_plan_errors = bool(result["volunteer_plan"].get("schema_errors"))
    candidate_ok = result["candidate_validation"]["valid"]
    sources_ok = result["source_validation"]["valid"]
    return 0 if candidate_ok and sources_ok and not has_schema_errors and not has_plan_errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
