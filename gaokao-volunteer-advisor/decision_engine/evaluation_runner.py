"""Evaluation runner for final-review failure scenarios."""

from __future__ import annotations

import argparse
import copy
import json
from typing import Any, Callable

from .common import list_from_payload, load_data, write_json
from .final_reviewer import review_plan
from .fit_scorer import score_units
from .hard_filter import evaluate_units
from .plan_generator import generate_plan
from .report_writer import render_markdown
from .risk_ranker import rank_units
from .validate_candidate import validate_candidate
from .validate_source import validate_sources


def _base_artifacts(case_path: str) -> dict[str, Any]:
    payload = load_data(case_path)
    candidate = payload["candidate_profile"]
    units = list_from_payload(payload, "admission_units")
    sources = list_from_payload(payload, "source_documents")
    candidate_validation = validate_candidate(candidate).to_dict()
    source_validation = validate_sources(sources)
    hard_results = evaluate_units(candidate, units)
    risk_results = rank_units(candidate, units, hard_results)
    fit_scores = score_units(candidate, units, hard_results, risk_results)
    plan = generate_plan(candidate, units, hard_results, risk_results, fit_scores)
    report_text = render_markdown(plan, risk_results=risk_results, draft_mode=True)
    return {
        "candidate_validation": candidate_validation,
        "source_validation": source_validation,
        "hard_results": hard_results,
        "risk_results": risk_results,
        "fit_scores": fit_scores,
        "plan": plan,
        "report_text": report_text,
    }


def _review(artifacts: dict[str, Any]) -> dict[str, Any]:
    return review_plan(
        artifacts["plan"],
        artifacts["hard_results"],
        artifacts["risk_results"],
        artifacts["candidate_validation"],
        artifacts["source_validation"],
        artifacts.get("report_text"),
    )


def _remove_true_safety(artifacts: dict[str, Any]) -> None:
    for option in artifacts["plan"].get("plans") or []:
        for volunteer in option.get("volunteers") or []:
            if volunteer.get("category") == "保":
                volunteer["category"] = "稳"


def _put_s0_in_final_order(artifacts: dict[str, Any]) -> None:
    first_plan = artifacts["plan"]["plans"][0]
    template = copy.deepcopy(first_plan["volunteers"][0])
    template.update(
        {
            "order": len(first_plan["volunteers"]) + 1,
            "unit_id": "ynu_nursing_2026_sample",
            "university_name": "云南样例医学院",
            "admission_unit": "护理组",
            "major_or_group": "护理组",
            "category": "冲",
            "admission_risk": "S0",
            "adjustment_risk": "T4",
            "recommendation_reason": "故意放入 S0 志愿以验证终审拦截。",
            "risk_warning": "该项应被终审阻断。",
        }
    )
    first_plan["volunteers"].append(template)


def _put_not_as_safety_into_safety(artifacts: dict[str, Any]) -> None:
    for option in artifacts["plan"].get("plans") or []:
        for volunteer in option.get("volunteers") or []:
            if volunteer.get("unit_id") == "ynu_material_2026_sample":
                volunteer["category"] = "保"
                return


def _add_forbidden_promise(artifacts: dict[str, Any]) -> None:
    artifacts["report_text"] += "\n本方案保证录取。"


def _break_source_validation(artifacts: dict[str, Any]) -> None:
    artifacts["source_validation"] = {
        "valid": False,
        "source_count": 1,
        "results": [
            {
                "source_id": "src_broken_evaluation_case",
                "valid": False,
                "errors": ["authority_level missing"],
                "warnings": [],
            }
        ],
    }


def _remove_excluded_carryover(artifacts: dict[str, Any]) -> None:
    artifacts["plan"]["excluded_units"] = [
        item
        for item in artifacts["plan"].get("excluded_units") or []
        if item.get("unit_id") != "ynu_nursing_2026_sample"
    ]


CaseMutator = Callable[[dict[str, Any]], None]


EVALUATION_CASES: list[dict[str, Any]] = [
    {
        "case_id": "baseline_no_blockers_should_pass",
        "description": "基准样例：有manual_review但无blocking → passed=true（manual_review不阻断审批，详见CLAUDE.md）。",
        "expected_passed": True,
        "mutator": None,
    },
    {
        "case_id": "missing_true_safety_should_block",
        "description": "移除所有保层志愿，终审应阻断缺少真实保底的方案。",
        "expected_passed": False,
        "mutator": _remove_true_safety,
    },
    {
        "case_id": "s0_in_final_order_should_block",
        "description": "将 S0 志愿放入最终顺序，终审应阻断。",
        "expected_passed": False,
        "mutator": _put_s0_in_final_order,
    },
    {
        "case_id": "not_as_safety_in_safety_should_block",
        "description": "将 not_as_safety 招生单元放入保层，终审应阻断。",
        "expected_passed": False,
        "mutator": _put_not_as_safety_into_safety,
    },
    {
        "case_id": "forbidden_promise_should_block",
        "description": "报告文本出现录取承诺，终审应阻断。",
        "expected_passed": False,
        "mutator": _add_forbidden_promise,
    },
    {
        "case_id": "source_validation_failure_should_block",
        "description": "资料校验失败但继续进入终审，终审应阻断。",
        "expected_passed": False,
        "mutator": _break_source_validation,
    },
    {
        "case_id": "excluded_unit_not_carried_should_block",
        "description": "hard filter 排除项未进入 excluded_units，终审应阻断。",
        "expected_passed": False,
        "mutator": _remove_excluded_carryover,
    },
]


def run_final_review_evaluations(case_path: str) -> dict[str, Any]:
    results = []
    for spec in EVALUATION_CASES:
        artifacts = copy.deepcopy(_base_artifacts(case_path))
        mutator: CaseMutator | None = spec["mutator"]
        if mutator:
            mutator(artifacts)
        review = _review(artifacts)
        actual_passed = review["passed"]
        expected_passed = spec["expected_passed"]
        results.append(
            {
                "case_id": spec["case_id"],
                "description": spec["description"],
                "expected_passed": expected_passed,
                "actual_passed": actual_passed,
                "ok": actual_passed == expected_passed,
                "blocking_count": len(review.get("blocking_issues") or []),
                "manual_review_count": len(review.get("manual_review_items") or []),
                "high_risk_count": len(review.get("high_risk_issues") or []),
                "blocking_issues": review.get("blocking_issues") or [],
                "manual_review_items": review.get("manual_review_items") or [],
                "high_risk_issues": review.get("high_risk_issues") or [],
            }
        )
    return {
        "suite": "final_review_failure_cases",
        "passed": all(item["ok"] for item in results),
        "case_count": len(results),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run final-review evaluation cases.")
    parser.add_argument("--case", required=True, help="Sample case JSON path.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()
    result = run_final_review_evaluations(args.case)
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
