"""Stakeholder conflict detection — candidate-centered, detect-and-present only.

This module NEVER alters admission risk (S-level), adjustment risk (T-level), or
fit scores. It compares the candidate's own preferences against each influencer's
views (parents, relatives, teachers) and surfaces disagreements plus a consensus
basis the family can negotiate around. The person who will actually attend and
work — the candidate — stays at the center; conflicts are made transparent and
negotiable rather than silently resolved in anyone's favor.
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import has_overlap, load_data, text_values, validate_schema, write_json

_RISK_RANK = {"保守": 0, "均衡": 1, "激进": 2}
_COST_KEYWORDS = ["公办", "民办", "学费", "费用", "花钱", "性价比", "便宜", "贵"]
_SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2}


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------

def _normalize_risk(value: str | None) -> str | None:
    if not value:
        return None
    if value in _RISK_RANK:
        return value
    if "稳" in value or "保守" in value:
        return "保守"
    if "进取" in value or "激进" in value or "冲" in value or "博" in value:
        return "激进"
    if "均衡" in value:
        return "均衡"
    return None


def _has_kw(items: list[str] | None, keywords: list[str]) -> bool:
    for item in items or []:
        for kw in keywords:
            if kw in str(item):
                return True
    return False


def _max_severity(severities: list[str]) -> str:
    best = "low"
    for sev in severities:
        if _SEVERITY_ORDER.get(sev, 0) > _SEVERITY_ORDER.get(best, 0):
            best = sev
    return best


# ---------------------------------------------------------------------------
# Party views
# ---------------------------------------------------------------------------

def _candidate_view(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "label": "考生",
        "preferred_majors": candidate.get("preferred_majors") or [],
        "rejected_majors": list(candidate.get("rejected_majors") or []),
        "absolutely_rejected_majors": list(candidate.get("absolutely_rejected_majors") or []),
        "preferred_cities": candidate.get("preferred_cities") or [],
        "rejected_cities": candidate.get("rejected_cities") or [],
        "risk_attitude": _normalize_risk(candidate.get("risk_preference")),
        "priority": _infer_candidate_priority(candidate),
    }


def _infer_candidate_priority(candidate: dict[str, Any]) -> str | None:
    """Infer the candidate's revealed top priority from profile signals."""
    if candidate.get("preferred_majors"):
        return "major"
    career = " ".join(candidate.get("career_goals") or [])
    if any(kw in career for kw in ("考研", "深造", "升学", "平台")):
        return "school"
    if candidate.get("preferred_cities") or (candidate.get("family_constraints") or {}).get("must_near_home"):
        return "city"
    if (candidate.get("family_constraints") or {}).get("must_undergraduate_employment"):
        return "employment"
    return None


def _influencers(candidate: dict[str, Any]) -> list[dict[str, Any]]:
    views = candidate.get("stakeholder_views") or []
    result: list[dict[str, Any]] = []
    for idx, view in enumerate(views):
        if not isinstance(view, dict):
            continue
        if view.get("stakeholder") == "candidate":
            continue  # candidate's own voice comes from top-level fields
        label = view.get("label") or _DEFAULT_LABELS.get(view.get("stakeholder", ""), f"影响人{idx + 1}")
        result.append(
            {
                "label": label,
                "influence_weight": view.get("influence_weight") or "medium",
                "preferred_majors": view.get("preferred_majors") or [],
                "rejected_majors": view.get("rejected_majors") or [],
                "preferred_cities": view.get("preferred_cities") or [],
                "rejected_cities": view.get("rejected_cities") or [],
                "priority": view.get("priority") or None,
                "risk_attitude": _normalize_risk(view.get("risk_attitude")),
                "nonnegotiables": view.get("nonnegotiables") or [],
            }
        )
    return result


_DEFAULT_LABELS = {
    "father": "父亲",
    "mother": "母亲",
    "parents": "父母",
    "guardian": "监护人",
    "relative_industry": "行业亲戚",
    "teacher": "老师",
    "other": "其他影响人",
}


