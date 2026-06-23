"""Minimal volunteer-plan generator."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import ROOT, list_from_payload, load_data, text_values, validate_schema, write_json
from .hard_filter import evaluate_units
from .risk_ranker import rank_units
from .stakeholder_conflict import build_stakeholder_alignment

_FORMAT_KEY_MAP: dict[str, str] = {
    "专业+院校": "major_school_slot",
    "院校+专业组": "school_group_slot",
    "院校志愿": "school_slot",
}


CATEGORY_ORDER = {"保": 0, "稳": 1, "冲": 2, "备选": 3, "待复核": 4}
RISK_ORDER = {"S6": 0, "S5": 1, "S4": 2, "S3": 3, "S2": 4, "S1": 5, "S0": 6}


def _major_or_group(unit: dict[str, Any]) -> str:
    if unit.get("group_name"):
        return str(unit["group_name"])
    if unit.get("major_name"):
        return str(unit["major_name"])
    majors = text_values(unit.get("majors"))
    return "、".join(majors[:4]) if majors else "未列明专业"


def _category(risk: dict[str, Any], hard: dict[str, Any]) -> str:
    # can_be_safety / can_be_stable / can_be_rush take precedence over manual_review_required.
    # manual_review_required that is also can_be_safety → "保" (with warning in risk_warning).
    if risk.get("can_be_safety"):
        return "保"
    if risk.get("can_be_stable"):
        return "稳"
    if risk.get("can_be_rush"):
        return "冲"
    if hard["status"] == "manual_review_required":
        return "待复核"
    return "备选"


def _reason(unit: dict[str, Any], risk: dict[str, Any], hard: dict[str, Any], strategy: str, fit_score: dict[str, Any] | None = None) -> str:
    reason_parts = []
    # Strategy-specific reasoning from fit dimension_notes
    if fit_score:
        notes = fit_score.get("dimension_notes") or {}
        pos = fit_score.get("positive_factors") or []
        if pos:
            reason_parts.append("优势：" + "；".join(pos[:2]))
    if strategy == "employment_first":
        tags = unit.get("tags") or []
        if "employment_friendly" in tags or "state_grid_related" in tags:
            reason_parts.append("与就业优先、电网或国企路径相关。")
        elif fit_score:
            major_exit_note = (fit_score.get("dimension_notes") or {}).get("major_exit_fit", "")
            if "符合" in major_exit_note:
                reason_parts.append(major_exit_note)
    if risk.get("risk_reasons"):
        reason_parts.append(risk["risk_reasons"][0])
    if hard.get("matched_rules"):
        reason_parts.append("硬过滤命中：" + "、".join(hard["matched_rules"]))
    return "".join(reason_parts) or "基于当前结构化风险结果进入候选方案。"


def _warning(risk: dict[str, Any], hard: dict[str, Any]) -> str:
    warnings = []
    if risk.get("not_as_safety_reasons"):
        warnings.append("不可作为保底：" + "；".join(risk["not_as_safety_reasons"]))
    if risk.get("manual_review_items"):
        warnings.append("需复核：" + "；".join(risk["manual_review_items"]))
    if hard.get("review_required"):
        warnings.append("硬过滤复核：" + "；".join(hard["review_required"]))
    return " ".join(warnings)


def _volunteer(
    order: int,
    strategy: str,
    unit: dict[str, Any],
    risk: dict[str, Any],
    hard: dict[str, Any],
    fit_score: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "order": order,
        "unit_id": unit["unit_id"],
        "university_name": unit.get("university_name", ""),
        "admission_unit": unit.get("group_name") or unit.get("major_name") or unit.get("unit_type", ""),
        "city": unit.get("city", ""),
        "major_or_group": _major_or_group(unit),
        "category": _category(risk, hard),
        "admission_risk": risk["admission_risk"],
        "adjustment_risk": risk["adjustment_risk"],
        "recommendation_reason": _reason(unit, risk, hard, strategy, fit_score),
        "risk_warning": _warning(risk, hard),
        "manual_review_items": risk.get("manual_review_items") or hard.get("review_required") or [],
        "source_ids": risk.get("source_ids") or unit.get("source_ids") or [],
    }


def _sort_units(
    strategy: str,
    rows: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]],
    fit_scores_by_id: dict[str, dict[str, Any]] | None = None,
) -> list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]:
    def key(row: tuple[dict[str, Any], dict[str, Any], dict[str, Any]]) -> tuple[Any, ...]:
        unit, risk, hard = row
        unit_id = unit.get("unit_id", "")
        category = _category(risk, hard)
        cat_order = CATEGORY_ORDER.get(category, 9)
        risk_order = RISK_ORDER.get(risk["admission_risk"], 9)

        # Strategy-specific fit score bonus (higher is better → negate for ascending sort)
        fit_bonus = 0.0
        if fit_scores_by_id:
            fit = fit_scores_by_id.get(unit_id, {})
            per_strat = fit.get("per_strategy_scores") or {}
            fit_bonus = -per_strat.get(strategy, 5.0)  # negate: higher fit → earlier in sort

        # Employment bonus from tags (fallback when no fit scores)
        employment_bonus = 0
        if strategy == "employment_first":
            tags = set(unit.get("tags") or [])
            employment_bonus = -1 if tags.intersection({"employment_friendly", "state_grid_related"}) else 0

        if strategy == "school_platform":
            return (fit_bonus, risk_order, cat_order, unit.get("university_name", ""))
        if fit_scores_by_id:
            return (fit_bonus, cat_order, risk_order, unit.get("university_name", ""))
        return (employment_bonus, cat_order, risk_order, unit.get("university_name", ""))

    return sorted(rows, key=key)


def _plan(
    name: str,
    strategy: str,
    description: str,
    rows: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]],
    suitable_for: list[str],
    fit_scores_by_id: dict[str, dict[str, Any]] | None = None,
    slot_caps: dict[str, int] | None = None,
) -> dict[str, Any]:
    sorted_rows = _sort_units(strategy, rows, fit_scores_by_id)
    if slot_caps:
        capped: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = []
        counts: dict[str, int] = {"冲": 0, "稳": 0, "保": 0, "待复核": 0, "备选": 0}
        for unit, risk, hard in sorted_rows:
            cat = _category(risk, hard)
            max_for_cat = slot_caps.get(cat, 999)
            if counts[cat] < max_for_cat:
                capped.append((unit, risk, hard))
                counts[cat] += 1
        sorted_rows = capped
    volunteers = [_volunteer(index, strategy, unit, risk, hard, (fit_scores_by_id or {}).get(unit.get("unit_id", ""))) for index, (unit, risk, hard) in enumerate(sorted_rows, start=1)]
    categories = {item["category"] for item in volunteers}
    warnings = []
    for required in ["冲", "稳", "保"]:
        if required not in categories:
            warnings.append(f"当前候选池缺少{required}层志愿，需要补充招生单元或人工复核。")
    if not any(item["category"] == "保" and item["adjustment_risk"] in {"T0", "T1"} for item in volunteers):
        warnings.append("当前方案缺少调剂风险可接受的真实保底。")
    return {
        "plan_name": name,
        "strategy_type": strategy,
        "strategy_description": description,
        "volunteers": volunteers,
        "overall_warning": warnings,
        "suitable_for": suitable_for,
        "not_suitable_for": ["需要保证录取或规避所有不确定性的家庭"],
    }


def _build_fallback_guidance(
    candidate: dict[str, Any],
    usable_rows: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]],
) -> dict[str, Any]:
    batch = candidate.get("target_batch") or "本科批"
    rush_count = sum(1 for _, risk, _ in usable_rows if risk.get("can_be_rush") and not risk.get("can_be_stable"))
    safety_count = sum(1 for _, risk, _ in usable_rows if risk.get("can_be_safety"))
    volatile_count = sum(
        1 for _, risk, _ in usable_rows
        if (risk.get("rank_analysis") or {}).get("is_volatile")
    )
    has_safety = safety_count > 0
    return {
        "current_batch": batch,
        "mechanism": (
            "平行志愿投档规则下，每批次只有一次投档机会。"
            "若被退档（未达专业录取线且不服从调剂），"
            "可参加本批次征集志愿，或进入下一批次录取（如有）。"
        ),
        "at_risk_volunteer_count": rush_count,
        "has_real_safety": has_safety,
        "volatile_unit_count": volatile_count,
        "summary": (
            f"当前方案有{rush_count}个纯冲刺志愿，{'已配置' if has_safety else '缺少'}真实保底。"
            + (f" {volatile_count}个招生单元历史位次波动较大（大小年风险）。" if volatile_count > 0 else "")
            + ("" if has_safety else " 请补充保底志愿后再提交。")
        ),
        "supplementary_checklist": [
            f"查阅本省{batch}征集志愿的公告时间和渠道（省教育考试院官网/官方小程序）。",
            "征集志愿院校多为同批次计划未完成的学校，可选空间有限，应提前收集备选名单。",
            "不服从调剂被退档后，不得再次投档本批次的同一院校（非征集场次）。",
            "若本批次全部落空，确认是否还有下一批次可报，并提前准备下一批次院校候选清单。",
        ],
    }


def _compute_slot_caps(candidate: dict[str, Any]) -> dict[str, int] | None:
    """Compute per-category slot caps based on volunteer format and ratio multipliers.
    Returns None if province/format info is unavailable (no capping)."""
    province = candidate.get("province", "")
    batch = candidate.get("target_batch") or "本科批"

    province_config = load_data(ROOT / "shared" / "config" / "province_exam_model.yaml")
    prov = province_config.get("provinces", {}).get(province)
    if not prov:
        return None

    # Determine volunteer_format and max_volunteers from province exam model
    vc = prov.get("vocational_batch") or {}
    if "专科" in batch or "高职" in batch:
        volunteer_format = vc.get("volunteer_format")
        max_volunteers = vc.get("max_volunteers")
    else:
        volunteer_format = prov.get("volunteer_entry")
        max_volunteers = vc.get("max_volunteers")  # fallback: use vocational max if available

    if not volunteer_format or not max_volunteers:
        return None

    # Load plan_generation_rules for ratios and format_scale
    rules = load_data(ROOT / "shared" / "config" / "plan_generation_rules.yaml")
    ratios = rules.get("ratios", {}).get("balanced", {})
    format_scale = rules.get("ratios", {}).get("volunteer_format_scale", {})

    scale_cfg = format_scale.get(_FORMAT_KEY_MAP.get(volunteer_format, ""), {})

    # Determine which scale entry to use
    mults: dict[str, float] = {}
    if max_volunteers >= 60:
        mults = scale_cfg.get("max_volunteers_ge_60", scale_cfg.get("default", {}))
    else:
        mults = scale_cfg.get("max_volunteers_lt_60", scale_cfg.get("default", {}))

    if not mults:
        return None

    rush_cap = max(1, round(max_volunteers * ratios.get("rush", 0.2) * mults.get("rush_mult", 1)))
    stable_cap = max(1, round(max_volunteers * ratios.get("stable", 0.5) * mults.get("stable_mult", 1)))
    safety_cap = max(1, round(max_volunteers * ratios.get("safety", 0.3) * mults.get("safety_mult", 1)))

    return {"冲": rush_cap, "稳": stable_cap, "保": safety_cap}


def generate_plan(
    candidate: dict[str, Any],
    admission_units: list[dict[str, Any]],
    hard_results: list[dict[str, Any]] | None = None,
    risk_results: list[dict[str, Any]] | None = None,
    fit_results: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    hard_results = hard_results or evaluate_units(candidate, admission_units)
    risk_results = risk_results or rank_units(candidate, admission_units, hard_results)
    units_by_id = {unit["unit_id"]: unit for unit in admission_units}
    hard_by_id = {item["unit_id"]: item for item in hard_results}
    risk_by_id = {item["unit_id"]: item for item in risk_results}
    fit_scores_by_id: dict[str, dict[str, Any]] = {}
    if fit_results:
        fit_scores_by_id = {item["unit_id"]: item for item in fit_results}

    usable_rows = []
    excluded_units = []
    for unit_id, unit in units_by_id.items():
        hard = hard_by_id.get(unit_id)
        risk = risk_by_id.get(unit_id)
        if hard is None or risk is None:
            excluded_units.append(
                {
                    "unit_id": unit_id,
                    "university_name": unit.get("university_name", ""),
                    "major_or_group": _major_or_group(unit),
                    "action": "data_gap",
                    "reason": "缺少硬过滤或风险评估结果，无法纳入志愿方案。请确保该单元已通过前置步骤处理。",
                    "rule_id": "missing_hard_or_risk_result",
                    "manual_review_possible": True,
                }
            )
            continue
        if hard["status"] in {"exclude", "not_final_plan"}:
            excluded_units.append(
                {
                    "unit_id": unit_id,
                    "university_name": unit.get("university_name", ""),
                    "major_or_group": _major_or_group(unit),
                    "action": hard["status"],
                    "reason": "；".join(hard.get("failed_reasons") or hard.get("review_required") or []),
                    "rule_id": "、".join(hard.get("matched_rules") or []),
                    "manual_review_possible": hard["status"] != "exclude",
                }
            )
            continue
        # Data-gap: no historical rank data at all → cannot estimate risk → exclude from final plan
        if (risk.get("rank_analysis") or {}).get("data_level") == "none":
            excluded_units.append(
                {
                    "unit_id": unit_id,
                    "university_name": unit.get("university_name", ""),
                    "major_or_group": _major_or_group(unit),
                    "action": "data_gap",
                    "reason": "缺少历史录取位次数据，无法评估录取风险，不可纳入正式志愿方案。",
                    "rule_id": "no_historical_rank_data",
                    "manual_review_possible": True,
                }
            )
            continue
        # not_as_safety: unit is usable in plans (as 冲/稳) but NOT as 保底.
        # The constraint is communicated via risk_warning in each volunteer entry.
        # Do NOT add to excluded_units — the unit genuinely participates in plans.
        usable_rows.append((unit, risk, hard))

    slot_caps = _compute_slot_caps(candidate)

    plans = [
        _plan("保底优先方案", "safety_first", "优先确保存在真实保底，再配置稳妥和冲刺候选。", usable_rows, ["风险偏好保守或家庭容错低"], fit_scores_by_id, slot_caps=slot_caps),
        _plan("就业优先方案", "employment_first", "优先保留就业路径清晰、专业出口较明确的候选。", usable_rows, ["本科就业优先、重视国企或行业路径"], fit_scores_by_id, slot_caps=slot_caps),
        _plan("学校平台方案", "school_platform", "在风险可控基础上优先考虑学校平台和上探空间。", usable_rows, ["愿意接受适度风险以换取学校平台"], fit_scores_by_id, slot_caps=slot_caps),
        _plan("专业优先方案", "major_first", "专业匹配度优先，优选偏好专业内的院校，减少调剂暴露。", usable_rows, ["专业方向明确、不愿被调剂出目标专业"], fit_scores_by_id, slot_caps=slot_caps),
        _plan("城市优先方案", "city_first", "优先保证城市匹配，在目标城市内选择最优院校组合。", usable_rows, ["有明确城市偏好或家庭就近要求"], fit_scores_by_id, slot_caps=slot_caps),
        _plan("公职路径方案", "public_sector", "优先支持公务员/选调/教师/医疗公职路径的院校专业组合。", usable_rows, ["目标公务员、选调生、教师编制、医疗事业单位"], fit_scores_by_id, slot_caps=slot_caps),
        _plan("普通家庭综合方案", "ordinary_balanced", "兼顾就业出口、家庭可承受性与城市机会；适合无强烈偏好的普通家庭考生。", usable_rows, ["无强烈专业/城市/职业偏好、分数处于中低段的普通家庭考生"], fit_scores_by_id, slot_caps=slot_caps),
    ]

    upgrade_path_preview = None
    if candidate.get("upgrade_intent") == "junior_to_bachelor":
        upgrade_candidates = sorted(
            [u for u, _, _ in usable_rows if u.get("undergraduate_transfer_rate") is not None],
            key=lambda u: u.get("undergraduate_transfer_rate", 0),
            reverse=True,
        )
        if upgrade_candidates:
            best = upgrade_candidates[0]
            rate = best.get("undergraduate_transfer_rate", 0)
            upgrade_path_preview = {
                "stage": "vocational_selection",
                "target_bachelor_majors": best.get("transfer_to_bachelor_targets") or [],
                "estimated_transfer_rate": rate,
                "top_transfer_schools": [],
                "pathway_notes": (
                    f"建议优先选报升本率较高的专科单元（{best.get('university_name', '')}，"
                    f"升本率约{rate:.0%}），"
                    "专升本报名通常在大三下学期，需提前了解目标院校当年招生计划。"
                ),
            }

    # Stakeholder alignment: annotate each volunteer with consensus_status and
    # summarize family agreement/disagreement. Mutates `plans` in place; returns
    # None when no influencer data is present. Never alters risk or ordering.
    stakeholder_alignment = build_stakeholder_alignment(candidate, plans, units_by_id)

    source_ids = sorted({source_id for unit in admission_units for source_id in (unit.get("source_ids") or [])})
    result = {
        "candidate_summary": {
            "province": candidate.get("province"),
            "year": candidate.get("year"),
            "subject_category": candidate.get("subject_category"),
            "score": candidate.get("score"),
            "rank": candidate.get("rank"),
            "target_batch": candidate.get("target_batch"),
            "risk_preference": candidate.get("risk_preference"),
        },
        "rule_summary": {
            "generated_by": "decision_engine.plan_generator",
            "hard_filter_result_count": len(hard_results),
            "risk_result_count": len(risk_results),
        },
        "strategy_summary": {
            "preferred_majors": candidate.get("preferred_majors") or [],
            "career_goals": candidate.get("career_goals") or [],
            "budget_per_year": candidate.get("budget_per_year"),
        },
        "major_directions": [{"name": item} for item in candidate.get("preferred_majors") or []],
        "city_directions": [{"name": item} for item in candidate.get("preferred_cities") or []],
        "school_pool": [
            {
                "unit_id": unit["unit_id"],
                "university_name": unit.get("university_name", ""),
                "major_or_group": _major_or_group(unit),
            }
            for unit, _risk, _hard in usable_rows
        ],
        "excluded_units": excluded_units,
        "plans": plans,
        "key_risk_warnings": sorted(
            {
                warning
                for plan in plans
                for warning in plan.get("overall_warning", [])
            }
        ),
        "fallback_guidance": _build_fallback_guidance(candidate, usable_rows),
        "final_review_checklist": [
            "核对所有招生单元是否绑定当年官方招生计划。",
            "核对所有保底项是否同时满足录取风险和调剂风险要求。",
            "核对专业组内是否存在考生绝对排斥专业。",
            "核对服从调剂范围是否含绝对排斥专业，确认退档风险已向家庭说明。",
            "核对历史位次波动较大（大小年）的招生单元，不得仅凭单年数据判断录取概率。",
            "提前了解本批次征集志愿的时间和渠道，若批次内未能录取应立即关注征集志愿公告。",
            "核对报告文本不得出现录取承诺。",
        ],
        "source_ids": source_ids,
        "upgrade_path_preview": upgrade_path_preview,
        "stakeholder_alignment": stakeholder_alignment,
    }
    schema_errors = validate_schema(result, "volunteer_plan")
    if schema_errors:
        result["schema_errors"] = schema_errors
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a minimal volunteer plan.")
    parser.add_argument("--input", required=True, help="Case JSON with candidate_profile and admission_units.")
    parser.add_argument("--hard-filter-results", help="Optional JSON from decision_engine.hard_filter.")
    parser.add_argument("--risk-results", help="Optional JSON from decision_engine.risk_ranker.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()

    payload = load_data(args.input)
    hard_results = list_from_payload(load_data(args.hard_filter_results), "results") if args.hard_filter_results else None
    risk_results = list_from_payload(load_data(args.risk_results), "results") if args.risk_results else None
    result = generate_plan(payload["candidate_profile"], list_from_payload(payload, "admission_units"), hard_results, risk_results)
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result.get("schema_errors") else 1


if __name__ == "__main__":
    raise SystemExit(main())
