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

from .common import ROOT, list_from_payload, load_data, validate_schema, write_json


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
        "keywords": ["护理学", "护理类", "助产学", "护理", "助产"],  # covers 专科"护理"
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
    # ── 专科层次补充条目 ──────────────────────────────────────────────────────────
    {
        "keywords": [
            "医学检验技术", "医学影像技术", "口腔医学技术", "眼视光技术",
            "卫生检验与检疫", "医疗设备应用技术", "医学美容技术",
        ],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["biology_high", "chemistry_high"],
            "learning_notes": "医学基础+技术方向课程；临床实习轮转，取执照后方能上岗独立操作。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["hospital_tech", "hospital_clinical"],
            "representative_exits": ["医院检验科/放射科/口腔科", "社区卫生中心", "第三方检测机构", "医疗器械企业"],
            "undergraduate_employability": "strong",
            "career_notes": "专科即可入职，医院岗位竞争以公立医院为主；取执照后晋升空间稳定，薪资与职称挂钩。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong", "license_dependent"],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["medical_major_confusion"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "需确认考生接受医院技术岗（检验/影像/口腔），区别于临床医师路径。",
        },
        "decision_notes": {
            "recommended_conditions": "目标医院技术岗，接受轮班，不排斥血液/放射/口腔场景，家庭要求快速就业。",
            "not_recommended_conditions": "排斥医疗场景；只想做临床医生（需选临床医学5年制）。",
            "alternatives": ["护理", "健康服务与管理", "预防医学"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.15,
            "transfer_difficulty": "hard",
            "top_bachelor_targets": ["医学检验技术（本科）", "护理学", "生物医学工程"],
            "transfer_pathway_notes": "医学类专升本名额少、竞争激烈；升本后仍需重新备考相关执业资格证。",
        },
    },
    {
        "keywords": [
            "药学", "中药学", "药品生产技术", "药品质量与安全", "中药制药技术", "药物制剂技术",
        ],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["chemistry_high", "biology_high"],
            "learning_notes": "药理学、药物分析、药剂学；实验和GMP实习为主。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["hospital_tech", "manufacturing_tech"],
            "representative_exits": ["医院药剂科", "药店/连锁药房", "制药企业质检岗", "医药代表（不推荐）"],
            "undergraduate_employability": "medium",
            "career_notes": "专科就业面广但薪资中等；医院药剂岗位竞争激烈，药房和制药企业是主要去向；执业药师证含金量高。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["license_dependent"],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "专科药学出口稳定，执业药师备考可显著提升竞争力。",
        },
        "decision_notes": {
            "recommended_conditions": "目标医院药剂科或医药行业，接受化学实验，家庭要求稳定就业。",
            "not_recommended_conditions": "排斥化学实验；期望薪资较高且不愿备考执业药师。",
            "alternatives": ["医学检验技术", "中药学", "健康服务与管理"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.20,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["药学", "中药学", "药物制剂"],
            "transfer_pathway_notes": "执业药师证比专升本对职业发展更重要；升本主要针对有晋升管理岗意向的考生。",
        },
    },
    {
        "keywords": [
            "康复治疗技术", "康复", "运动康复", "听力与言语康复技术",
            "中医康复技术", "针灸推拿", "推拿",
        ],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["biology_high", "communication_high"],
            "learning_notes": "基础医学、康复评定、运动治疗、作业治疗；大量临床实习。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["hospital_tech", "hospital_clinical"],
            "representative_exits": ["医院康复科", "康复诊所", "养老机构", "体育运动队", "社区卫生中心"],
            "undergraduate_employability": "strong",
            "career_notes": "需求随老龄化增长，就业率高；薪资与技能证书挂钩，持证后发展空间稳定。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong", "license_dependent"],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "行业需求上升，专科即可就业，调剂接受度较好。",
        },
        "decision_notes": {
            "recommended_conditions": "接受与患者长期互动，有体力，目标医疗/养老/康复机构。",
            "not_recommended_conditions": "排斥临床体力工作；只接受坐班办公室环境。",
            "alternatives": ["护理", "医学检验技术", "健康服务与管理"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.20,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["康复治疗学", "运动康复", "作业治疗"],
            "transfer_pathway_notes": "老龄化推动康复本科需求上升，升本后职业发展空间明显扩大。",
        },
    },
    {
        "keywords": [
            "发电厂及电力系统", "供用电技术", "电力系统自动化", "电力系统继电保护",
            "输配电工程技术", "新能源装备技术", "水电站机电设备与自动化", "电气自动化技术",
        ],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["physics_high", "math_high"],
            "learning_notes": "电路基础、电力系统运行、继电保护、变配电运维；大量现场实习。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["power_grid", "state_owned_enterprise", "manufacturing_tech"],
            "representative_exits": [
                "国家电网/南方电网运维班组", "发电集团运行岗", "水电站/变电站运维",
                "新能源发电场运维", "供电局",
            ],
            "undergraduate_employability": "strong",
            "career_notes": "专科就业率极高，国家电网/南方电网大量招收专科运维人员；岗位稳定，薪资与工龄挂钩，适合长期留守。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong"],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "工作岗位多在站所/现场，需接受值班轮班和野外驻守环境。",
        },
        "decision_notes": {
            "recommended_conditions": "目标电网运维岗，接受现场/变电站/夜班环境，稳定优先。",
            "not_recommended_conditions": "排斥野外现场；只接受城市坐班；对轮班有强排斥。",
            "alternatives": ["电气自动化技术", "机电一体化技术", "新能源装备技术"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.30,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["电气工程及其自动化", "能源与动力工程", "电力工程与管理"],
            "transfer_pathway_notes": "电力类对口本科名额相对充足；升本后可进入设计院或管理岗，但一线运维无需本科学历。",
        },
    },
    {
        "keywords": [
            "数控技术", "机电一体化技术", "智能制造装备技术", "新能源汽车技术",
            "汽车检测与维修技术", "机械制造与自动化", "工业机器人技术",
        ],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["physics_high", "math_high"],
            "learning_notes": "机械制图、数控编程、PLC、机器人操作；大量车间实训。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "enterprise_tech"],
            "representative_exits": ["制造业技术岗（数控操机/编程）", "汽车4S店技师", "新能源车维修", "工业机器人调试", "自动化设备维护"],
            "undergraduate_employability": "strong",
            "career_notes": "专科即可入行，制造业需求量大；新能源汽车方向近年需求快速增长；薪资与技能等级和工厂层次相关。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["undergraduate_employment_strong"],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "需接受车间/工厂环境；技能证书（数控中级工/电工证）对就业有显著加分。",
        },
        "decision_notes": {
            "recommended_conditions": "接受工厂环境，动手能力强，目标制造业技术岗或汽车行业。",
            "not_recommended_conditions": "强排斥工厂/车间；只接受写字楼坐班工作。",
            "alternatives": ["电气自动化技术", "发电厂及电力系统", "工业机器人技术"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.25,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["机械设计制造及其自动化", "电气工程及其自动化", "车辆工程"],
            "transfer_pathway_notes": "各省制造业类升本名额充足；升本后可向工业设计/质量管理方向发展。",
        },
    },
    {
        "keywords": [
            "学前教育", "幼儿教育", "幼师",
        ],
        "discipline_gate": "文史",
        "study_profile": {
            "ability_tags": ["communication_high"],
            "learning_notes": "学前心理、儿童文学、音乐/美术/体育基础课；实习在幼儿园。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["public_sector", "enterprise_tech"],
            "representative_exits": ["公立幼儿园教师（考编）", "私立幼儿园", "早教机构", "儿童培训机构"],
            "undergraduate_employability": "strong",
            "career_notes": "需求量大但薪资分化大：公办编制较稳定，私立幼儿园流动性高；考编难度因城市而异。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["license_dependent"],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["lifestyle_impact_high"],
            "adjustment_regret_risk": "high",
            "risk_notes": "调剂进入需确认考生接受幼儿日常互动强度；薪资与公私立差异大。",
        },
        "decision_notes": {
            "recommended_conditions": "喜爱与幼儿互动，目标公立幼儿园编制，可接受考编竞争。",
            "not_recommended_conditions": "排斥儿童/嘈杂环境；对薪资期望较高且无编制意愿。",
            "alternatives": ["护理", "社区管理与服务", "健康服务与管理"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.30,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["学前教育（本科）", "小学教育", "教育学"],
            "transfer_pathway_notes": "师范类对口升本通道较顺畅，升本后可报考公办幼儿园编制竞争力明显提升。",
        },
    },
    {
        "keywords": [
            "计算机应用技术", "大数据技术", "软件技术", "云计算技术与应用",
            "移动应用开发", "网络技术", "信息安全技术应用", "人工智能技术应用",
        ],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["math_high", "programming_high"],
            "learning_notes": "编程语言、数据库、网络、云平台；以实训项目为主，与本科计算机深度理论要求有差异。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["internet_tech", "enterprise_tech"],
            "representative_exits": ["软件开发初级岗", "运维/测试", "数据采集/处理", "企业IT支持"],
            "undergraduate_employability": "medium",
            "career_notes": "专科计算机就业竞争激烈，需与本科生竞争；技能+项目经验比学历更重要；头部大厂难进，中小企业门槛较低。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["school_dependency_high"],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["hot_name_weak_training"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "专科IT就业质量与学校实训条件强相关；需确认学校有实质性项目实训资源。",
        },
        "decision_notes": {
            "recommended_conditions": "有编程兴趣，接受持续自学，目标中小软件企业或运维测试岗。",
            "not_recommended_conditions": "无编程兴趣；期望凭学历找到头部大厂岗位（专科竞争力不足）。",
            "alternatives": ["数控技术", "电气自动化技术", "工业机器人技术"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.35,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["计算机科学与技术", "软件工程", "大数据技术与应用"],
            "transfer_pathway_notes": "IT类升本名额多但竞争也相对激烈；升本后头部岗位竞争力显著提升，也可向产品/数据岗转型。",
        },
    },
    # ── 本科/专科兼顾条目 ─────────────────────────────────────────────────────
    {
        "keywords": [
            "会计学", "财务管理", "审计学", "财会类", "工商管理", "市场营销",
            "经济学", "金融学", "国际经济与贸易", "经济类", "会计", "财务",
        ],
        "discipline_gate": "文史",
        "study_profile": {
            "ability_tags": ["expression_high", "math_high"],
            "learning_notes": "财务会计、税法、审计、成本管理；证书强依赖（CPA/CFA/注册税务师）。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["public_sector", "enterprise_tech", "state_owned_enterprise"],
            "representative_exits": ["会计师事务所", "银行/证券/保险", "企业财务岗", "考公（审计/税务类）"],
            "undergraduate_employability": "medium",
            "career_notes": "本科就业中等，证书含金量高于学历；普通院校需CPA等证书提升竞争力；考公税务/审计方向稳定。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["license_dependent"],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "财经类出口清晰，调剂接受度高；需提前规划证书考取路径。",
        },
        "decision_notes": {
            "recommended_conditions": "目标银行/企业财务/考公税务岗，有CPA/CFA学习意愿，数字逻辑较强。",
            "not_recommended_conditions": "排斥数字和账务工作；期望互联网/技术方向高薪。",
            "alternatives": ["法学", "行政管理", "数据科学与大数据技术"],
        },
    },
    {
        "keywords": [
            "旅游管理", "酒店管理", "会展经济与管理", "烹饪与营养教育",
            "旅游类", "酒店服务与管理", "餐旅管理", "导游",
        ],
        "discipline_gate": "文史",
        "study_profile": {
            "ability_tags": ["communication_high", "expression_high"],
            "learning_notes": "旅游学、前厅管理、餐饮运营、旅行社实务；实习以酒店/景区驻场为主。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["enterprise_tech"],
            "representative_exits": ["酒店连锁（前台/管理培训生）", "旅行社/景区", "会展公司", "航空服务（空乘备考）"],
            "undergraduate_employability": "medium",
            "career_notes": "就业率不低但薪资偏低且提升慢；高星级酒店管培生路径有发展空间；行业受季节和突发事件影响大。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["lifestyle_impact_high"],
            "adjustment_regret_risk": "high",
            "risk_notes": "调剂进入旅游/酒店后悔率高；学生对行业现实（轮班/低初薪）了解不足时落差大。",
        },
        "decision_notes": {
            "recommended_conditions": "真实喜爱服务/接待工作，可接受节假日排班，目标高星级酒店管培或旅游规划。",
            "not_recommended_conditions": "排斥服务性工作/轮班；期望高薪或坐班；被动填报。",
            "alternatives": ["工商管理", "物流管理", "市场营销"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.22,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["旅游管理", "酒店管理（本科）", "会展经济与管理"],
            "transfer_pathway_notes": "专升本后可进入本科旅游管理继续深造；升本对进入星级酒店管理岗有一定帮助。",
        },
    },
    {
        "keywords": [
            "建筑学", "城乡规划", "风景园林", "建筑类", "室内设计",
            "环境设计", "建筑装饰技术",
        ],
        "discipline_gate": "综合",
        "study_profile": {
            "ability_tags": ["math_high", "expression_high"],
            "learning_notes": "建筑设计、结构概论、城市规划、制图；建筑学5年制，含大量手绘和模型制作。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "state_owned_enterprise", "public_sector"],
            "representative_exits": ["设计院/建筑事务所", "建筑施工企业（技术/管理）", "政府城乡规划局", "房地产开发"],
            "undergraduate_employability": "medium",
            "career_notes": "建筑学5年制本科可考注册建筑师，就业面广；建筑施工市场周期性明显，设计院竞争激烈。建筑装饰技术（专科）偏施工技术岗。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["license_dependent", "long_investment"],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "建筑学5年制学制长；建筑行业市场下行需向设计/规划方向转型；专科建筑装饰技术以施工现场为主。",
        },
        "decision_notes": {
            "recommended_conditions": "有空间/设计热情，可接受5年学制（建筑学），或目标施工技术岗（专科）。",
            "not_recommended_conditions": "排斥手绘/设计工作；只想快速就业；家庭期望短期高薪。",
            "alternatives": ["土木工程", "工程管理", "艺术设计"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.25,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["建筑学", "土木工程", "工程管理"],
            "transfer_pathway_notes": "建筑装饰/室内设计专科升本可进入本科土木/建筑/工程管理；升本后考注册类证书竞争力提升。",
        },
    },
    {
        "keywords": [
            "文秘", "行政管理", "办公自动化", "秘书学", "档案管理",
        ],
        "discipline_gate": "文史",
        "study_profile": {
            "ability_tags": ["expression_high", "communication_high"],
            "learning_notes": "应用写作、公务文书、办公软件、档案管理；实习以企事业单位行政岗为主。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["public_sector"],
            "representative_exits": ["企业行政助理/秘书", "政府机关辅助岗位（考编）", "文字宣传岗", "档案员"],
            "undergraduate_employability": "medium",
            "career_notes": "专科即可就业；考编（事业单位行政方向）是主要出路；企业行政岗竞争激烈，薪资增长慢。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "medium",
            "risk_notes": "出口广但专业深度有限；本科段行政管理竞争力优于专科；考编是核心路径。",
        },
        "decision_notes": {
            "recommended_conditions": "目标政府/事业单位行政辅助岗或考编，写作表达能力较好。",
            "not_recommended_conditions": "期望高薪技术/互联网岗位；排斥文字和事务性工作。",
            "alternatives": ["汉语言文学", "公共管理", "法学"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.28,
            "transfer_difficulty": "easy",
            "top_bachelor_targets": ["行政管理", "公共管理", "汉语言文学"],
            "transfer_pathway_notes": "文秘/行政管理专科升本通道顺畅，竞争相对温和；升本后考编竞争力明显提升。",
        },
    },
    {
        "keywords": [
            "数字媒体艺术设计", "视觉传达设计", "环境艺术设计", "广告设计与制作", "动漫设计",
            "艺术设计", "平面设计", "UI设计",
        ],
        "discipline_gate": "综合",
        "study_profile": {
            "ability_tags": ["expression_high", "communication_high"],
            "learning_notes": "设计原理、软件工具（PS/AI/C4D）、排版、品牌视觉；作品集积累是核心。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["enterprise_tech", "internet_tech"],
            "representative_exits": ["设计公司（平面/UI/空间）", "品牌部门", "自媒体/内容创作", "广告/传媒公司"],
            "undergraduate_employability": "medium",
            "career_notes": "就业竞争激烈，个人作品集比学历更重要；高水平作品集可弥补院校层级劣势；薪资差距大，高手高薪。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["hot_name_weak_training"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "艺术设计类就业高度依赖个人创作能力，学校软件条件不足会影响成长；行业与经济景气关联度高。",
        },
        "decision_notes": {
            "recommended_conditions": "有创作热情，主动积累设计作品，接受自由职业或平台接单路径。",
            "not_recommended_conditions": "无创作兴趣；期望稳定坐班；无法自主学习行业软件工具。",
            "alternatives": ["计算机应用技术", "市场营销", "动漫设计"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.25,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["视觉传达设计", "数字媒体艺术", "工业设计"],
            "transfer_pathway_notes": "艺术类升本通常需参加省级联考+学校专业测试；作品集质量对录取影响大。",
        },
    },
    {
        "keywords": [
            "现代农业技术", "园艺技术", "畜牧兽医", "动物防疫与检疫", "农业经济管理",
            "植物保护", "作物生产技术", "农业类",
        ],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["biology_high", "chemistry_high"],
            "learning_notes": "农学基础、植保/园艺/畜牧技术、农业机械；实习以农业基地/农场为主。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["state_owned_enterprise", "public_sector"],
            "representative_exits": ["农技推广站（编制）", "农业龙头企业", "乡村振兴类基层岗位", "海关/农产品检疫"],
            "undergraduate_employability": "medium",
            "career_notes": "就业面广但薪资偏低；基层农技推广岗位有编制，家庭有农业背景者优势更明显；乡村振兴政策支撑需求。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "low",
            "city_dependency": "low",
            "family_resource_dependency": "medium",
        },
        "risk_profile": {
            "risk_tags": ["lifestyle_impact_high"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "工作以农村/农场为主，城市就业路径有限；有农业背景的家庭接受度更高。",
        },
        "decision_notes": {
            "recommended_conditions": "家庭有农业背景，目标基层农技推广/农业企业/考编，接受农村工作环境。",
            "not_recommended_conditions": "排斥农村/田间工作；只接受城市坐班；对农业无兴趣。",
            "alternatives": ["食品科学与工程", "生物技术", "资源与环境"],
        },
        "vocational_pathway_info": {
            "is_vocational_major": True,
            "transfer_rate_estimate": 0.20,
            "transfer_difficulty": "medium",
            "top_bachelor_targets": ["农学", "园艺", "动物医学", "农业资源与环境"],
            "transfer_pathway_notes": "农业类升本各省名额有限；升本后可考研进入涉农政府部门或科研机构；乡村振兴政策下需求稳定。",
        },
    },
    # ── 文史/综合类补充 ────────────────────────────────────────────────────────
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
    {
        "keywords": ["食品科学与工程", "食品质量与安全", "食品科学"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["chemistry_high", "biology_high"],
            "learning_notes": "食品化学、微生物学、食品工艺学、食品分析检测；实验和工厂实习为主。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "public_sector"],
            "representative_exits": ["食品企业质检/研发", "市场监督管理部门", "第三方检测机构", "卫生检疫"],
            "undergraduate_employability": "medium",
            "career_notes": "本科就业中等，食品/质检行业需求稳定；考公市场监管岗位可报。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "食品行业需求基本稳定，但高端研发岗位较少。",
        },
        "decision_notes": {
            "recommended_conditions": "目标食品行业质检/研发/考公市场监管方向，接受工厂/实验室环境。",
            "not_recommended_conditions": "期望互联网/IT行业高薪；排斥实验室和工厂环境。",
            "alternatives": ["化学工程与工艺", "生物工程", "药学"],
        },
    },
    {
        "keywords": ["教育技术学", "教育技术"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["programming_high", "communication_high"],
            "learning_notes": "教育学基础、多媒体技术、教学设计、编程基础；偏教育+IT交叉。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["public_sector", "enterprise_tech"],
            "representative_exits": ["中小学信息技术教师", "教育科技企业", "在线教育平台", "企业培训部门"],
            "undergraduate_employability": "weak",
            "career_notes": "本科就业弱，需读研或主动转向IT方向提升竞争力；师范院校路径略优。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["postgraduate_value_high"],
            "postgraduate_dependency": "medium",
            "school_dependency": "medium",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "非师范院校雇主认可度低；需主动积累IT技能弥补专业定位模糊。",
        },
        "decision_notes": {
            "recommended_conditions": "接受教育行业，同时有编程兴趣，目标教育技术产品开发或教师。",
            "not_recommended_conditions": "非师范院校且无编程兴趣；期望本科即高薪就业。",
            "alternatives": ["计算机科学与技术", "软件工程", "信息管理与信息系统"],
        },
    },
    {
        "keywords": ["测绘工程", "测绘类", "遥感"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["math_high", "physics_high"],
            "learning_notes": "测量学、GPS/GIS、遥感、工程制图；大量外业实习。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "state_owned_enterprise", "public_sector"],
            "representative_exits": ["测绘院/勘测设计院", "自然资源局", "基建国企", "GIS/遥感企业"],
            "undergraduate_employability": "medium",
            "career_notes": "本科就业中等，基建/测绘院为主要去向；外业工作比重大，工作环境较艰苦。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["lifestyle_impact_high"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "外业（野外测量）占比较高，需确认考生接受户外工作环境；测绘院编制竞争大。",
        },
        "decision_notes": {
            "recommended_conditions": "接受野外测量/户外工作，目标测绘院/基建国企/自然资源部门。",
            "not_recommended_conditions": "只接受室坐班；体力较差或排斥户外工作。",
            "alternatives": ["土木工程", "地理信息科学", "工程管理"],
        },
    },
    {
        "keywords": ["汉语言文学", "中文"],
        "discipline_gate": "文史",
        "study_profile": {
            "ability_tags": ["expression_high", "communication_high"],
            "learning_notes": "古代文学、现代汉语、写作、文学理论；阅读和写作量大。",
            "lab_required": False,
            "internship_required": False,
        },
        "career_profile": {
            "exit_tags": ["public_sector"],
            "representative_exits": ["考公（文秘/宣传岗）", "中小学语文教师", "新闻媒体/编辑", "企业文化宣传"],
            "undergraduate_employability": "medium",
            "career_notes": "考公/教师/文秘为主要出路；考研中等依赖；万金油专业但竞争大。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "medium",
            "school_dependency": "medium",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "就业面广但深度有限；普通院校竞争力弱，需结合考公或教师资格证规划。",
        },
        "decision_notes": {
            "recommended_conditions": "明确考公/教师/文秘方向，写作和表达能力较好。",
            "not_recommended_conditions": "期望高薪技术岗；阅读和写作能力弱。",
            "alternatives": ["新闻学", "法学", "行政管理"],
        },
    },
    {
        "keywords": ["公共管理", "公共事业管理", "行政管理"],
        "discipline_gate": "文史",
        "study_profile": {
            "ability_tags": ["expression_high", "communication_high"],
            "learning_notes": "管理学基础、公共政策、行政法、人力资源管理；理论为主。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["public_sector"],
            "representative_exits": ["考公考编", "政府/事业单位文职", "社区管理", "企业行政/HR"],
            "undergraduate_employability": "weak",
            "career_notes": "考公导向专业，本科就业弱；非考公路径企业竞争力有限。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["postgraduate_value_high"],
            "postgraduate_dependency": "medium",
            "school_dependency": "high",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution"],
            "adjustment_regret_risk": "high",
            "risk_notes": "非985/211平台就业竞争力弱；如果不考公，职业路径模糊。",
        },
        "decision_notes": {
            "recommended_conditions": "明确考公考编目标，学校平台较高，接受体制内文职工作。",
            "not_recommended_conditions": "不想考公考编；学校层级低；期望企业高薪。",
            "alternatives": ["法学", "汉语言文学", "工商管理"],
        },
    },
    {
        "keywords": ["思想政治教育", "思政"],
        "discipline_gate": "文史",
        "study_profile": {
            "ability_tags": ["expression_high", "communication_high"],
            "learning_notes": "马克思主义理论、政治学、教育学、伦理学；理论和写作为主。",
            "lab_required": False,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["public_sector"],
            "representative_exits": ["中小学政治教师", "考公（党政/宣传岗）", "高校辅导员", "党校"],
            "undergraduate_employability": "medium",
            "career_notes": "教师/考公/辅导员为三大出口；就业中等，政策导向下需求稳定。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "medium",
            "school_dependency": "medium",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "medium",
            "risk_notes": "出口较为明确但选择面窄；非师范院校需主动争取教师资格证。",
        },
        "decision_notes": {
            "recommended_conditions": "目标中小学政治教师/考公/辅导员，接受体制内工作环境。",
            "not_recommended_conditions": "排斥体制内工作；期望企业高薪；对政治理论无兴趣。",
            "alternatives": ["行政管理", "汉语言文学", "法学"],
        },
    },
    {
        "keywords": ["电子信息工程", "电子信息类"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["math_high", "physics_high"],
            "learning_notes": "电路分析、信号处理、嵌入式系统、通信原理；实验和项目开发为主。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "enterprise_tech"],
            "representative_exits": ["电子制造企业（华为/中兴/大疆）", "通信运营商", "嵌入式/硬件工程师", "集成电路设计公司"],
            "undergraduate_employability": "strong",
            "career_notes": "本科就业强，电子/通信/芯片等行业需求旺盛；211以上平台优质岗位更多。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "行业需求大，电子/通信/芯片/物联网多方向。",
        },
        "decision_notes": {
            "recommended_conditions": "数理基础好，对电子硬件、嵌入式开发、通信系统感兴趣。",
            "not_recommended_conditions": "排斥硬件和电路实验；仅对纯软件开发感兴趣。",
            "alternatives": ["通信工程", "自动化", "计算机科学与技术"],
        },
    },
    {
        "keywords": ["通信工程", "通信类"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["math_high", "physics_high"],
            "learning_notes": "信号与系统、通信原理、电磁场、网络技术；理论和实验并重。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "enterprise_tech", "state_owned_enterprise"],
            "representative_exits": ["通信设备商（华为/中兴/爱立信）", "三大运营商", "互联网公司网络工程岗", "军工/研究所通信岗"],
            "undergraduate_employability": "strong",
            "career_notes": "本科就业强，通信行业是国家级基础设施行业，需求稳定。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": [],
            "adjustment_regret_risk": "low",
            "risk_notes": "行业周期性较弱，5G/6G持续投入；但需关注就业城市分布（集中在深圳/北京/南京/成都）。",
        },
        "decision_notes": {
            "recommended_conditions": "数理基础好，对通信技术/网络架构感兴趣，能接受硬件课程。",
            "not_recommended_conditions": "排斥硬件和电磁场课程；期望纯软件开发职业。",
            "alternatives": ["电子信息工程", "计算机科学与技术", "自动化"],
        },
    },
    {
        "keywords": ["化学", "化学类"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["chemistry_high", "math_high"],
            "learning_notes": "无机化学、有机化学、分析化学、物理化学；大量实验课程。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["public_sector"],
            "representative_exits": ["中学化学教师", "化工企业检测/研发", "环境监测站", "质监/药监部门"],
            "undergraduate_employability": "weak",
            "career_notes": "本科就业弱，主要出路为教师或化工企业基础岗；读研后研发/药企方向提升明显。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["postgraduate_value_high"],
            "postgraduate_dependency": "high",
            "school_dependency": "high",
            "city_dependency": "medium",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "纯化学专业不读研就业面窄；实验室安全风险需注意。",
        },
        "decision_notes": {
            "recommended_conditions": "计划读研读博、目标科研/教师/化工研发，对化学有强烈兴趣。",
            "not_recommended_conditions": "必须本科就业且期望高薪；排斥实验室和化学试剂。",
            "alternatives": ["化学工程与工艺", "药学", "材料科学与工程"],
        },
    },
    {
        "keywords": ["化学工程与工艺", "化学工程", "化工与制药类"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["chemistry_high", "math_high"],
            "learning_notes": "化工原理、反应工程、分离过程、化工设计；实验+工厂实习。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "state_owned_enterprise"],
            "representative_exits": ["石化/炼化央企", "新能源材料企业", "医药化工", "环保工程公司"],
            "undergraduate_employability": "medium",
            "career_notes": "本科就业中等，石化/材料/医药等行业需求大；工厂环境为主。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "medium",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["lifestyle_impact_high"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "工厂/化工厂工作环境较艰苦，城市多偏远；需接受倒班。",
        },
        "decision_notes": {
            "recommended_conditions": "接受工厂/化工园区工作环境，目标石化/材料/制药央企。",
            "not_recommended_conditions": "排斥工厂和化工环境；期望互联网/IT高薪。",
            "alternatives": ["材料科学与工程", "药学", "环境工程"],
        },
    },
    {
        "keywords": ["数学与应用数学", "数学类"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["math_high", "programming_high"],
            "learning_notes": "数学分析、高等代数、概率论、数值计算；理论为主，部分编程。",
            "lab_required": False,
            "internship_required": False,
        },
        "career_profile": {
            "exit_tags": ["enterprise_tech", "public_sector"],
            "representative_exits": ["IT/金融/量化（转计算机/算法岗）", "中学数学教师", "政府/统计局", "继续深造读研读博"],
            "undergraduate_employability": "medium",
            "career_notes": "本科就业中等，需主动转计算机/金融/数据分析方向；纯数学岗极少。",
        },
        "dependency_profile": {
            "education_dependency_tags": ["postgraduate_value_high"],
            "postgraduate_dependency": "medium",
            "school_dependency": "high",
            "city_dependency": "high",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["ordinary_university_caution"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "无编程基础仅学数学就业受限；普通院校需主动辅修计算机。",
        },
        "decision_notes": {
            "recommended_conditions": "数理基础极好，计划读研转AI/金融/计算机方向，或目标中学教师。",
            "not_recommended_conditions": "只接受纯数学研究且不想读博；期望本科即高薪。",
            "alternatives": ["计算机科学与技术", "统计学", "信息与计算科学"],
        },
    },
    {
        "keywords": ["地质类", "地质工程", "资源勘查工程", "勘查"],
        "discipline_gate": "理工",
        "study_profile": {
            "ability_tags": ["physics_high", "chemistry_high"],
            "learning_notes": "矿物学、岩石学、构造地质、勘查技术；野外实习占比高。",
            "lab_required": True,
            "internship_required": True,
        },
        "career_profile": {
            "exit_tags": ["manufacturing_tech", "state_owned_enterprise"],
            "representative_exits": ["地质勘查院", "矿业央企", "自然资源部门", "工程勘察企业"],
            "undergraduate_employability": "medium",
            "career_notes": "本科就业中等偏弱，野外工作时间多；资源型地区和央企为主。",
        },
        "dependency_profile": {
            "education_dependency_tags": [],
            "postgraduate_dependency": "low",
            "school_dependency": "high",
            "city_dependency": "low",
            "family_resource_dependency": "low",
        },
        "risk_profile": {
            "risk_tags": ["lifestyle_impact_high"],
            "adjustment_regret_risk": "medium",
            "risk_notes": "野外作业占比高，工作环境艰苦；行业受资源周期影响。",
        },
        "decision_notes": {
            "recommended_conditions": "接受野外勘查工作环境，目标矿业/地勘国企或自然资源部门。",
            "not_recommended_conditions": "排斥野外和现场工作；期望城市坐班；体力较差。",
            "alternatives": ["采矿工程", "土木工程", "测绘工程"],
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

    # Pass through vocational_pathway_info from KB if present
    if kb.get("vocational_pathway_info"):
        profile["vocational_pathway_info"] = dict(kb["vocational_pathway_info"])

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