# ---------------------------------------------------------------------------
# Dimension conflict detectors
# ---------------------------------------------------------------------------

def _major_conflict(cand: dict[str, Any], influencers: list[dict[str, Any]]) -> dict[str, Any] | None:
    positions: list[dict[str, str]] = []
    severities: list[str] = []
    touches_nonneg = False
    for inf in influencers:
        signals: list[str] = []
        # influencer rejects something the candidate prefers
        if has_overlap(cand["preferred_majors"], inf["rejected_majors"]):
            if _has_kw(inf["nonnegotiables"], list(inf["rejected_majors"])):
                signals.append("high")
                touches_nonneg = True
            else:
                signals.append("medium")
        # candidate absolutely rejects something the influencer pushes
        if has_overlap(cand["absolutely_rejected_majors"], inf["preferred_majors"]):
            signals.append("high")
            touches_nonneg = True
        elif has_overlap(cand["rejected_majors"], inf["preferred_majors"]):
            signals.append("medium")
        # both have directions but they do not overlap → divergent direction
        if (
            not signals
            and cand["preferred_majors"]
            and inf["preferred_majors"]
            and not has_overlap(cand["preferred_majors"], inf["preferred_majors"])
        ):
            signals.append("low")
        if signals:
            sev = _max_severity(signals)
            severities.append(sev)
            pos = "、".join(text_values(inf["preferred_majors"])[:3]) or "不同方向"
            if inf["rejected_majors"]:
                pos += f"（反对：{('、'.join(text_values(inf['rejected_majors'])[:2]))}）"
            positions.append({"label": inf["label"], "position": pos})
    if not positions:
        return None
    cand_pos = "、".join(text_values(cand["preferred_majors"])[:3]) or "未明确"
    return {
        "dimension": "major",
        "parties": ["考生"] + [p["label"] for p in positions],
        "candidate_position": cand_pos,
        "influencer_positions": positions,
        "severity": _max_severity(severities),
        "touches_nonnegotiable": touches_nonneg,
        "discussion_prompt": (
            f"专业方向存在分歧：考生倾向「{cand_pos}」，"
            + "；".join(f"{p['label']}倾向「{p['position']}」" for p in positions)
            + "。建议并列保留各方方向的对应院校，由考生在了解专业出口后主导排序——专业关系到未来4年学习与就业，应以考生承受力为先。"
        ),
    }


def _city_conflict(cand: dict[str, Any], influencers: list[dict[str, Any]]) -> dict[str, Any] | None:
    positions: list[dict[str, str]] = []
    severities: list[str] = []
    touches_nonneg = False
    for inf in influencers:
        signals: list[str] = []
        if has_overlap(cand["preferred_cities"], inf["rejected_cities"]):
            if _has_kw(inf["nonnegotiables"], ["省内", "就近", "本地", "本省"]):
                signals.append("high")
                touches_nonneg = True
            else:
                signals.append("medium")
        if (
            not signals
            and cand["preferred_cities"]
            and inf["preferred_cities"]
            and not has_overlap(cand["preferred_cities"], inf["preferred_cities"])
        ):
            signals.append("low")
        if signals:
            severities.append(_max_severity(signals))
            pos = "、".join(inf["preferred_cities"][:3]) or "不同城市"
            if inf["rejected_cities"]:
                pos += f"（反对：{('、'.join(inf['rejected_cities'][:2]))}）"
            positions.append({"label": inf["label"], "position": pos})
    if not positions:
        return None
    cand_pos = "、".join(cand["preferred_cities"][:3]) or "未明确"
    return {
        "dimension": "city",
        "parties": ["考生"] + [p["label"] for p in positions],
        "candidate_position": cand_pos,
        "influencer_positions": positions,
        "severity": _max_severity(severities),
        "touches_nonnegotiable": touches_nonneg,
        "discussion_prompt": (
            f"城市/地域存在分歧：考生倾向「{cand_pos}」，"
            + "；".join(f"{p['label']}倾向「{p['position']}」" for p in positions)
            + "。建议明确就近的真实原因（费用、照顾、就业网络），用数据而非情绪权衡。"
        ),
    }


