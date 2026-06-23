"""Minimal hard-filter engine for admission units."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import (
    ROOT,
    all_overlap,
    has_overlap,
    list_from_payload,
    load_data,
    text_values,
    validate_schema,
    write_json,
)


def _infer_traditional_subjects(candidate: dict[str, Any]) -> set[str]:
    """Infer implicit subject set for traditional 文理省份 when selected_subjects is missing."""
    subject_category = str(candidate.get("subject_category") or "")
    if "理科" in subject_category or "理工" in subject_category:
        return {"物理", "化学", "生物"}
    if "文科" in subject_category or "文史" in subject_category:
        return {"政治", "历史", "地理"}
    return set()


STATUS_PRIORITY = {
    "pass": 0,
    "manual_review_required": 1,  # needs review but still usable as 保底 after review
    "not_as_safety": 2,           # hard constraint: usable in plan but NEVER as 保底
    "not_final_plan": 3,
    "exclude": 4,
}


def _raise_status(current: str, candidate: str) -> str:
    return candidate if STATUS_PRIORITY[candidate] > STATUS_PRIORITY[current] else current


def _add(
    result: dict[str, Any],
    status: str,
    rule: str,
    message: str,
    review: bool = False,
) -> None:
    result["status"] = _raise_status(result["status"], status)
    result["matched_rules"].append(rule)
    if review or status == "manual_review_required":
        result["review_required"].append(message)
    else:
        result["failed_reasons"].append(message)


def evaluate_unit(candidate: dict[str, Any], unit: dict[str, Any]) -> dict[str, Any]:
    unit_id = unit.get("unit_id")
    if unit_id is None:
        return {
            "unit_id": None,
            "status": "manual_review_required",
            "failed_reasons": [],
            "review_required": ["招生单元缺少 unit_id，无法进行后续匹配。请检查数据来源并补充唯一标识。"],
            "matched_rules": ["unit_id_missing"],
            "schema_errors": ["unit_id: required field is missing — cannot proceed with downstream matching"],
        }
    result = {
        "unit_id": unit_id,
        "status": "pass",
        "failed_reasons": [],
        "review_required": [],
        "matched_rules": [],
    }

    if not unit.get("official_plan_source"):
        _add(result, "not_final_plan", "official_plan_source_missing", "缺少当年官方招生计划来源，不能进入最终志愿顺序。")
    if not unit.get("charter_source"):
        _add(result, "manual_review_required", "admission_charter_missing",
             "缺少招生章程来源，无法验证调剂范围、体检限制、单科要求。获得章程后需人工复核方可作为保底。", True)
    if unit.get("source_conflict"):
        _add(result, "manual_review_required", "source_conflict", "招生单元存在来源冲突，需要人工核对。", True)
    if unit.get("source_level") in {"B2", "C", "unknown", ""}:
        _add(result, "manual_review_required", "source_level_low", "招生单元缺少高权威官方来源，需要人工复核。", True)

    selected_subjects = set(candidate.get("selected_subjects") or [])
    effective_subjects = selected_subjects
    if not selected_subjects:
        effective_subjects = _infer_traditional_subjects(candidate)
    subject_requirement = unit.get("selected_subject_requirement")
    if subject_requirement is None:
        _add(result, "manual_review_required", "subject_requirement_unknown", "选科要求未知，需要核对招生计划。", True)
    elif subject_requirement and not set(subject_requirement).issubset(effective_subjects):
        _add(result, "exclude", "selected_subject_not_match", "考生选科不满足招生单元选科要求。")

    physical_limits = candidate.get("physical_exam_limits") or []
    # Accept both Chinese and English tokens so the rule fires regardless of how
    # the profiler recorded the limit (色盲 / color_blindness, 色弱 / color_weakness).
    if unit.get("restricts_color_blindness") and has_overlap(physical_limits, ["色盲", "color_blindness"]):
        _add(result, "manual_review_required", "color_blindness_limit", "体检色盲限制可能冲突，需要以章程复核。", True)
    if unit.get("restricts_color_weakness") and has_overlap(physical_limits, ["色弱", "color_weakness"]):
        _add(result, "manual_review_required", "color_weakness_limit", "体检色弱限制可能冲突，需要以章程复核。", True)

    single_min = unit.get("single_subject_min_score")
    single_requirements = unit.get("single_subject_requirements") or []
    single_scores = candidate.get("single_subject_scores") or {}
    if single_min is not None and single_requirements:
        for subject in single_requirements:
            if single_scores.get(subject) is not None and single_scores[subject] < single_min:
                _add(result, "exclude", "single_subject_below_required", "单科成绩低于招生要求。")
                break

    lang_req = unit.get("foreign_language_requirement")
    if lang_req and candidate.get("foreign_language_type") and candidate.get("foreign_language_type") not in str(lang_req):
        _add(result, "exclude", "foreign_language_not_match", "外语语种不满足招生要求。")
    if unit.get("oral_test_required") and candidate.get("oral_test_status") != "passed":
        _add(result, "manual_review_required", "oral_test_required", "招生单元要求口试，考生口试状态未通过或未知。", True)

    budget = candidate.get("budget_per_year")
    cost = unit.get("estimated_total_cost_per_year") or unit.get("tuition")
    if budget is not None and cost is not None and cost > budget:
        if candidate.get("budget_type") == "hard":
            gap = cost - budget
            _add(result, "exclude", "tuition_exceeds_hard_budget",
                 f"费用{int(cost)}元/年超过家庭硬预算{int(budget)}元/年（超出{int(gap)}元）。")
        else:
            _add(result, "manual_review_required", "tuition_exceeds_soft_budget", "费用超过家庭预期预算，需要确认。", True)

    if unit.get("campus") and str(unit["campus"]).strip() in [str(c).strip() for c in (candidate.get("rejected_campuses") or [])]:
        _add(result, "exclude", "rejected_campus", "招生单元所在校区为考生明确不接受校区。")

    unit_majors = text_values(unit.get("majors") or ([unit.get("major_name")] if unit.get("major_name") else []))
    rejected = candidate.get("rejected_majors") or []
    absolutely_rejected = candidate.get("absolutely_rejected_majors") or []
    if unit_majors and has_overlap(unit_majors, absolutely_rejected):
        _add(result, "not_as_safety", "group_contains_absolutely_rejected_major", "专业组或招生单元包含考生绝对排斥专业，不得作为保底。")
    if unit_majors and rejected and all_overlap(unit_majors, rejected):
        _add(result, "exclude", "group_all_majors_unacceptable", "招生单元内专业整体不符合考生偏好。")

    # 服从调剂专业组内可接受性验证
    adjustment_major_list = unit.get("adjustment_major_list") or []
    if adjustment_major_list:
        if has_overlap(adjustment_major_list, absolutely_rejected):
            _add(result, "not_as_safety", "adjustment_scope_contains_absolutely_rejected",
                 "服从调剂范围包含考生绝对排斥专业，录取后若被调剂将面临退档风险，不得作为保底。")
            _add(result, "manual_review_required", "adjustment_scope_needs_review",
                 "核对调剂范围：含绝对排斥专业，须向家庭说明退档风险后再决定是否勾选服从调剂。", True)
        elif has_overlap(adjustment_major_list, rejected):
            _add(result, "manual_review_required", "adjustment_scope_contains_rejected",
                 "服从调剂范围含不愿意读的专业，需明确告知家庭退档或被调剂到该专业的风险。", True)

    # 考生拒绝调剂但招生单元存在调剂
    if candidate.get("can_accept_adjustment") is False and unit.get("has_adjustment") is True:
        _add(result, "not_as_safety", "candidate_refused_adjustment",
             "考生不服从专业调剂，但该招生单元存在专业调剂；若专业分数不够将被退档，不得作为保底。")

    # 独立学院转设民办本科：提示核实办学资质与就业情况
    if unit.get("is_converted_independent_college"):
        _add(result, "manual_review_required", "converted_independent_college",
             "该校为独立学院近年转设民办本科，请核实当前招生资质、师资质量和就业情况后再行决策。", True)

    # 中外合办学费大幅超出家庭预算（在已有 is_sino_foreign 排除规则基础上补充费用检查）
    family_constraints = candidate.get("family_constraints") or {}
    if unit.get("is_sino_foreign") and family_constraints.get("can_accept_sino_foreign") is not True:
        cost = unit.get("estimated_total_cost_per_year") or unit.get("tuition") or 0
        budget = candidate.get("budget_per_year") or 0
        if budget and cost and cost > budget * 1.5:
            _add(result, "exclude", "sino_foreign_tuition_far_exceeds_budget",
                 f"中外合办项目年费用约{cost:.0f}元，远超家庭预算（{budget:.0f}元）且考生未接受中外合作，不建议报考。")

    schema_errors = validate_schema(result, "hard_filter_result")
    if schema_errors:
        result["schema_errors"] = schema_errors
    return result


def evaluate_units(candidate: dict[str, Any], units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [evaluate_unit(candidate, unit) for unit in units]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run minimal hard filters for admission units.")
    parser.add_argument("--input", required=True, help="Case JSON with candidate_profile and admission_units.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()
    payload = load_data(args.input)
    candidate = payload["candidate_profile"]
    units = list_from_payload(payload, "admission_units")
    result = {"results": evaluate_units(candidate, units)}
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
