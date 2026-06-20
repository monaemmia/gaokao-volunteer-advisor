"""Rule-based major exit analyzer.

Given a major name or category, produces a MajorExitProfile by matching against
known patterns from tag_dictionary.yaml.  This is deterministic — it never
invents data.  For majors not in the built-in knowledge base, the profile
returns low-confidence entries and explicit evidence gaps.

Usage:
    python -m decision_engine.major_exit_analyzer --major "电气工程及其自动化" \
        [--candidate <case.json>] [--output <out.json>]

    python -m decision_engine.major_exit_analyzer \
        --input <case.json> --output <out.json>   # analyzes all units in case
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import ROOT, load_data, validate_schema, write_json


# ── Built-in major knowledge base ──────────────────────────────────────────────
# Each entry covers one category.  Keys match major_name or major_category substrings.
# Sources: tag_dictionary examples + general academic knowledge.

_MAJOR_KB: list[dict[str, Any]] = [
    {
        "keywords": ["电气工程及其自动化", "电气类", "电气工程"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["physics_high", "math_high"],
            "learning_notes": "电路原理、电机学、电力系统、自动控制；实验、仿真和实习比重较大。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "power_grid", "state_owned_enterprise", "enterprise_tech"],
            "representative_exits": ["电网（国家电网/南方电网）", "发电集团", "电力设计院", "新能源企业", "工业自动化企业"],
            "undergraduate_employability": "strong",
            "career_notes": "本科就业强，电网招聘依赖此专业，普通院校可获稳定国企岗位。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong"],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["large_category_division_risk"],
            "adjustment_regret_risk": "low",
            "risk_notes": "大类招生时需确认是否含不接受的专业方向。",
        },
        "decision_notes": {
            "recommended_conditions": "目标电网/国企技术岗，接受现场/设备工作环境，物理基础较好。",
            "not_recommended_conditions": "明确排斥工厂/工地/现场环境，偏好纯软件或数据工作。",
            "alternatives": ["自动化", "能源与动力工程", "电子信息工程"],
        },
    },
    {
        "keywords": ["自动化", "自动化类"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["physics_high", "math_high", "programming_high"],
            "learning_notes": "控制理论、单片机、PLC、机器人；偏向工程实践。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "enterprise_tech", "state_owned_enterprise", "power_grid"],
            "representative_exits": ["工业自动化企业", "电网", "机器人/智能制造", "工控系统", "新能源企业"],
            "undergraduate_employability": "strong",
            "career_notes": "就业面广，本科即可入行制造业技术岗，向计算机方向转型也有空间。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong"],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "出口与电气工程相近，调剂进入可接受度较高。",
        },
        "decision_notes": {
            "recommended_conditions": "接受工业/制造场景，有意进入电网或自动化领域。",
            "not_recommended_conditions": "明确只想做纯互联网软件开发。",
            "alternatives": ["电气工程及其自动化", "机械工程", "计算机科学与技术"],
        },
    },
    {
        "keywords": ["计算机科学与技术", "软件工程", "计算机类", "人工智能", "数据科学", "信息安全"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["math_high", "programming_high", "stress_high"],
            "learning_notes": "数学（高数/线代/离散/概率）、编程语言、算法、操作系统、数据库。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["internet_tech", "enterprise_tech", "public_sector"],
            "representative_exits": ["互联网大厂", "软件企业", "银行科技部门", "政府信息化岗", "考公（部分岗）"],
            "undergraduate_employability": "strong",
            "career_notes": "本科就业出口极广，但行情与供需波动有关；头部岗位竞争激烈。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong", "school_dependency_high"],
            "postgraduate_dependency": "low",
            "school_dependency": "high",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["hot_name_weak_training"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "不同学校培养质量差异大；普通院校需关注实训条件。",
        },
        "decision_notes": {
            "recommended_conditions": "数学和逻辑能力较强，接受编程学习，可接受竞争激烈环境。",
            "not_recommended_conditions": "明确排斥编程；或家庭无法支持读研且普通院校竞争力不足。",
            "alternatives": ["信息管理与信息系统", "电子信息工程", "通信工程"],
        },
    },
    {
        "keywords": ["能源与动力工程", "能源动力类", "热能与动力工程"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["physics_high", "math_high"],
            "learning_notes": "热力学、流体力学、传热学、动力机械；实验和工厂实习为主。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "power_grid", "state_owned_enterprise"],
            "representative_exits": ["发电集团", "电力设计院", "新能源企业", "航天/燃气轮机", "暖通工程"],
            "undergraduate_employability": "strong",
            "career_notes": "与电气工程协同性强，在国企发电/新能源领域需求稳定。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong"],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "专业出口明确，调剂接受度较高。",
        },
        "decision_notes": {
            "recommended_conditions": "目标国企/能源，接受发电厂/电站场景。",
            "not_recommended_conditions": "只想做计算机或纯互联网工作。",
            "alternatives": ["电气工程及其自动化", "自动化", "新能源科学与工程"],
        },
    },
    {
        "keywords": ["土木工程", "土木类", "工程管理", "建筑环境", "岩土"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["physics_high", "math_high", "stress_high"],
            "learning_notes": "结构力学、材料力学、建筑制图、施工组织；实习和现场工作量大。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "state_owned_enterprise"],
            "representative_exits": ["施工企业（八大央企）", "设计院", "监理单位", "政府工程管理部门"],
            "undergraduate_employability": "medium",
            "career_notes": "本科就业可入行，但行业周期性明显，头部国企竞争力强，地产下行对民企影响大。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong"],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "行业景气度需关注；需确认考生接受现场/工地环境。",
        },
        "decision_notes": {
            "recommended_conditions": "接受工地现场，目标施工国企或政府部门。",
            "not_recommended_conditions": "明确排斥工地/现场；家庭有较强排斥。",
            "alternatives": ["电气工程及其自动化", "机械工程", "工程管理（改方向）"],
        },
    },
    {
        "keywords": ["矿业工程", "采矿工程", "矿物加工工程", "矿业工程类"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["physics_high", "chemistry_high"],
            "learning_notes": "矿山地质、爆破技术、采矿方法、选矿工艺；现场实习为主。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "state_owned_enterprise"],
            "representative_exits": ["矿山国企央企", "有色金属集团", "煤炭集团", "设计院", "政府矿产资源部门"],
            "undergraduate_employability": "strong",
            "career_notes": "在资源型地区就业率高，行业受大宗商品周期影响。昆明理工大学等矿业特色院校认可度高。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong"],
            "postgraduate_dependency": "low",
            "school_dependency": "high",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["hot_name_weak_training"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "需关注所在院校矿业特色是否突出；非矿业特色院校竞争力较弱。",
        },
        "decision_notes": {
            "recommended_conditions": "家庭有矿业资源，接受矿山/野外工作环境，目标资源型国企。",
            "not_recommended_conditions": "排斥野外/矿山现场；无矿业背景且位于非矿业资源省份。",
            "alternatives": ["资源勘查工程", "地质工程", "冶金工程"],
        },
    },
    {
        "keywords": ["临床医学", "口腔医学", "麻醉学", "医学影像学"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["biology_high", "stress_high", "communication_high"],
            "learning_notes": "基础医学、临床各科、实习轮转；学制五年，规培后需考执照。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["hospital_clinical", "hospital_tech"],
            "representative_exits": ["医院临床医师（规培后）", "专科医院", "卫生机构"],
            "undergraduate_employability": "weak",
            "career_notes": "本科就业弱，通常需读研（专硕）或规培后方能稳定就业；培养周期长。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["postgraduate_dependency_high", "license_dependent", "long_investment"],
            "postgraduate_dependency": "high",
            "school_dependency": "medium",
            "city_dependency": "medium",
            "family_resource_dependency": "medium",
        },
        "risk_profile": {
            "risk_tags": ["medical_major_confusion"],
            "adjustment_regret_risk": "high",
            "risk_notes": "调剂进入医学类专业后悔风险极高；需家庭充分了解培养周期。",
        },
        "decision_notes": {
            "recommended_conditions": "明确志向从医，家庭可支持至少8年培养周期。",
            "not_recommended_conditions": "家庭要求本科即就业；不能接受高强度临床学习压力。",
            "alternatives": ["医学检验技术", "护理学（如接受）", "生物医学工程"],
        },
    },
    {
        "keywords": ["护理学", "护理类", "助产学"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["biology_high", "stress_high", "communication_high"],
            "learning_notes": "基础护理、临床专科护理、人际沟通；实习轮转时间长，需轮班。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["hospital_clinical", "hospital_tech"],
            "representative_exits": ["医院临床护理岗", "社区卫生院", "老年护理机构", "公共卫生"],
            "undergraduate_employability": "strong",
            "career_notes": "本科就业率高，但工作强度大，需值夜班；薪资与职称挂钩，晋升周期较长。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong", "license_dependent"],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["medical_major_confusion", "lifestyle_impact_high"],
            "adjustment_regret_risk": "high",
            "risk_notes": "调剂进入护理后悔风险极高；需确认考生接受临床轮班和护理工作环境；望名生义风险——'护理'不等于护士长或医疗管理，而是一线临床护理。",
        },
        "decision_notes": {
            "recommended_conditions": "明确接受临床护理工作，可接受三班倒和高强度环境，有从事医疗行业的意愿。",
            "not_recommended_conditions": "排斥血液/临床场景；家庭对护理有抵触；只是因为'好就业'被动调剂。",
            "alternatives": ["医学检验技术", "卫生检验与检疫", "健康服务与管理"],
        },
    },
    {
        "keywords": ["材料科学与工程", "材料类", "功能材料", "新能源材料与器件", "高分子材料", "复合材料"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["chemistry_high", "physics_high"],
            "learning_notes": "材料力学、材料热处理、金属/高分子/陶瓷材料；实验工作量较大。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "state_owned_enterprise"],
            "representative_exits": ["新能源电池材料企业", "冶金钢铁央企", "航空航天材料单位", "研究院所", "半导体材料企业"],
            "undergraduate_employability": "medium",
            "career_notes": "本科就业路径窄，以研究院/国企技术岗为主；新能源方向近年需求回升。读研比例较高。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["postgraduate_value_high", "school_dependency_medium"],
            "postgraduate_dependency": "medium",
            "school_dependency": "medium",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution", "employment_cycle_risk"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "材料就业面相对窄，普通院校本科竞争力偏弱；行业与制造业景气度关联度高。",
        },
        "decision_notes": {
            "recommended_conditions": "接受实验室/工厂工作环境，目标新能源/钢铁/航空国企，可支持读研。",
            "not_recommended_conditions": "只想本科就业且排斥制造业；排斥化学和实验类课程。",
            "alternatives": ["化学工程与工艺", "电气工程及其自动化", "机械工程"],
        },
    },
    {
        "keywords": ["法学"],
        "discipline_gate": "文史",
        "study_profile": {
            "ability_tags": ["expression_high", "communication_high", "stress_high"],
            "learning_notes": "民法、刑法、宪法行政法、诉讼法；论述写作和逻辑要求高。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["public_sector", "enterprise_tech"],
            "representative_exits": ["律所/法院/检察院", "政府法制岗", "企业法务", "考公（政法系统）"],
            "undergraduate_employability": "medium",
            "career_notes": "学校平台依赖强；普通院校法学本科就业竞争激烈，建议结合考公或读研规划。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["school_dependency_high", "license_dependent", "postgraduate_value_high"],
            "postgraduate_dependency": "medium",
            "school_dependency": "high",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution"],
            "adjustment_regret_risk": "high",
            "risk_notes": "非法学志向者调剂进入后认同度低；学校层级影响大。",
        },
        "decision_notes": {
            "recommended_conditions": "明确考法律职业资格，或目标政法考公，表达和逻辑能力强。",
            "not_recommended_conditions": "无明确法律从业意愿；排斥背诵和写作。",
            "alternatives": ["行政管理", "公共事业管理", "工商管理"],
        },
    },
]


def _find_kb_entry(major_name: str, major_category: str = "") -> dict[str, Any] | None:
    """Find the best-matching knowledge-base entry for a given major name/category."""
    search = (major_name + " " + major_category).strip()
    for entry in _MAJOR_KB:
        if any(kw in search for kw in entry["keywords"]):
            return entry
    # partial match on first keyword
    for entry in _MAJOR_KB:
        for kw in entry["keywords"]:
            if any(token in search for token in kw.split()):
                return entry
    return None


def _candidate_fit_score(candidate: dict[str, Any] | None, kb: dict[str, Any]) -> tuple[float, str]:
    if not candidate:
        return 5.0, "未提供考生画像，使用基准分"

    score = 5.0
    notes: list[str] = []
    fc = candidate.get("family_constraints") or {}
    goals = [str(g) for g in (candidate.get("career_goals") or [])]
    exit_tags: list[str] = kb.get("career_profile", {}).get("exit_tags") or []
    dep = kb.get("dependency_profile") or {}

    # Employment goal match
    if fc.get("must_undergraduate_employment"):
        ue = kb.get("career_profile", {}).get("undergraduate_employability")
        if ue == "strong":
            score = min(10.0, score + 2.0)
            notes.append("本科就业强，符合家庭要求")
        elif ue == "weak":
            score = max(0.0, score - 3.0)
            notes.append("本科就业弱，不符合家庭要求")

    # Postgraduate dependency vs family
    if not fc.get("can_support_postgraduate") and dep.get("postgraduate_dependency") == "high":
        score = max(0.0, score - 3.0)
        notes.append("专业强读研依赖，家庭不支持读研")

    # Career goal match
    if "电网" in goals and "power_grid" in exit_tags:
        score = min(10.0, score + 2.0)
        notes.append("出口方向覆盖电网目标")
    if any("国企" in g for g in goals) and "state_owned_enterprise" in exit_tags:
        score = min(10.0, score + 1.0)
        notes.append("出口方向覆盖国企目标")
    if any("考公" in g for g in goals) and "public_sector" in exit_tags:
        score = min(10.0, score + 1.0)
        notes.append("出口方向覆盖考公考编")

    # Adjustment regret risk vs absolute_rejected_majors
    absolutely_rejected = candidate.get("absolutely_rejected_majors") or []
    kb_kws = kb.get("keywords") or []
    if any(any(rkw in kw for kw in kb_kws) for rkw in absolutely_rejected):
        score = max(0.0, score - 4.0)
        notes.append("专业类型在考生绝对排斥列表中")

    note = "；".join(notes) if notes else "与考生目标基本匹配"
    return score, note


def analyze_major(
    major_name: str,
    major_category: str = "",
    major_code: str = "",
    candidate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Produce a MajorExitProfile for a given major.

    Falls back to a low-confidence skeleton when the major is not in the
    built-in knowledge base.
    """
    kb = _find_kb_entry(major_name, major_category)

    gaps: list[str] = []
    if kb is None:
        gaps.append(f"专业 '{major_name}' 不在内置知识库中，无法生成确定性出口画像。")
        profile: dict[str, Any] = {
            "major_name": major_name,
            "major_category": major_category or "",
            "major_code": major_code or "",
            "study_profile": {"ability_tags": [], "learning_notes": "（知识库未覆盖）"},
            "career_profile": {
                "exit_tags": [],
                "representative_exits": [],
                "undergraduate_employability": "unclear",
                "career_notes": "（知识库未覆盖，需人工补充）",
            },
            "dependency_profile": {
                "education_dependency_tags": [],
                "postgraduate_dependency": "unclear",
                "school_dependency": "unclear",
                "city_dependency": "unclear",
                "family_resource_dependency": "unclear",
            },
            "fit_profile": {
                "recommended_for": [],
                "not_recommended_for": [],
                "candidate_fit_notes": "知识库未覆盖，无法生成确定性适配判断。",
            },
            "risk_profile": {
                "risk_tags": [],
                "adjustment_regret_risk": "unclear",
                "risk_notes": "（知识库未覆盖）",
            },
            "decision_notes": {
                "recommended_conditions": "",
                "not_recommended_conditions": "",
                "alternatives": [],
            },
            "evidence": {"source_ids": [], "rule_based": True, "gaps": gaps},
        }
        return profile

    fit_score_val, fit_note = _candidate_fit_score(candidate, kb)

    profile = {
        "major_name": major_name,
        "major_category": major_category or major_name,
        "major_code": major_code or "",
        "discipline_gate": kb.get("discipline_gate", "理工"),
        "study_profile": dict(kb.get("study_profile") or {}),
        "career_profile": dict(kb.get("career_profile") or {}),
        "dependency_profile": dict(kb.get("dependency_profile") or {}),
        "fit_profile": {
            "recommended_for": kb.get("decision_notes", {}).get("recommended_conditions", "").split("；") if candidate else [],
            "not_recommended_for": kb.get("decision_notes", {}).get("not_recommended_conditions", "").split("；") if candidate else [],
            "candidate_fit_score": round(fit_score_val, 1) if candidate else None,
            "candidate_fit_notes": fit_note if candidate else "未提供考生画像",
        },
        "risk_profile": dict(kb.get("risk_profile") or {}),
        "decision_notes": dict(kb.get("decision_notes") or {}),
        "evidence": {
            "source_ids": [],
            "rule_based": True,
            "gaps": gaps,
        },
    }
    # Clean up None candidate_fit_score
    if profile["fit_profile"]["candidate_fit_score"] is None:
        del profile["fit_profile"]["candidate_fit_score"]

    schema_errors = validate_schema(profile, "major_exit_profile")
    if schema_errors:
        profile["schema_errors"] = schema_errors
    return profile


