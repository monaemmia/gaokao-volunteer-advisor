"""Minimal risk-ranking engine for admission units."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import (
    all_overlap,
    has_overlap,
    historical_ranks,
    list_from_payload,
    load_data,
    median_int,
    plan_change_rate,
    text_values,
    validate_schema,
    write_json,
)
from .hard_filter import evaluate_units


ADMISSION_LABELS = {
    "S0": "禁止填报",
    "S1": "极高风险",
    "S2": "冲刺",
    "S3": "偏冲",
    "S4": "稳妥",
    "S5": "保底",
    "S6": "过度保守",
}

ADJUSTMENT_LABELS = {
    "T0": "无调剂风险",
    "T1": "低调剂风险",
    "T2": "中调剂风险",
    "T3": "高调剂风险",
    "T4": "不可接受",
}

RISK_ORDER = ["S0", "S1", "S2", "S3", "S4", "S5", "S6"]


def _shift(level: str, delta: int) -> str:
    index = RISK_ORDER.index(level)
    next_index = max(0, min(len(RISK_ORDER) - 1, index + delta))
    return RISK_ORDER[next_index]


def _base_admission_risk(candidate_rank: int | None, ranks: list[int]) -> tuple[str, dict[str, Any], list[str]]:
    if not candidate_rank or not ranks:
        return (
            "S2",
            {
                "candidate_rank": candidate_rank,
                "strictest_min_rank": None,
                "median_min_rank": None,
                "loosest_min_rank": None,
                "rank_gap_to_median": None,
                "historical_records_count": len(ranks),
                "data_level": "none",
            },
            ["缺少有效历史位次数据，不能低风险处理。"],
        )

    strictest = min(ranks)
    loosest = max(ranks)
    median_rank = median_int(ranks)
    reasons: list[str] = []

    if candidate_rank <= strictest * 0.85:
        level = "S5"
        reasons.append("考生位次明显优于近年最严录取位次，具备保底候选基础。")
    elif candidate_rank <= strictest:
        level = "S4"
        reasons.append("考生位次优于近年最严录取位次，基础录取风险较低。")
    elif median_rank is not None and candidate_rank <= median_rank:
        level = "S3"
        reasons.append("考生位次优于近年中位录取位次，但未优于最严年份。")
    elif candidate_rank <= loosest:
        level = "S2"
        reasons.append("考生位次弱于近年中位录取位次，但仍在宽松年份范围内。")
    else:
        level = "S1"
        reasons.append("考生位次弱于近年最宽松录取位次，录取风险较高。")

    return (
        level,
        {
            "candidate_rank": candidate_rank,
            "strictest_min_rank": strictest,
            "median_min_rank": median_rank,
            "loosest_min_rank": loosest,
            "rank_gap_to_median": None if median_rank is None else candidate_rank - median_rank,
            "historical_records_count": len(ranks),
            "data_level": "rank",
        },
        reasons,
    )


def _adjustment_risk(candidate: dict[str, Any], unit: dict[str, Any]) -> tuple[str, list[str], list[str]]:
    tags: list[str] = []
    reasons: list[str] = []
    majors = text_values(unit.get("majors") or ([unit.get("major_name")] if unit.get("major_name") else []))
    rejected = candidate.get("rejected_majors") or []
    absolutely_rejected = candidate.get("absolutely_rejected_majors") or []
    preferred = candidate.get("preferred_majors") or []
    acceptable = set(preferred + (candidate.get("acceptable_majors") or []))

    if unit.get("has_adjustment") is False:
        return "T0", ["no_adjustment"], ["该招生单元无专业调剂或专业确定性较高。"]
    if majors and has_overlap(majors, absolutely_rejected):
        return "T4", ["group_contains_absolutely_rejected_major"], ["招生单元包含考生绝对排斥专业。"]
    if majors and has_overlap(majors, rejected):
        return "T3", ["group_contains_rejected_major"], ["招生单元包含考生明确不愿意读的专业。"]
    if unit.get("adjustment_scope") in {None, "", "unknown", "待核对"} and unit.get("has_adjustment") is not False:
        return "T3", ["adjustment_scope_unknown"], ["调剂范围不明确，需人工核对。"]
    if majors and acceptable and all_overlap(majors, acceptable):
        return "T1", ["all_majors_acceptable"], ["招生单元内专业整体可接受。"]
    if unit.get("has_adjustment"):
        tags.append("has_adjustment")
        reasons.append("存在专业调剂，需结合组内专业接受度判断。")
        return "T2", tags, reasons
    return "T2", ["adjustment_unknown"], ["调剂信息不足，按中等调剂风险处理。"]


def rank_unit(candidate: dict[str, Any], unit: dict[str, Any], hard_result: dict[str, Any]) -> dict[str, Any]:
    ranks = historical_ranks(unit)
    level, rank_analysis, reasons = _base_admission_risk(candidate.get("rank"), ranks)
    base_level = level
    tags: list[str] = []
    manual_review = list(hard_result.get("review_required") or [])
    not_as_safety_reasons: list[str] = []
    confidence = "medium"

    if hard_result["status"] in {"exclude", "not_final_plan"}:
        level = "S0"
        confidence = "low"
        tags.append(f"hard_filter_{hard_result['status']}")
        reasons.extend(hard_result.get("failed_reasons") or [])
    elif hard_result["status"] == "manual_review_required":
        confidence = "low"
        tags.append("manual_review_required")
    elif hard_result["status"] == "not_as_safety":
        not_as_safety_reasons.extend(hard_result.get("failed_reasons") or [])

    change_rate = plan_change_rate(unit)
    if change_rate is not None:
        if change_rate <= -0.2:
            level = _shift(level, -1) if level != "S1" else "S1"
            tags.append("plan_decreased")
            reasons.append("招生计划明显减少，录取风险上调。")
        elif change_rate >= 0.3 and level != "S0":
            level = _shift(level, 1)
            tags.append("plan_increased")
            reasons.append("招生计划明显增加，录取风险可适度下调。")

    if unit.get("charter_source") is None:
        confidence = "low"
        tags.append("charter_missing")
    if not ranks:
        confidence = "low"
        tags.append("no_historical_data")
    if unit.get("is_new_major"):
        level = _shift(level, -1)
        confidence = "low"
        tags.append("new_major_no_history")
        reasons.append("新专业或历史数据不足，不能按低风险处理。")

    adjustment_level, adjustment_tags, adjustment_reasons = _adjustment_risk(candidate, unit)
    tags.extend(adjustment_tags)
    reasons.extend(adjustment_reasons)
    if adjustment_level in {"T3", "T4"}:
        not_as_safety_reasons.extend(adjustment_reasons)

    can_be_rush = level in {"S2", "S3"} and hard_result["status"] not in {"exclude", "not_final_plan"}
    can_be_stable = level in {"S3", "S4"} and hard_result["status"] not in {"exclude", "not_final_plan"}
    can_be_safety = (
        level in {"S4", "S5"}
        and adjustment_level in {"T0", "T1"}
        and hard_result["status"] == "pass"
        and bool(unit.get("official_plan_source"))
        and bool(unit.get("charter_source"))
    )

    if not can_be_safety and level in {"S4", "S5"}:
        if not unit.get("charter_source"):
            not_as_safety_reasons.append("缺少招生章程来源。")
        if adjustment_level not in {"T0", "T1"}:
            not_as_safety_reasons.append("调剂风险不满足保底要求。")
        if hard_result["status"] != "pass":
            not_as_safety_reasons.append("硬过滤结果不允许作为保底。")

    result = {
        "unit_id": unit.get("unit_id"),
        "admission_risk": level,
        "admission_risk_label": ADMISSION_LABELS[level],
        "adjustment_risk": adjustment_level,
        "adjustment_risk_label": ADJUSTMENT_LABELS[adjustment_level],
        "confidence": confidence,
        "base_level": base_level,
        "risk_tags": sorted(set(tags)),
        "risk_reasons": list(dict.fromkeys(reasons)),
        "rank_analysis": rank_analysis,
        "change_analysis": {
            "plan_change_rate": change_rate,
            "group_structure_changed": unit.get("group_structure_changed"),
            "subject_requirement_changed": unit.get("subject_requirement_changed"),
            "campus_changed": unit.get("campus_changed"),
        },
        "can_be_rush": can_be_rush,
        "can_be_stable": can_be_stable,
        "can_be_safety": can_be_safety,
        "not_as_safety_reasons": list(dict.fromkeys(not_as_safety_reasons)),
        "manual_review_items": list(dict.fromkeys(manual_review)),
        "source_ids": unit.get("source_ids") or [],
    }
    schema_errors = validate_schema(result, "risk_assessment")
    if schema_errors:
        result["schema_errors"] = schema_errors
    return result


def rank_units(
    candidate: dict[str, Any],
    units: list[dict[str, Any]],
    hard_results: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    hard_results = hard_results or evaluate_units(candidate, units)
    hard_by_id = {item["unit_id"]: item for item in hard_results}
    return [rank_unit(candidate, unit, hard_by_id[unit["unit_id"]]) for unit in units]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run minimal admission risk ranking.")
    parser.add_argument("--input", required=True, help="Case JSON with candidate_profile and admission_units.")
    parser.add_argument("--hard-filter-results", help="Optional JSON from decision_engine.hard_filter.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()

    payload = load_data(args.input)
    hard_results = None
    if args.hard_filter_results:
        hard_payload = load_data(args.hard_filter_results)
        hard_results = list_from_payload(hard_payload, "results")
    result = {
        "results": rank_units(payload["candidate_profile"], list_from_payload(payload, "admission_units"), hard_results)
    }
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
