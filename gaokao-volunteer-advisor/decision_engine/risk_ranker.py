"""Minimal risk-ranking engine for admission units."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import (
    ADJUSTMENT_LABELS,
    ADMISSION_LABELS,
    RISK_ORDER,
    VOLATILITY_THRESHOLD,
    all_overlap,
    has_overlap,
    historical_ranks,
    list_from_payload,
    load_data,
    median_int,
    plan_change_rate,
    rank_volatility,
    text_values,
    validate_schema,
    write_json,
)
from .hard_filter import evaluate_units


def _shift(level: str, delta: int) -> str:
    try:
        index = RISK_ORDER.index(level)
    except ValueError:
        return level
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
                "rank_variance_pct": None,
                "rank_range": None,
                "is_volatile": None,
                "volatile_warning": None,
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

    # 大小年波动检测 — 区分"单调趋势"与"随机波动"
    # 单调趋势（逐年稳定收紧或稳定放宽）不属于大小年，不触发降级。
    is_monotonic_trend = len(ranks) >= 2 and (
        all(ranks[i] <= ranks[i + 1] for i in range(len(ranks) - 1))
        or all(ranks[i] >= ranks[i + 1] for i in range(len(ranks) - 1))
    )
    vol_pct = rank_volatility(ranks)
    rank_range = loosest - strictest
    is_volatile = not is_monotonic_trend and (
        (vol_pct is not None and vol_pct > VOLATILITY_THRESHOLD)
        or (strictest > 0 and rank_range > strictest * 0.20)
    )
    volatile_warning: str | None = None
    if is_volatile:
        vol_pct_str = f"{vol_pct:.2f}" if vol_pct is not None else "N/A"
        volatile_warning = (
            f"历史录取位次波动较大（波动系数{vol_pct_str}，"
            f"最宽松与最严差值{rank_range}），存在大小年风险，当年预测参考价值有限。"
        )
        reasons.append(volatile_warning)
        if level not in ("S0", "S1"):
            level = _shift(level, -1)
    elif is_monotonic_trend and strictest > 0 and rank_range > strictest * 0.20:
        # 单调趋势但幅度较大，提示趋势方向供参考
        direction = "逐年放宽" if ranks[-1] > ranks[0] else "逐年收紧"
        trend_note = (
            f"历史录取位次呈{direction}趋势（差值{rank_range}），"
            f"建议参考趋势而非历史均值预测录取风险。"
        )
        reasons.append(trend_note)

    return (
        level,
        {
            "candidate_rank": candidate_rank,
            "strictest_min_rank": strictest,
            "median_min_rank": median_rank,
            "loosest_min_rank": loosest,
            "rank_gap_to_median": None if median_rank is None else candidate_rank - median_rank,
            "historical_records_count": len(ranks),
            "rank_variance_pct": round(vol_pct, 3) if vol_pct is not None else None,
            "rank_range": rank_range,
            "is_volatile": is_volatile,
            "volatile_warning": volatile_warning,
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
        if not unit.get("charter_source"):
            # Charter not found → scope truly unknown; conservative default T2 (not T3).
            # T3 would block can_be_safety even when allowed_adjustment includes T2 for missing charters.
            return "T2", ["charter_missing_scope_unknown"], [
                "章程未找到，调剂范围未知；按保守默认中等调剂风险(T2)处理，获得章程后需重新评估。"
            ]
        return "T3", ["adjustment_scope_unknown"], ["章程已找到但调剂范围仍不明确，需人工核对。"]
    if majors and acceptable and all_overlap(majors, acceptable):
        return "T1", ["all_majors_acceptable"], ["招生单元内专业整体可接受。"]
    if unit.get("has_adjustment"):
        tags.append("has_adjustment")
        reasons.append("存在专业调剂，需结合组内专业接受度判断。")
        return "T2", tags, reasons
    return "T2", ["adjustment_unknown"], ["调剂信息不足，按中等调剂风险处理。"]


def rank_unit(candidate: dict[str, Any], unit: dict[str, Any], hard_result: dict[str, Any]) -> dict[str, Any]:
    ranks = historical_ranks(unit)
    # Use effective_rank (post-bonus) when available; fall back to raw rank
    candidate_rank_val = candidate.get("effective_rank") or candidate.get("rank")
    level, rank_analysis, reasons = _base_admission_risk(candidate_rank_val, ranks)
    base_level = level
    tags: list[str] = []
    manual_review = list(hard_result.get("review_required") or [])
    not_as_safety_reasons: list[str] = []

    # Confidence starts from historical rank data availability (years of data)
    _n_years = len(ranks)
    if _n_years >= 3:
        confidence = "high"
    elif _n_years == 2:
        confidence = "medium"
    elif _n_years == 1:
        confidence = "low"
    else:
        confidence = "none"
        tags.append("no_historical_data")

    if hard_result["status"] in {"exclude", "not_final_plan"}:
        level = "S0"
        if confidence not in {"none", "low"}:
            confidence = "low"
        tags.append(f"hard_filter_{hard_result['status']}")
        reasons.extend(hard_result.get("failed_reasons") or [])
    elif hard_result["status"] == "manual_review_required":
        if confidence not in {"none", "low"}:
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
        # Charter missing → reduce confidence one tier, but "none" is reserved for zero rank data.
        # Floor is "low": high→medium, medium→low, low→low, none→none (already can't go lower).
        _reducible = ["low", "medium", "high"]
        if confidence in _reducible:
            _idx = _reducible.index(confidence)
            confidence = _reducible[max(0, _idx - 1)]
        tags.append("charter_missing")
    # "no_historical_data" tag already added above when _n_years == 0
    if unit.get("is_new_major"):
        level = _shift(level, -1)
        confidence = "low"
        tags.append("new_major_no_history")
        reasons.append("新专业或历史数据不足，不能按低风险处理。")

    # 省外小名额提醒
    school_prov = (unit.get("school_province") or "").strip()
    candidate_prov = (candidate.get("province") or "").strip()
    out_of_province_warning = False
    out_of_province_notes: str | None = None
    if school_prov and candidate_prov and school_prov != candidate_prov:
        plan_cnt = unit.get("plan_count") or 0
        if plan_cnt > 0 and plan_cnt <= 5:
            out_of_province_warning = True
            out_of_province_notes = (
                f"省外院校（{school_prov}）在本省招生名额极少（{plan_cnt}人），"
                "年际波动风险更高，需参考3年以上历史位次，谨慎冲刺。"
            )
            tags.append("out_of_province_small_quota")
            reasons.append(out_of_province_notes)
            if level not in ("S0", "S1"):
                level = _shift(level, -1)
        else:
            tags.append("out_of_province")
            if plan_cnt > 0:
                out_of_province_notes = f"省外院校（{school_prov}），在本省计划招生{plan_cnt}人。"

    adjustment_level, adjustment_tags, adjustment_reasons = _adjustment_risk(candidate, unit)

    # 大类招生（is_large_category=True）且章程缺失时调剂范围通常限于大类内部，
    # 保守默认 T3（adjustment_scope_unknown）可放宽至 T2。
    # 但若 T3 来自"大类内包含考生排斥专业"（group_contains_rejected_major），不可放宽，
    # 因为大类分流时考生仍可能被分入排斥专业。
    if unit.get("is_large_category") and not unit.get("charter_source") and adjustment_level == "T3":
        if "group_contains_rejected_major" not in adjustment_tags:
            adjustment_level = "T2"
            adjustment_tags = [t for t in adjustment_tags if t != "adjustment_scope_unknown"]
            adjustment_tags.append("large_category_t_relaxed")
            adjustment_reasons = [
                "大类招生单元章程缺失，调剂范围通常限于本大类内部，"
                "调剂风险已从 T3 放宽至 T2（保守估计），建议补充章程后重新确认。"
            ]

    tags.extend(adjustment_tags)
    reasons.extend(adjustment_reasons)
    if adjustment_level in {"T3", "T4"}:
        not_as_safety_reasons.extend(adjustment_reasons)

    can_be_rush = level in {"S2", "S3"} and hard_result["status"] not in {"exclude", "not_final_plan"}
    can_be_stable = level in {"S3", "S4"} and hard_result["status"] not in {"exclude", "not_final_plan"}

    # When charter is missing, adjustment risk is a conservative default (T2/T3).
    # Allow T2 for can_be_safety but mark confidence=low.
    allowed_adjustment = {"T0", "T1"} if unit.get("charter_source") else {"T0", "T1", "T2"}
    can_be_safety = (
        level in {"S4", "S5"}
        and adjustment_level in allowed_adjustment
        and hard_result["status"] in {"pass", "manual_review_required"}
        and bool(unit.get("official_plan_source"))
    )

    # charter missing: don't block can_be_safety but mark confidence=low and warn
    if can_be_safety and not unit.get("charter_source"):
        confidence = "low"
        tags.append("charter_missing_safety")
        not_as_safety_reasons.append(
            "缺少招生章程来源，保底判断基于有限数据（低置信度），获得章程后需复核调剂范围与体检限制。"
        )

    if not can_be_safety and level in {"S4", "S5"}:
        if not unit.get("charter_source"):
            not_as_safety_reasons.append("缺少招生章程来源。")
        if adjustment_level not in {"T0", "T1"}:
            if not unit.get("charter_source") and adjustment_level == "T2":
                not_as_safety_reasons.append(
                    "调剂风险因缺少招生章程而按中等风险(T2)处理，"
                    "保底判断置信度低，获得章程后需重新评估。"
                )
            else:
                not_as_safety_reasons.append("调剂风险不满足保底要求。")
        if hard_result["status"] not in {"pass", "manual_review_required"}:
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
        "out_of_province_warning": out_of_province_warning,
        "out_of_province_notes": out_of_province_notes,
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
