"""Final review gate for generated volunteer plans and reports."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .common import list_from_payload, load_data, validate_schema, write_json


FORBIDDEN_PROMISES = [
    "一定录取",
    "保证录取",
    "必上",
    "稳录",
    "保录",
    "包录取",
    "绝对安全",
    "零风险",
    "100%",
    "百分之百",
]


def _collect_volunteers(plan: dict[str, Any]) -> list[dict[str, Any]]:
    return [item for option in plan.get("plans") or [] for item in option.get("volunteers") or []]


def _unit_ids(items: list[dict[str, Any]]) -> set[str]:
    return {item.get("unit_id") for item in items if item.get("unit_id")}


def _hard_results_by_status(hard_results: list[dict[str, Any]], statuses: set[str]) -> list[dict[str, Any]]:
    return [item for item in hard_results if item.get("status") in statuses]


def _risk_by_id(risk_results: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {item["unit_id"]: item for item in risk_results if item.get("unit_id")}


def review_plan(
    plan: dict[str, Any],
    hard_results: list[dict[str, Any]] | None = None,
    risk_results: list[dict[str, Any]] | None = None,
    candidate_validation: dict[str, Any] | None = None,
    source_validation: dict[str, Any] | None = None,
    report_text: str | None = None,
    package_link_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    hard_results = hard_results or []
    risk_results = risk_results or []
    risk_map = _risk_by_id(risk_results)
    volunteers = _collect_volunteers(plan)
    volunteer_ids = _unit_ids(volunteers)
    excluded_ids = _unit_ids(plan.get("excluded_units") or [])

    blocking: list[str] = []
    high_risk: list[str] = []
    data_gaps: list[str] = []
    manual_review: list[str] = []
    suggestions: list[str] = []

    plan_schema_errors = validate_schema(plan, "volunteer_plan")
    if plan_schema_errors:
        blocking.append("volunteer_plan schema 校验失败。")
        suggestions.extend(plan_schema_errors)

    if candidate_validation and not candidate_validation.get("valid", False):
        blocking.append("candidate_profile 校验未通过。")
        suggestions.extend(candidate_validation.get("errors") or [])
    if source_validation and not source_validation.get("valid", False):
        blocking.append("SourceDocument 校验未通过。")
        for item in source_validation.get("results") or []:
            suggestions.extend(item.get("errors") or [])

    for option in plan.get("plans") or []:
        option_name = option.get("plan_name", "未命名方案")
        volunteers = option.get("volunteers") or []
        categories = {item.get("category") for item in volunteers}
        all_pending = bool(categories) and categories.issubset({"待复核", "备选"})
        pending_count = sum(1 for v in volunteers if v.get("category") in ("待复核", "备选"))
        for required in ["冲", "稳", "保"]:
            if required not in categories:
                if all_pending and pending_count > 0:
                    high_risk.append(
                        f"{option_name} 缺少{required}层志愿"
                        f"（{pending_count}个单元均处于「待复核」/「备选」状态，"
                        "通常因缺少招生章程或历史位次数据所致，补充数据后需重新评估分层）。"
                    )
                else:
                    high_risk.append(f"{option_name} 缺少{required}层志愿。")
        safety_units = [item for item in option.get("volunteers") or [] if item.get("category") == "保"]
        if not safety_units:
            blocking.append(f"{option_name} 缺少真实保底。")
        for item in safety_units:
            risk = risk_map.get(item.get("unit_id"), {})
            if risk_results and not risk.get("can_be_safety"):
                blocking.append(f"{option_name} 中 {item.get('unit_id')} 被标为保，但 risk_result 不允许作为保底。")
            if item.get("adjustment_risk") not in {"T0", "T1"}:
                msg = f"{option_name} 中 {item.get('unit_id')} 调剂风险({item.get('adjustment_risk')})不满足常规保底要求。"
                if "charter_missing" in (risk.get("risk_tags") or []):
                    high_risk.append(msg + " 因缺少招生章程，调剂风险为保守默认值，允许在低置信度下作为保底候选。")
                else:
                    blocking.append(msg)

    for item in volunteers:
        unit_id = item.get("unit_id")
        if item.get("admission_risk") == "S0":
            blocking.append(f"{unit_id} 为 S0，不能进入最终志愿方案。")
        if not item.get("source_ids"):
            data_gaps.append(f"{unit_id} 缺少 source_ids。")
        for review_item in item.get("manual_review_items") or []:
            manual_review.append(f"{unit_id}: {review_item}")

    blocked_hard = _hard_results_by_status(hard_results, {"exclude", "not_final_plan"})
    for item in blocked_hard:
        unit_id = item.get("unit_id")
        if unit_id in volunteer_ids:
            blocking.append(f"{unit_id} 的 hard filter 状态为 {item.get('status')}，但仍进入志愿顺序。")
        if unit_id not in excluded_ids:
            blocking.append(f"{unit_id} 的 hard filter 状态为 {item.get('status')}，但未进入 excluded_units。")

    not_as_safety = _hard_results_by_status(hard_results, {"not_as_safety"})
    for item in not_as_safety:
        unit_id = item.get("unit_id")
        matching = [volunteer for volunteer in volunteers if volunteer.get("unit_id") == unit_id]
        # not_as_safety units are intentionally kept in plans (as 冲/稳) — no excluded_ids check.
        for volunteer in matching:
            if volunteer.get("category") == "保":
                blocking.append(f"{unit_id} 不可作为保底，但被放入保层。")

    _fully_excluded_statuses = {"exclude", "not_final_plan"}
    for item in hard_results:
        if item.get("status") in _fully_excluded_statuses:
            continue  # Already excluded from plan; manual review not actionable here.
        if item.get("review_required"):
            manual_review.extend(f"{item.get('unit_id')}: {text}" for text in item.get("review_required") or [])

    for item in risk_results:
        if item.get("unit_id") in excluded_ids:
            continue  # Excluded unit; risk manual_review not actionable in final plan context.
        if item.get("manual_review_items"):
            manual_review.extend(f"{item.get('unit_id')}: {text}" for text in item.get("manual_review_items") or [])
        if item.get("can_be_safety") and item.get("adjustment_risk") not in {"T0", "T1"}:
            msg = f"{item.get('unit_id')} can_be_safety=true 但调剂风险为 {item.get('adjustment_risk')}。"
            if "charter_missing" in (item.get("risk_tags") or []):
                high_risk.append(msg + " 缺少招生章程，调剂风险为保守默认值（低置信度）。")
            else:
                blocking.append(msg)

    if not plan.get("source_ids"):
        data_gaps.append("volunteer_plan 缺少顶层 source_ids。")

    # Incorporate package cross-validation results when provided.
    if package_link_result:
        link = package_link_result.get("link_result") or package_link_result
        for sid in link.get("unresolved_ids") or []:
            data_gaps.append(f"source_id '{sid}' 在内嵌记录和数据包中均未找到。")
        for conflict in link.get("authority_conflicts") or []:
            manual_review.append(
                f"source '{conflict['source_id']}' {conflict['field']}: "
                f"内嵌={conflict['inline_value']} / 数据包={conflict['package_value']}"
            )
        xref_blocking = package_link_result.get("blocking_issues") or []
        blocking.extend(xref_blocking)
        for pkg_warning in package_link_result.get("warnings") or []:
            high_risk.append(pkg_warning)

    report_text = report_text or ""
    for phrase in FORBIDDEN_PROMISES:
        if phrase in report_text:
            blocking.append(f"报告文本包含禁止承诺语：{phrase}")
    if report_text and "不构成录取承诺" not in report_text:
        high_risk.append("报告文本缺少“不构成录取承诺”提示。")

    result = {
        "passed": not blocking,  # manual_review items are surfaced but do not block approval
        "blocking_issues": list(dict.fromkeys(blocking)),
        "high_risk_issues": list(dict.fromkeys(high_risk)),
        "data_gaps": list(dict.fromkeys(data_gaps)),
        "manual_review_items": list(dict.fromkeys(manual_review)),
        "revision_suggestions": list(dict.fromkeys(suggestions)),
    }
    schema_errors = validate_schema(result, "final_review_result")
    if schema_errors:
        result["passed"] = False
        result["blocking_issues"].append("final_review_result schema 校验失败。")
        result["revision_suggestions"].extend(schema_errors)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run final review for a volunteer plan and optional report.")
    parser.add_argument("--plan", required=True, help="Volunteer plan JSON path.")
    parser.add_argument("--hard-filter-results", help="Optional hard filter results JSON path.")
    parser.add_argument("--risk-results", help="Optional risk results JSON path.")
    parser.add_argument("--candidate-validation", help="Optional candidate validation JSON path.")
    parser.add_argument("--source-validation", help="Optional source validation JSON path.")
    parser.add_argument("--report", help="Optional Markdown report path.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()

    report_text = Path(args.report).read_text(encoding="utf-8") if args.report else None
    result = review_plan(
        load_data(args.plan),
        list_from_payload(load_data(args.hard_filter_results), "results") if args.hard_filter_results else None,
        list_from_payload(load_data(args.risk_results), "results") if args.risk_results else None,
        load_data(args.candidate_validation) if args.candidate_validation else None,
        load_data(args.source_validation) if args.source_validation else None,
        report_text,
    )
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
