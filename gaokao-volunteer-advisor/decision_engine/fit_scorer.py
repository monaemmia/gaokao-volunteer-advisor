"""Multi-dimensional fit scoring engine for admission units.

Scores each unit against a candidate profile across 8 dimensions, then computes
a strategy-weighted total for every strategy defined in strategy_weights.yaml.
The detected strategy (inferred from the candidate profile) drives the primary
total_score returned.

This is a deterministic helper; it never generates conclusions on its own.
Results must be read alongside hard_filter and risk_ranker outputs.

Usage:
    python -m decision_engine.fit_scorer --input <case.json> \
        [--risk-results <risk.json>] [--output <out.json>]
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import (
    ROOT,
    has_overlap,
    list_from_payload,
    load_data,
    text_values,
    validate_schema,
    write_json,
)
from .hard_filter import evaluate_units
from .risk_ranker import rank_units


# ── Dimension score lookup tables ──────────────────────────────────────────────

ADMISSION_RISK_SCORES: dict[str, float] = {
    "S0": 0.0,
    "S1": 1.0,
    "S2": 4.0,
    "S3": 6.0,
    "S4": 8.0,
    "S5": 9.0,
    "S6": 5.0,  # over-conservative
}

ADJUSTMENT_RISK_SCORES: dict[str, float] = {
    "T0": 10.0,
    "T1": 9.0,
    "T2": 6.0,
    "T3": 2.0,
    "T4": 0.0,
}

# Career goal keywords → major name/category keywords that benefit the goal.
_CAREER_GOAL_MAJOR_PATTERNS: dict[str, list[str]] = {
    "电网":   ["电气工程及其自动化", "能源与动力工程", "自动化", "通信工程", "电气类", "能源动力类",
               "发电厂及电力系统", "供用电技术", "电力系统自动化", "电力系统继电保护",
               "输配电工程技术", "新能源装备技术"],
    "国企":   ["电气", "机械", "自动化", "土木", "水利", "能源动力", "会计", "财务", "工商管理",
               "数控技术", "机电一体化", "智能制造装备技术"],
    "考公":   ["法学", "行政管理", "汉语言文学", "会计", "统计", "计算机", "管理类"],
    "考编":   ["法学", "行政管理", "汉语言文学", "教育", "师范", "管理类"],
    "教师":   ["师范", "教育学", "汉语言文学", "数学与应用数学", "英语"],
    "互联网": ["计算机科学与技术", "软件工程", "人工智能", "数据科学", "信息安全", "计算机类"],
    "医院":   ["临床医学", "口腔医学", "护理学", "医学检验技术", "医学影像", "医学类",
               "针灸推拿", "中药学", "药学", "康复治疗技术", "助产"],
    "本科就业": [],  # checked via undergraduate_employability tags instead
    # Vocational / 专科就业 targets
    "技术岗位": ["数控技术", "机电一体化", "智能制造装备技术", "新能源汽车技术",
                "汽车检测与维修", "发电厂及电力系统", "供用电技术",
                "电力系统自动化", "工程测量技术", "测绘地理信息技术"],
    "电力运维": ["发电厂及电力系统", "供用电技术", "电力系统自动化",
                "电力系统继电保护", "输配电工程技术", "新能源装备技术",
                "水电站机电设备与自动化", "电气自动化技术"],
    "医护岗位": ["临床医学", "口腔医学", "护理学", "护理", "助产",
                "针灸推拿", "中药学", "药学", "康复治疗技术", "医学检验技术",
                "医学影像技术", "预防医学"],
    "制造岗位": ["数控技术", "机电一体化", "智能制造装备技术", "新能源汽车技术",
                "汽车检测与维修", "机械设计与制造", "电气自动化技术"],
    "专科就业": ["发电厂及电力系统", "供用电技术", "电力系统自动化", "数控技术",
                "机电一体化", "新能源汽车技术", "护理", "针灸推拿",
                "中药学", "工程测量技术", "烹饪工艺与营养", "铁道交通运营管理",
                "学前教育", "市场营销", "现代物流管理"],
}

# Candidate career_goals keywords → detected strategy name.
# 一线/新一线城市名：考生在职业目标中点名某具体大城市，视为明确的城市导向信号。
_NAMED_CITIES: list[str] = [
    "北京", "上海", "广州", "深圳", "杭州", "成都", "重庆", "武汉",
    "南京", "西安", "苏州", "天津", "长沙", "郑州", "青岛", "厦门",
]

# 显式职业目标/标签关键词 → 策略，按优先级顺序匹配（先匹配者胜）。
# 具体意图（公务员、点名城市）优先于泛化意图（国企）；风险偏好不在此层，
# 不能让"保守"压过"公务员"这类明确目标。
_STRATEGY_SIGNAL_MAP: list[tuple[list[str], str]] = [
    (["考公", "考编", "公务员", "事业单位", "选调", "教师编"], "public_sector"),
    (["考研", "读研", "深造", "提升平台"], "school_platform"),
    (["城市", "留城", "一线", "新一线"] + _NAMED_CITIES, "city_first"),
    (["电网", "国企", "央企", "就业优先", "本科就业"], "employment_first"),
    (["专业优先", "专业方向", "专业发展"], "major_first"),
    (["求稳", "稳妥"], "safety_first"),
]

# University-level-string → school_platform score.
_SCHOOL_LEVEL_SCORES: dict[str, float] = {
    "顶尖":       10.0,
    "985":         9.0,
    "211":         8.0,
    "双一流":      7.5,
    "省属强":      6.0,
    "普通公办":     5.0,
    "国家双高A档":  7.0,
    "国家双高B档":  6.0,
    "国家双高C档":  5.0,
    "国家示范高职":  5.5,
    "国家骨干高职":  4.5,
    "省属重点高职":  4.0,
    "省示范高职":    3.5,
    "普通公办专科":  3.0,
    "民办":         2.0,
    "专科":         1.0,    # fallback when no further detail
}


def _load_strategy_weights() -> dict[str, Any]:
    return load_data(ROOT / "shared" / "config" / "strategy_weights.yaml")


def _detect_strategy(candidate: dict[str, Any]) -> str:
    """Infer a primary strategy from candidate profile fields.

    优先级：显式职业目标/标签关键词（考生真正说出口的意图）> 结构化意图（升本）
    > 风险偏好默认 > 本科就业约束兜底 > ordinary_balanced。保守的风险偏好不再
    压过"公务员"这类明确目标，点名一线城市会被识别为城市导向。
    """
    goals = [str(g).strip() for g in (candidate.get("career_goals") or [])]
    tags  = [str(t).strip() for t in (candidate.get("tags") or [])]
    signal_pool = goals + tags

    # Tier 1 — 显式职业目标/标签关键词（最高优先级）
    for keywords, strategy in _STRATEGY_SIGNAL_MAP:
        if any(kw in text for text in signal_pool for kw in keywords if kw in text):
            return strategy

    # Tier 2 — 结构化强信号：升本意向
    if candidate.get("upgrade_intent") == "junior_to_bachelor":
        return "major_first"

    # Tier 3 — 风险偏好默认（仅当无任何显式目标时）
    risk_pref = str(candidate.get("risk_preference") or "")
    if "保守" in risk_pref:
        return "safety_first"
    if any(kw in risk_pref for kw in ("进取", "冲", "激进", "博")):
        return "school_platform"

    # Tier 4 — 本科就业约束兜底
    if (candidate.get("family_constraints") or {}).get("must_undergraduate_employment"):
        return "employment_first"

    # Tier 5 — 普通家庭综合兜底
    return "ordinary_balanced"


def _score_admission_safety(risk_result: dict[str, Any]) -> tuple[float, str]:
    level = risk_result.get("admission_risk", "S2")
    confidence = risk_result.get("confidence", "medium")
    score = ADMISSION_RISK_SCORES.get(level, 4.0)
    if confidence == "none":
        score = 0.0
        note = f"录取风险 {level}（无历史位次数据，本维度无效）"
    elif confidence == "low":
        score = max(0.0, score - 2.0)
        note = f"录取风险 {level}（低置信度：数据或章程不足，-2分惩罚）"
    elif confidence == "medium":
        score = max(0.0, score - 0.5)
        note = f"录取风险 {level}（中等置信度，-0.5分）"
    else:
        note = f"录取风险 {level}（高置信度）"
    return score, note


def _score_adjustment_safety(risk_result: dict[str, Any]) -> tuple[float, str]:
    level = risk_result.get("adjustment_risk", "T2")
    score = ADJUSTMENT_RISK_SCORES.get(level, 6.0)
    return score, f"调剂风险 {level}"


def _score_major_exit_fit(candidate: dict[str, Any], unit: dict[str, Any]) -> tuple[float, str]:
    """Score how well the unit's major matches the candidate's career goals."""
    goals = [str(g) for g in (candidate.get("career_goals") or [])]
    major_names = text_values(unit.get("majors") or ([unit.get("major_name")] if unit.get("major_name") else []))
    major_text = " ".join(major_names)
    fc = candidate.get("family_constraints") or {}

    score = 5.0  # baseline
    reasons: list[str] = []

    # Career goal → major match
    for goal_kw, major_patterns in _CAREER_GOAL_MAJOR_PATTERNS.items():
        if any(goal_kw in g for g in goals):
            if goal_kw == "本科就业":
                # handled separately via family_constraints
                pass
            elif major_patterns and any(p in major_text for p in major_patterns):
                score = min(10.0, score + 3.0)
                reasons.append(f"专业方向符合{goal_kw}目标")
                break

    # undergraduate employment requirement
    if fc.get("must_undergraduate_employment"):
        # If major likely weak → penalise; if strong → boost
        weak_kws = ["生物科学", "环境科学", "物理学", "基础数学", "历史学", "哲学"]
        strong_kws = ["计算机", "电气", "自动化", "机械", "土木", "会计", "财务", "软件"]
        if any(kw in major_text for kw in weak_kws):
            score = max(0.0, score - 2.0)
            reasons.append("专业本科就业相对较弱，家庭要求本科就业")
        elif any(kw in major_text for kw in strong_kws):
            score = min(10.0, score + 1.0)
            reasons.append("专业本科就业较强")

    # postgraduate dependency vs family constraints
    if not fc.get("can_support_postgraduate"):
        high_dep_kws = ["生物科学", "基础数学", "物理学", "化学", "心理学", "哲学"]
        if any(kw in major_text for kw in high_dep_kws):
            score = max(0.0, score - 2.0)
            reasons.append("专业强读研依赖，但家庭不支持读研")

    # 官方就业率调整
    emp_rate = unit.get("employment_rate_official")
    if emp_rate is not None:
        if emp_rate >= 0.95:
            score = min(10.0, score + 1.0)
            reasons.append(f"官方就业率{emp_rate:.0%}")
        elif emp_rate < 0.75:
            score = max(0.0, score - 1.0)
            reasons.append(f"官方就业率偏低{emp_rate:.0%}")

    note = "；".join(reasons) if reasons else "无明确目标专业匹配信号"
    return score, note


def _score_personal_preference(candidate: dict[str, Any], unit: dict[str, Any]) -> tuple[float, str]:
    major_names = text_values(unit.get("majors") or ([unit.get("major_name")] if unit.get("major_name") else []))
    preferred = candidate.get("preferred_majors") or []
    acceptable = candidate.get("acceptable_majors") or []
    rejected = candidate.get("rejected_majors") or []

    if major_names and has_overlap(major_names, preferred):
        return 9.0, "专业在偏好列表中"
    if major_names and has_overlap(major_names, acceptable):
        return 7.0, "专业在可接受列表中"
    if major_names and has_overlap(major_names, rejected):
        return 2.0, "专业在排斥列表中"
    if not major_names:
        return 5.0, "专业信息不足，使用基准分"
    return 5.0, "专业未在偏好/排斥列表中"


def _score_family_fit(candidate: dict[str, Any], unit: dict[str, Any]) -> tuple[float, str]:
    fc = candidate.get("family_constraints") or {}
    score = 7.0
    reasons: list[str] = []

    budget = candidate.get("budget_per_year")
    cost = unit.get("estimated_total_cost_per_year") or unit.get("tuition")
    if budget and cost:
        if cost <= budget * 0.8:
            score = min(10.0, score + 1.0)
            reasons.append("费用明显低于预算")
        elif cost > budget:
            if candidate.get("budget_type") == "hard":
                score = max(0.0, score - 4.0)
                reasons.append("费用超出硬预算")
            else:
                score = max(0.0, score - 2.0)
                reasons.append("费用超出预期预算")

    if fc.get("can_accept_private_college") is False and unit.get("is_private"):
        score = max(0.0, score - 4.0)
        reasons.append("民办院校，家庭不接受")

    note = "；".join(reasons) if reasons else "费用与家庭条件基本匹配"
    return score, note


def _score_school_platform(candidate: dict[str, Any], unit: dict[str, Any]) -> tuple[float, str]:
    level_str = str(unit.get("university_level") or unit.get("school_level") or "")
    score = 5.0
    for kw, s in _SCHOOL_LEVEL_SCORES.items():
        if kw in level_str:
            score = s
            break
    tags = unit.get("university_tags") or []
    if any("985" in str(t) or "顶尖" in str(t) for t in tags):
        score = max(score, 9.0)
    elif any("211" in str(t) for t in tags):
        score = max(score, 8.0)
    elif any("双一流" in str(t) or "省属强" in str(t) for t in tags):
        score = max(score, 6.5)
    fc = candidate.get("family_constraints") or {}
    if fc.get("can_accept_private_college") is False and score <= 2.0:
        score = 1.0
    note = f"学校平台层级：{level_str or '未知'}"
    postgrad_rate = unit.get("postgraduate_rate")
    if postgrad_rate is not None:
        if postgrad_rate >= 0.30:
            score = min(10.0, score + 1.5)
            note += f"；保研率{postgrad_rate:.0%}（高保研池）"
        elif postgrad_rate >= 0.15:
            score = min(10.0, score + 0.8)
            note += f"；保研率{postgrad_rate:.0%}（中等保研池）"
        elif postgrad_rate < 0.05:
            score = max(0.0, score - 0.5)
            note += f"；保研率{postgrad_rate:.0%}（保研率偏低）"
    # 双高职院：按 dual_high_classification 字段加成
    dual_high = unit.get("dual_high_classification")
    if dual_high == "A":
        score = max(score, 7.5)
        note += "；国家双高A类职院"
    elif dual_high == "B":
        score = max(score, 6.5)
        note += "；国家双高B类职院"
    # 独立学院转设：平台溢价下调
    if unit.get("is_converted_independent_college"):
        score = max(0.0, score - 1.0)
        note += "；独立学院转设，平台溢价下调"
    # 专升本升学率加成（仅对有升本意向的候选人）
    transfer_rate = unit.get("undergraduate_transfer_rate")
    if transfer_rate is not None and candidate.get("upgrade_intent") == "junior_to_bachelor":
        if transfer_rate >= 0.40:
            score = min(10.0, score + 2.0)
            note += f"；升本率{transfer_rate:.0%}（高）"
        elif transfer_rate >= 0.20:
            score = min(10.0, score + 1.0)
            note += f"；升本率{transfer_rate:.0%}（中）"
    # 高职/专科平台加分后上限：专科学校平台不高于 211 层级（8.0），
    # 防止双高B(6.5)+升本率加成(2.0)=8.5 超越普通本科平台的不合理情况
    _is_vocational = any(kw in (level_str or "") for kw in ["专科", "高职"])
    if _is_vocational or dual_high:
        if score > 8.0:
            note += f"；平台评分已达专科上限{score:.1f}→8.0（高职/专科平台不高于211层级）"
            score = 8.0
    return score, note


def _score_school_major_strength(candidate: dict[str, Any], unit: dict[str, Any]) -> tuple[float, str]:
    major_names = text_values(unit.get("majors") or ([unit.get("major_name")] if unit.get("major_name") else []))
    preferred = candidate.get("preferred_majors") or []
    major_strength = unit.get("major_strength_level") or ""
    tags = unit.get("university_tags") or []
    note_parts: list[str] = []
    score = 5.0

    if "国家级一流" in major_strength or any("国家级一流" in str(t) for t in tags):
        score = min(10.0, score + 3.0)
        note_parts.append("国家级一流本科专业")
    elif "省级一流" in major_strength:
        score = min(10.0, score + 1.5)
        note_parts.append("省级一流本科专业")

    if major_names and has_overlap(major_names, preferred):
        score = min(10.0, score + 1.0)
        note_parts.append("偏好专业有专业实力支持")

    industry_match_kws = {
        "电力行业": ["电气", "能源", "自动化"],
        "邮电通信": ["计算机", "通信", "电子信息"],
        "财经": ["会计", "财务", "金融"],
        "交通铁道": ["土木", "交通运输", "铁道"],
    }
    school_background = str(unit.get("school_industry_background") or "")
    for bg, major_kws in industry_match_kws.items():
        if bg in school_background and any(kw in " ".join(major_names) for kw in major_kws):
            score = min(10.0, score + 2.0)
            note_parts.append(f"行业背景({bg})与目标专业匹配")
            break

    note = "；".join(note_parts) if note_parts else "专业实力信息不足"
    return score, note


def _score_city_industry_fit(candidate: dict[str, Any], unit: dict[str, Any]) -> tuple[float, str]:
    goals = [str(g) for g in (candidate.get("career_goals") or [])]
    city = str(unit.get("city") or unit.get("province") or "")
    score = 5.0
    notes: list[str] = []

    # ── City-industry tags on the unit (primary differentiator) ──
    city_tags = unit.get("city_industry_tags") or []
    unit_tags = unit.get("tags") or []
    all_tags = [str(t) for t in (*city_tags, *unit_tags)]

    industry_score_map = {
        "电力产业":       7.5,
        "能源产业":       7.0,
        "制造业":         7.0,
        "交通物流":       6.5,
        "医疗健康":       7.0,
        "信息技术":       8.0,
        "矿业冶金":       6.5,
        "旅游服务":       5.5,
        "现代农业":       5.5,
        "教育":           6.0,
        "财经商贸":       6.5,
    }
    for tag, boost in industry_score_map.items():
        if tag in all_tags:
            score = max(score, boost)
            notes.append(f"城市产业标签：{tag}")

    # ── near-home requirement ──
    fc = candidate.get("family_constraints") or {}
    if fc.get("must_near_home"):
        candidate_province = candidate.get("province") or ""
        unit_province = str(unit.get("province") or "")
        if candidate_province and candidate_province in unit_province:
            score = min(10.0, score + 3.0)
            notes.append("院校在考生所在省份，满足近家需求")
        else:
            score = max(0.0, score - 2.0)
            notes.append("考生要求近家，但院校不在本省")

    # ── goal-based adjustments ──
    for goal in goals:
        if "电网" in goal and "电力产业" not in all_tags:
            score = min(10.0, score + 1.0)
            notes.append("电网岗位城市分布广，城市依赖度中等")
        if "国企" in goal:
            score = min(10.0, score + 0.5)
            notes.append("国企岗位不强依赖一线城市")

    note = "；".join(notes) if notes else f"城市/省份匹配：{city or '未知'}"
    return score, note


def _collect_factors(
    dim_scores: dict[str, tuple[float, str]],
    threshold_pos: float = 7.5,
    threshold_neg: float = 4.0,
) -> tuple[list[str], list[str]]:
    positives = [note for dim, (score, note) in dim_scores.items() if score >= threshold_pos and note]
    negatives = [note for dim, (score, note) in dim_scores.items() if score <= threshold_neg and note]
    return positives, negatives


def score_unit(
    candidate: dict[str, Any],
    unit: dict[str, Any],
    hard_result: dict[str, Any],
    risk_result: dict[str, Any],
    strategy_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if strategy_config is None:
        strategy_config = _load_strategy_weights()

    dim_scores: dict[str, tuple[float, str]] = {
        "admission_safety":     _score_admission_safety(risk_result),
        "adjustment_safety":    _score_adjustment_safety(risk_result),
        "major_exit_fit":       _score_major_exit_fit(candidate, unit),
        "personal_preference":  _score_personal_preference(candidate, unit),
        "family_fit":           _score_family_fit(candidate, unit),
        "school_platform":      _score_school_platform(candidate, unit),
        "school_major_strength":_score_school_major_strength(candidate, unit),
        "city_industry_fit":    _score_city_industry_fit(candidate, unit),
    }

    raw_scores: dict[str, float] = {dim: score for dim, (score, _) in dim_scores.items()}
    dimension_notes: dict[str, str] = {dim: note for dim, (_, note) in dim_scores.items()}

    detected_strategy = _detect_strategy(candidate)
    strategies = strategy_config.get("strategies") or {}

    per_strategy_scores: dict[str, float] = {}
    for strategy_name, strategy_def in strategies.items():
        weights = strategy_def.get("weights") or {}
        total = sum(raw_scores.get(dim, 5.0) * weight for dim, weight in weights.items())
        weight_sum = sum(weights.values())
        per_strategy_scores[strategy_name] = round(total / weight_sum if weight_sum else total, 2)

    primary_total = per_strategy_scores.get(detected_strategy, round(sum(raw_scores.values()) / len(raw_scores), 2))

    positive_factors, negative_factors = _collect_factors(dim_scores)

    result = {
        "unit_id": unit.get("unit_id"),
        "strategy_type": detected_strategy,
        "detected_strategy": detected_strategy,
        "scores": {k: round(v, 2) for k, v in raw_scores.items()},
        "total_score": round(primary_total, 2),
        "per_strategy_scores": per_strategy_scores,
        "positive_factors": positive_factors,
        "negative_factors": negative_factors,
        "dimension_notes": dimension_notes,
    }
    schema_errors = validate_schema(result, "fit_score")
    if schema_errors:
        result["schema_errors"] = schema_errors
    return result


def score_units(
    candidate: dict[str, Any],
    units: list[dict[str, Any]],
    hard_results: list[dict[str, Any]] | None = None,
    risk_results: list[dict[str, Any]] | None = None,
    strategy_config: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    if strategy_config is None:
        strategy_config = _load_strategy_weights()
    if hard_results is None:
        hard_results = evaluate_units(candidate, units)
    if risk_results is None:
        risk_results = rank_units(candidate, units, hard_results)

    hard_by_id = {item["unit_id"]: item for item in hard_results}
    risk_by_id  = {item["unit_id"]: item for item in risk_results}
    return [
        score_unit(
            candidate,
            unit,
            hard_by_id.get(unit.get("unit_id"), {}),
            risk_by_id.get(unit.get("unit_id"), {}),
            strategy_config,
        )
        for unit in units
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute multi-dimensional fit scores for admission units.")
    parser.add_argument("--input", required=True, help="Case JSON with candidate_profile and admission_units.")
    parser.add_argument("--hard-filter-results", help="Optional hard filter results JSON.")
    parser.add_argument("--risk-results", help="Optional risk results JSON.")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()

    payload = load_data(args.input)
    candidate = payload["candidate_profile"]
    units = list_from_payload(payload, "admission_units")

    hard_results = None
    if args.hard_filter_results:
        hard_results = list_from_payload(load_data(args.hard_filter_results), "results")

    risk_results = None
    if args.risk_results:
        risk_results = list_from_payload(load_data(args.risk_results), "results")

    result = {"results": score_units(candidate, units, hard_results, risk_results)}
    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
