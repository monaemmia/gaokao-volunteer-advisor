"""Convert structured decision-engine outputs into family-readable explanations."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import (
    ADJUSTMENT_LABELS,
    ADMISSION_LABELS,
    list_from_payload,
    load_data,
    validate_schema,
    write_json,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe(d: dict[str, Any] | None, *keys: str, default: Any = None) -> Any:
    obj = d or {}
    for k in keys:
        if not isinstance(obj, dict):
            return default
        obj = obj.get(k, default)
    return obj


def _join(items: list[str], sep: str = "；") -> str:
    return sep.join(str(i) for i in items if i)


def _risk_label(level: str | None) -> str:
    return ADMISSION_LABELS.get(level or "", level or "未知")


def _adj_label(level: str | None) -> str:
    return ADJUSTMENT_LABELS.get(level or "", level or "未知")


# ---------------------------------------------------------------------------
# Strategy explanation
# ---------------------------------------------------------------------------

def _explain_strategy(candidate: dict[str, Any], plans: list[dict[str, Any]]) -> str:
    strategy = candidate.get("risk_preference") or "均衡"
    career = _join(candidate.get("career_goals") or [], "、")
    preferred = _join(candidate.get("preferred_majors") or [], "、")
    plan_names = _join([p.get("plan_name") or p.get("strategy_type") or "" for p in plans], "、")
    parts = [f"根据考生偏好（{strategy}）"]
    if preferred:
        parts.append(f"和目标方向（{preferred}）")
    if career:
        parts.append(f"，结合职业目标（{career}）")
    if plan_names:
        parts.append(f"，生成以下候选方案：{plan_names}。")
    return "".join(parts)


def _build_ordinary_balanced_triangle(
    unit: dict[str, Any],
    fit_score: dict[str, Any] | None,
) -> str:
    """为普通家庭考生生成城市×专业×学校三角匹配说明。"""
    if not fit_score:
        return ""
    notes = fit_score.get("dimension_notes") or {}
    city_note = notes.get("city_industry_fit") or ""
    exit_note = notes.get("major_exit_fit") or ""
    plat_note = notes.get("school_platform") or ""
    upgrade = ""
    transfer_rate = unit.get("undergraduate_transfer_rate")
    if transfer_rate is not None:
        upgrade = f"；该校专升本率约 {transfer_rate:.0%}"
    parts = []
    if city_note:
        parts.append(city_note)
    if exit_note:
        parts.append(exit_note)
    if plat_note:
        parts.append(plat_note + upgrade)
    if not parts:
        return ""
    return "【普通家庭综合匹配】" + "。".join(parts) + "。以上三维度综合匹配合理。"


# ---------------------------------------------------------------------------
# Per-unit explanation
# ---------------------------------------------------------------------------

def _explain_admission_risk(risk: dict[str, Any]) -> str:
    level = risk.get("admission_risk")
    rank_analysis = risk.get("rank_analysis") or {}
    parts = [f"录取风险：{_risk_label(level)}（{level}）。"]

    if rank_analysis.get("is_volatile"):
        volatile_warning = rank_analysis.get("volatile_warning")
        if volatile_warning:
            parts.append(volatile_warning)
        cv = rank_analysis.get("rank_variance_pct")
        if cv is not None:
            parts.append(f"历史位次变异系数为 {cv:.2f}，建议参考3年以上位次趋势，不得仅凭单年数据判断。")

    if risk.get("out_of_province_warning"):
        notes = risk.get("out_of_province_notes")
        if notes:
            parts.append(notes)

    reasons = risk.get("risk_reasons") or []
    if reasons:
        parts.append("风险依据：" + _join(reasons[:3]))

    return "".join(parts)


def _explain_adjustment_risk(risk: dict[str, Any]) -> str:
    level = risk.get("adjustment_risk")
    parts = [f"调剂风险：{_adj_label(level)}（{level}）。"]
    if risk.get("not_as_safety_reasons"):
        parts.append("不可用作保底：" + _join(risk["not_as_safety_reasons"]))
    return "".join(parts)


def _explain_fit_highlights(fit_score: dict[str, Any] | None) -> list[str]:
    if not fit_score:
        return []
    # fit_scorer outputs flat dicts: "scores" + "dimension_notes" (not nested "dimensions")
    scores = fit_score.get("scores") or {}
    notes = fit_score.get("dimension_notes") or {}
    highlights = []
    for dim, score in sorted(scores.items(), key=lambda x: -x[1]):
        if not isinstance(score, (int, float)):
            continue
        if score >= 7.0:
            note = notes.get(dim) or ""
            highlights.append(f"{dim}={score:.1f}（{note}）" if note else f"{dim}={score:.1f}")
        if len(highlights) >= 3:
            break
    return highlights


def _explain_concerns(risk: dict[str, Any], hard: dict[str, Any], fit_score: dict[str, Any] | None) -> list[str]:
    concerns: list[str] = []
    # Hard filter concerns
    failed = hard.get("failed_reasons") or []
    for r in failed[:2]:
        concerns.append(r)
    review = hard.get("review_required") or []
    for r in review[:1]:
        concerns.append("需复核：" + r)
    # Low-scoring fit dimensions
    if fit_score:
        scores = fit_score.get("scores") or {}
        notes = fit_score.get("dimension_notes") or {}
        for dim, score in scores.items():
            if not isinstance(score, (int, float)):
                continue
            if score < 4.0:
                note = notes.get(dim) or ""
                concerns.append(f"{dim}偏低（{score:.1f}）：{note}" if note else f"{dim}偏低（{score:.1f}）")
    return concerns[:4]


def _explain_data_limitations(risk: dict[str, Any], major_exit: dict[str, Any] | None) -> list[str]:
    limitations: list[str] = []
    rank_analysis = risk.get("rank_analysis") or {}
    confidence = risk.get("confidence") or "medium"
    risk_tags = risk.get("risk_tags") or []
    n_records = rank_analysis.get("historical_records_count") or 0
    data_level = rank_analysis.get("data_level") or ""

    # Confidence-based language (most important — directly from risk_ranker output)
    if confidence == "none":
        limitations.append(
            "⚠️ 无历史录取位次数据：该招生单元录取风险无法评估，"
            "已从正式方案中排除。补充历史位次数据后需重新分析。"
        )
    elif confidence == "low":
        parts: list[str] = []
        if "charter_missing" in risk_tags:
            parts.append("招生章程未找到（调剂规则及体检限制未知）")
        if n_records == 1:
            parts.append(f"历史录取位次仅{n_records}年")
        if "new_major_no_history" in risk_tags:
            parts.append("新专业/改组，历史数据参考价值有限")
        if parts:
            limitations.append(f"⚠️ 低置信度：{'；'.join(parts)}，建议补充数据后再决策。")
        else:
            limitations.append("⚠️ 低置信度：数据或章程不足，建议人工核实后再决策。")
    elif confidence == "medium":
        if n_records == 2:
            limitations.append(f"历史录取位次仅{n_records}年（中等置信度），大小年判断可靠性有限。")
        if "charter_missing" in risk_tags:
            limitations.append("招生章程未找到，调剂规则及体检限制未知，置信度已降级。")

    # Fallback for data_level when confidence not captured
    if not limitations and data_level in ("school_level", "no_data"):
        limitations.append("历史录取数据不足：仅有校线或无专业组数据，位次估算误差较大。")

    # Major exit KB gaps
    if major_exit:
        evidence = major_exit.get("evidence") or {}
        gaps = evidence.get("gaps") or []
        if gaps:
            limitations.append("专业出口数据存在知识库空缺：" + _join(gaps[:2]) + "（建议人工核实）")

    # Out-of-province small quota (if not already mentioned by volatile notes)
    if risk.get("out_of_province_warning"):
        notes = risk.get("out_of_province_notes") or ""
        if notes and not any(notes[:20] in lim for lim in limitations):
            limitations.append(notes)

    return limitations


def _extract_source_citations(unit: dict[str, Any]) -> dict[str, Any]:
    """Extract source citation summary from unit.source_records when available."""
    sr = unit.get("source_records") or {}
    citations: dict[str, Any] = {}
    if sr.get("admission_plan"):
        p = sr["admission_plan"]
        citations["admission_plan"] = {
            "url": p.get("url"),
            "year": p.get("year"),
            "note": p.get("note") or f"招生计划来源（{p.get('authority_level', '?')}级）",
        }
    if sr.get("charter"):
        c = sr["charter"]
        note = c.get("note") or f"章程来源（{c.get('authority_level', '?')}级）"
        if c.get("status") == "prior_year_fallback":
            note += "【上年章程，当年尚未发布】"
        citations["charter"] = {"url": c.get("url"), "year": c.get("year"), "note": note}
    hist = sr.get("historical_ranks") or []
    if hist:
        citations["historical_ranks"] = [
            {"year": h.get("year"), "url": h.get("url"), "level": h.get("authority_level")}
            for h in hist
        ]
    return citations


def _build_unit_explanation(
    unit: dict[str, Any],
    risk: dict[str, Any],
    hard: dict[str, Any],
    fit_score: dict[str, Any] | None,
    major_exit: dict[str, Any] | None,
    category: str,
) -> dict[str, Any]:
    fit_highlights = _explain_fit_highlights(fit_score)
    # For ordinary_balanced strategy, prepend the city-major-school triangle note
    if fit_score and fit_score.get("strategy_type") == "ordinary_balanced":
        triangle = _build_ordinary_balanced_triangle(unit, fit_score)
        if triangle:
            fit_highlights = [triangle] + fit_highlights
    return {
        "unit_id": unit.get("unit_id", ""),
        "university_name": unit.get("university_name", ""),
        "major_or_group": unit.get("group_name") or unit.get("major_name") or "",
        "category": category,
        "recommendation_reason": risk.get("risk_reasons", [""])[0] if risk.get("risk_reasons") else "当前位次在录取区间内",
        "admission_risk_explanation": _explain_admission_risk(risk),
        "adjustment_risk_explanation": _explain_adjustment_risk(risk),
        "fit_highlights": fit_highlights,
        "concerns": _explain_concerns(risk, hard, fit_score),
        "data_limitations": _explain_data_limitations(risk, major_exit),
        "source_citations": _extract_source_citations(unit),
    }


# ---------------------------------------------------------------------------
# Excluded unit explanation
# ---------------------------------------------------------------------------

def _build_excluded_explanation(excluded: dict[str, Any]) -> dict[str, Any]:
    action = excluded.get("action") or "exclude"
    rule_id = excluded.get("rule_id") or ""
    reason = excluded.get("reason") or ""
    rescuable = excluded.get("manual_review_possible", False)

    if action == "not_as_safety":
        family_text = f"该招生单元不可用作保底。{reason}"
    elif action == "exclude":
        family_text = f"该招生单元已被排除，不进入最终方案。{reason}"
    else:
        family_text = f"该招生单元需人工复核后决定是否保留。{reason}"

    return {
        "unit_id": excluded.get("unit_id", ""),
        "university_name": excluded.get("university_name", ""),
        "major_or_group": excluded.get("major_or_group", ""),
        "action": action,
        "exclusion_rule": rule_id,
        "family_explanation": family_text,
        "rescuable": rescuable,
    }


# ---------------------------------------------------------------------------
# Stakeholder alignment explanation (family disagreement / consensus)
# ---------------------------------------------------------------------------

def _build_stakeholder_section(
    volunteer_plan: dict[str, Any] | None,
    units_by_id: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """Narrate the family alignment block for a non-technical reader.

    Returns None when no influencer data was provided. Presentation only — mirrors
    the detect-and-present philosophy and never re-ranks anything.
    """
    alignment = (volunteer_plan or {}).get("stakeholder_alignment")
    if not alignment:
        return None
    analysis = alignment.get("conflict_analysis") or {}

    def _names(ids: list[str]) -> list[str]:
        out = []
        for uid in ids:
            unit = units_by_id.get(uid) or {}
            name = unit.get("university_name") or uid
            group = unit.get("group_name") or unit.get("major_name") or ""
            out.append(f"{name} {group}".strip())
        return out

    conflict_lines = []
    for c in analysis.get("conflicts") or []:
        sev = {"high": "高", "medium": "中", "low": "低"}.get(c.get("severity", ""), c.get("severity", ""))
        conflict_lines.append(f"[{sev}] {c.get('discussion_prompt', '')}")

    return {
        "summary": analysis.get("summary", ""),
        "conflict_explanations": conflict_lines,
        "consensus_zone": _names(alignment.get("consensus_zone_unit_ids") or []),
        "candidate_leaning": _names(alignment.get("candidate_leaning_unit_ids") or []),
        "parent_leaning": _names(alignment.get("parent_leaning_unit_ids") or []),
        "contested": _names(alignment.get("contested_unit_ids") or []),
        "negotiation_guidance": analysis.get("negotiation_guidance") or [],
        "principle": "本工具坚持考生为中心：分歧透明呈现、并列保留，由家庭协商排序，不替任何一方下结论。",
    }


# ---------------------------------------------------------------------------
# Volatile unit notes
# ---------------------------------------------------------------------------

def _collect_volatile_notes(risk_results: list[dict[str, Any]], units_by_id: dict[str, dict[str, Any]]) -> list[str]:
    notes = []
    for risk in risk_results:
        if _safe(risk, "rank_analysis", "is_volatile"):
            unit_id = risk.get("unit_id") or ""
            unit = units_by_id.get(unit_id) or {}
            name = unit.get("university_name") or unit_id
            group = unit.get("group_name") or ""
            warning = _safe(risk, "rank_analysis", "volatile_warning") or "历史位次波动较大"
            notes.append(f"【{name} {group}】{warning}")
    return notes


# ---------------------------------------------------------------------------
# Main builder
# ---------------------------------------------------------------------------

def build_explanations(
    candidate: dict[str, Any],
    admission_units: list[dict[str, Any]],
    hard_filter_results: list[dict[str, Any]],
    risk_results: list[dict[str, Any]],
    fit_scores: list[dict[str, Any]] | None = None,
    major_exit_profiles: list[dict[str, Any]] | None = None,
    volunteer_plan: dict[str, Any] | None = None,
) -> dict[str, Any]:
    case_id = candidate.get("candidate_id") or "unknown"
    units_by_id = {u["unit_id"]: u for u in admission_units}
    hard_by_id = {r["unit_id"]: r for r in hard_filter_results}
    risk_by_id = {r["unit_id"]: r for r in risk_results}
    fit_by_id: dict[str, dict[str, Any]] = {r["unit_id"]: r for r in (fit_scores or [])}
    # major_exit_profiles are keyed by major_name, not unit_id
    exit_by_name: dict[str, dict[str, Any]] = {
        r.get("major_name", ""): r for r in (major_exit_profiles or []) if r.get("major_name")
    }

    # Build category map from plan
    category_by_id: dict[str, str] = {}
    plans = (volunteer_plan or {}).get("plans") or []
    if plans:
        for vol in (plans[0].get("volunteers") or []):
            category_by_id[vol["unit_id"]] = vol.get("category") or "备选"

    # Usable units
    unit_explanations = []
    excluded_explanations = []

    # First pass: excluded
    for ex in (volunteer_plan or {}).get("excluded_units") or []:
        excluded_explanations.append(_build_excluded_explanation(ex))

    # Second pass: usable
    for unit_id, unit in units_by_id.items():
        hard = hard_by_id.get(unit_id) or {}
        if hard.get("status") in ("exclude", "not_final_plan"):
            continue
        risk = risk_by_id.get(unit_id) or {}
        fit = fit_by_id.get(unit_id)
        # Best-effort: find first matching major_exit entry for this unit
        unit_majors = unit.get("majors") or []
        major_exit: dict[str, Any] | None = None
        for m in unit_majors:
            mname = m.get("major_name", "") if isinstance(m, dict) else ""
            if mname and mname in exit_by_name:
                major_exit = exit_by_name[mname]
                break
        category = category_by_id.get(unit_id) or "备选"
        unit_explanations.append(
            _build_unit_explanation(unit, risk, hard, fit, major_exit, category)
        )

    # Strategy explanation
    strategy_explanation = _explain_strategy(candidate, plans)

    # Volatile notes
    volatile_notes = _collect_volatile_notes(risk_results, units_by_id)

    # Final notes from fallback guidance
    fallback = (volunteer_plan or {}).get("fallback_guidance") or {}
    final_notes_parts = []
    if fallback.get("summary"):
        final_notes_parts.append(fallback["summary"])
    if not fallback.get("has_real_safety"):
        final_notes_parts.append("当前方案缺少真实保底，请补充保底志愿后再提交。")
    final_notes = "".join(final_notes_parts)

    # Stakeholder alignment narration (family disagreement / consensus)
    stakeholder_section = _build_stakeholder_section(volunteer_plan, units_by_id)

    result = {
        "case_id": case_id,
        "strategy_explanation": strategy_explanation,
        "unit_explanations": unit_explanations,
        "excluded_unit_explanations": excluded_explanations,
        "volatile_unit_notes": volatile_notes,
        "final_notes": final_notes,
        "generated_by": "decision_engine.explanation_builder",
    }
    if stakeholder_section:
        result["stakeholder_alignment_explanation"] = stakeholder_section
    schema_errors = validate_schema(result, "explanation_result")
    if schema_errors:
        result["schema_errors"] = schema_errors
    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Build human-readable explanations from decision-engine outputs.")
    parser.add_argument("--input", required=True, help="Case JSON with candidate_profile and admission_units.")
    parser.add_argument("--plan", help="volunteer_plan JSON from plan_generator.")
    parser.add_argument("--hard-filter-results", help="JSON from hard_filter.")
    parser.add_argument("--risk-results", help="JSON from risk_ranker.")
    parser.add_argument("--fit-scores", help="JSON from fit_scorer.")
    parser.add_argument("--major-exit-profiles", help="JSON from major_exit_analyzer.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()

    payload = load_data(args.input)
    candidate = payload["candidate_profile"]
    units = list_from_payload(payload, "admission_units")

    hard_results = list_from_payload(load_data(args.hard_filter_results), "results") if args.hard_filter_results else []
    risk_results = list_from_payload(load_data(args.risk_results), "results") if args.risk_results else []
    fit_scores = list_from_payload(load_data(args.fit_scores), "results") if args.fit_scores else None
    exit_profiles = list_from_payload(load_data(args.major_exit_profiles), "results") if args.major_exit_profiles else None
    plan = load_data(args.plan) if args.plan else None

    result = build_explanations(candidate, units, hard_results, risk_results, fit_scores, exit_profiles, plan)

    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result.get("schema_errors") else 1


if __name__ == "__main__":
    raise SystemExit(main())