def _risk_conflict(cand: dict[str, Any], influencers: list[dict[str, Any]]) -> dict[str, Any] | None:
    cand_risk = cand["risk_attitude"]
    if cand_risk is None:
        return None
    positions: list[dict[str, str]] = []
    severities: list[str] = []
    for inf in influencers:
        inf_risk = inf["risk_attitude"]
        if inf_risk is None:
            continue
        gap = abs(_RISK_RANK[inf_risk] - _RISK_RANK[cand_risk])
        if gap == 0:
            continue
        severities.append("high" if gap >= 2 else "low")
        positions.append({"label": inf["label"], "position": inf_risk})
    if not positions:
        return None
    return {
        "dimension": "risk",
        "parties": ["考生"] + [p["label"] for p in positions],
        "candidate_position": cand_risk,
        "influencer_positions": positions,
        "severity": _max_severity(severities),
        "touches_nonnegotiable": False,
        "discussion_prompt": (
            f"风险偏好存在分歧：考生为「{cand_risk}」，"
            + "；".join(f"{p['label']}为「{p['position']}」" for p in positions)
            + "。冲稳保比例需家庭统一，否则志愿表会被反复改动。建议先就'最坏可接受结果'达成一致，再定冲刺幅度。"
        ),
    }


def _priority_conflict(cand: dict[str, Any], influencers: list[dict[str, Any]]) -> dict[str, Any] | None:
    cand_pri = cand["priority"]
    if cand_pri is None:
        return None
    positions: list[dict[str, str]] = []
    severities: list[str] = []
    for inf in influencers:
        inf_pri = inf["priority"]
        if inf_pri is None or inf_pri == cand_pri:
            continue
        severities.append("medium" if inf["influence_weight"] == "high" else "low")
        positions.append({"label": inf["label"], "position": _PRIORITY_LABELS.get(inf_pri, inf_pri)})
    if not positions:
        return None
    return {
        "dimension": "priority",
        "parties": ["考生"] + [p["label"] for p in positions],
        "candidate_position": _PRIORITY_LABELS.get(cand_pri, cand_pri),
        "influencer_positions": positions,
        "severity": _max_severity(severities),
        "touches_nonnegotiable": False,
        "discussion_prompt": (
            f"优先级存在分歧：考生最看重「{_PRIORITY_LABELS.get(cand_pri, cand_pri)}」，"
            + "；".join(f"{p['label']}最看重「{p['position']}」" for p in positions)
            + "。学校平台、专业、城市三者常难兼得，建议先排定家庭统一的取舍次序。"
        ),
    }


_PRIORITY_LABELS = {
    "school": "学校平台",
    "major": "专业",
    "city": "城市",
    "employment": "就业出口",
    "cost": "费用",
}


# ---------------------------------------------------------------------------
# Consensus basis
# ---------------------------------------------------------------------------

def _consensus_basis(cand: dict[str, Any], influencers: list[dict[str, Any]]) -> dict[str, Any]:
    all_preferred_majors = list(cand["preferred_majors"])
    all_preferred_cities = list(cand["preferred_cities"])
    all_rejected_majors = list(cand["rejected_majors"]) + list(cand["absolutely_rejected_majors"])
    all_rejected_cities = list(cand["rejected_cities"])
    priorities: dict[str, int] = {}
    if cand["priority"]:
        priorities[cand["priority"]] = priorities.get(cand["priority"], 0) + 1
    for inf in influencers:
        all_preferred_majors += inf["preferred_majors"]
        all_preferred_cities += inf["preferred_cities"]
        all_rejected_majors += inf["rejected_majors"]
        all_rejected_cities += inf["rejected_cities"]
        if inf["priority"]:
            priorities[inf["priority"]] = priorities.get(inf["priority"], 0) + 1

    majors_ok = _dedup(
        m for m in all_preferred_majors if not has_overlap([m], all_rejected_majors)
    )
    cities_ok = _dedup(
        c for c in all_preferred_cities if not has_overlap([c], all_rejected_cities)
    )
    shared = [_PRIORITY_LABELS.get(p, p) for p, n in priorities.items() if n >= 2]
    return {
        "majors_no_one_rejects": majors_ok,
        "cities_no_one_rejects": cities_ok,
        "shared_priorities": shared,
    }