def analyze_units(
    units: list[dict[str, Any]],
    candidate: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Analyze all unique major names/categories across a list of admission units."""
    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    for unit in units:
        majors_in_unit = unit.get("majors") or []
        if not majors_in_unit and unit.get("major_name"):
            majors_in_unit = [{"major_name": unit["major_name"], "major_category": unit.get("major_category", "")}]
        for major_entry in majors_in_unit:
            if isinstance(major_entry, dict):
                name = str(major_entry.get("major_name") or "")
                category = str(major_entry.get("major_category") or "")
                code = str(major_entry.get("major_code") or "")
            else:
                name, category, code = str(major_entry), "", ""
            key = f"{name}::{category}"
            if key in seen or not name:
                continue
            seen.add(key)
            results.append(analyze_major(name, category, code, candidate))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Rule-based major exit analysis.")
    parser.add_argument("--major", help="Single major name to analyze.")
    parser.add_argument("--major-category", default="", help="Major category (optional).")
    parser.add_argument("--input", help="Case JSON with admission_units (analyzes all majors in units).")
    parser.add_argument("--candidate", help="Candidate profile JSON for fit scoring (used with --major).")
    parser.add_argument("--output", help="Optional output JSON path.")
    args = parser.parse_args()

    if args.major:
        candidate: dict[str, Any] | None = None
        if args.candidate:
            cand_payload = load_data(args.candidate)
            candidate = cand_payload.get("candidate_profile") or cand_payload
        result = analyze_major(args.major, args.major_category, candidate=candidate)
    elif args.input:
        payload = load_data(args.input)
        candidate = payload.get("candidate_profile")
        from .common import list_from_payload
        units = list_from_payload(payload, "admission_units")
        result = {"results": analyze_units(units, candidate)}
    else:
        parser.error("Provide --major or --input.")
        return 2

    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