def _dedup(items: Any) -> list[str]:
    seen: dict[str, None] = {}
    for item in items:
        key = str(item).strip()
        if key:
            seen.setdefault(key, None)
    return list(seen.keys())


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_conflicts(candidate: dict[str, Any]) -> dict[str, Any]:
    """Compare candidate vs influencers; return a conflict analysis (no scoring impact)."""
    influencers = _influencers(candidate)
    cand = _candidate_view(candidate)
    has_data = bool(influencers)

    conflicts: list[dict[str, Any]] = []
    if has_data:
        for detector in (_major_conflict, _city_conflict, _risk_conflict, _priority_conflict):
            conflict = detector(cand, influencers)
            if conflict:
                conflicts.append(conflict)

    consensus = _consensus_basis(cand, influencers) if has_data else {
        "majors_no_one_rejects": _dedup(cand["preferred_majors"]),
        "cities_no_one_rejects": _dedup(cand["preferred_cities"]),
        "shared_priorities": [],
    }

    high = sum(1 for c in conflicts if c["severity"] == "high")
    medium = sum(1 for c in conflicts if c["severity"] == "medium")
    low = sum(1 for c in conflicts if c["severity"] == "low")

    if not has_data:
        summary = "未提供影响人意见，未做家庭分歧分析（仅以考生本人偏好规划）。"
    elif not conflicts:
        summary = (
            f"已纳入 {len(influencers)} 位影响人意见，未检测到明显分歧；"
            f"共识区含 {len(consensus['majors_no_one_rejects'])} 个无人反对的专业方向。"
        )
    else:
        summary = (
            f"检测到 {len(conflicts)} 项分歧（高{high}/中{medium}/低{low}），"
            f"共识区含 {len(consensus['majors_no_one_rejects'])} 个无人反对的专业方向，可优先锁定。"
        )

    result = {
        "has_stakeholder_data": has_data,
        "stakeholder_count": len(influencers),
        "decision_dynamics": candidate.get("decision_dynamics"),
        "conflicts": conflicts,
        "consensus_basis": consensus,
        "summary": summary,
        "negotiation_guidance": _negotiation_guidance(candidate, conflicts, high),
        "generated_by": "decision_engine.stakeholder_conflict",
    }
    schema_errors = validate_schema(result, "stakeholder_conflict")
    if schema_errors:
        result["schema_errors"] = schema_errors
    return result


def _negotiation_guidance(candidate: dict[str, Any], conflicts: list[dict[str, Any]], high: int) -> list[str]:
    guidance: list[str] = []
    dynamics = candidate.get("decision_dynamics") or {}
    if high:
        guidance.append(
            "存在红线级分歧，建议在动手填报前单独沟通达成一致，避免在志愿表上互相删改导致漏报。"
        )
    if dynamics.get("primary_decider") == "parents":
        guidance.append(
            "决策主要由父母主导：建议以本报告'共识区'院校作为讨论起点，用数据而非情绪推进。"
        )
    if dynamics.get("candidate_autonomy_level") == "low":
        guidance.append(
            "考生自主度较低，但4年就读与就业最终由考生承担，建议至少保留 1–2 个考生主导的志愿位。"
        )
    guidance.append(
        "共识区院校（各方都不反对）可优先锁定；分歧院校在方案中并列呈现并标注归属，由家庭协商排序，本工具不替任一方下结论。"
    )
    return guidance


# ---------------------------------------------------------------------------
# Unit-level annotation (consensus_status) — attaches to an existing plan
# ---------------------------------------------------------------------------

def _party_supports(unit_majors: list[str], unit_city: str, party: dict[str, Any], key_majors: str, key_cities: str) -> bool:
    if has_overlap(unit_majors, party.get(key_majors) or []):
        return True
    if unit_city and has_overlap([unit_city], party.get(key_cities) or []):
        return True
    return False


def _party_opposes(unit: dict[str, Any], unit_majors: list[str], unit_city: str, party: dict[str, Any], is_influencer: bool) -> bool:
    if has_overlap(unit_majors, party.get("rejected_majors") or []):
        return True
    if is_influencer and has_overlap(unit_majors, party.get("absolutely_rejected_majors") or []):
        return True
    if not is_influencer and has_overlap(unit_majors, party.get("absolutely_rejected_majors") or []):
        return True
    if unit_city and has_overlap([unit_city], party.get("rejected_cities") or []):
        return True
    if is_influencer and unit.get("is_private") and _has_kw(party.get("nonnegotiables"), ["公办"]):
        return True
    return False


def _unit_consensus_status(cand: dict[str, Any], influencers: list[dict[str, Any]], unit: dict[str, Any]) -> str:
    unit_majors = text_values(unit.get("majors"))
    if unit.get("group_name"):
        unit_majors = unit_majors + [str(unit["group_name"])]
    unit_city = str(unit.get("city") or unit.get("school_province") or "")

    cand_supports = _party_supports(unit_majors, unit_city, cand, "preferred_majors", "preferred_cities")
    cand_opposes = _party_opposes(unit, unit_majors, unit_city, cand, is_influencer=False)

    inf_supports = any(
        _party_supports(unit_majors, unit_city, inf, "preferred_majors", "preferred_cities")
        for inf in influencers
    )
    inf_opposes = any(
        _party_opposes(unit, unit_majors, unit_city, inf, is_influencer=True)
        for inf in influencers
    )

    if cand_opposes or inf_opposes:
        return "contested"
    if cand_supports and inf_supports:
        return "consensus"
    if cand_supports:
        return "candidate_leaning"
    if inf_supports:
        return "parent_leaning"
    return "neutral"


def build_stakeholder_alignment(
    candidate: dict[str, Any],
    plans: list[dict[str, Any]],
    units_by_id: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """Annotate each volunteer with consensus_status and summarize alignment.

    Returns None when no influencer data is present (nothing to align). Mutates the
    `plans` in place by adding `consensus_status` to each volunteer entry. Never
    touches admission_risk, adjustment_risk, ordering, or fit scores.
    """
    influencers = _influencers(candidate)
    if not influencers:
        return None
    cand = _candidate_view(candidate)

    status_by_unit: dict[str, str] = {}
    for plan in plans:
        for vol in plan.get("volunteers") or []:
            unit = units_by_id.get(vol.get("unit_id", "")) or {}
            status = _unit_consensus_status(cand, influencers, unit)
            vol["consensus_status"] = status
            status_by_unit[vol.get("unit_id", "")] = status

    buckets: dict[str, list[str]] = {
        "consensus": [],
        "candidate_leaning": [],
        "parent_leaning": [],
        "contested": [],
        "neutral": [],
    }
    for unit_id, status in status_by_unit.items():
        buckets.setdefault(status, []).append(unit_id)

    return {
        "conflict_analysis": detect_conflicts(candidate),
        "consensus_zone_unit_ids": sorted(buckets["consensus"]),
        "candidate_leaning_unit_ids": sorted(buckets["candidate_leaning"]),
        "parent_leaning_unit_ids": sorted(buckets["parent_leaning"]),
        "contested_unit_ids": sorted(buckets["contested"]),
        "note": (
            "consensus_status 已标注到每个志愿（consensus/candidate_leaning/parent_leaning/"
            "contested/neutral）。本块仅用于呈现与协商，不改变录取风险、调剂风险或排序。"
        ),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Detect candidate-vs-influencer conflicts (detect-and-present only).")
    parser.add_argument("--input", required=True, help="Case JSON with candidate_profile.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()
    payload = load_data(args.input)
    candidate = payload.get("candidate_profile", payload)
    result = detect_conflicts(candidate)
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result.get("schema_errors") else 1


if __name__ == "__main__":
    raise SystemExit(main())
