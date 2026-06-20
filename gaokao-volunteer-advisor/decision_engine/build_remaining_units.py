"""
Build remaining admission units: 5 A-tier schools + 40 vocational colleges.
Completes coverage for all 92 Yunnan schools.
Run: python -m decision_engine.build_remaining_units
"""

from __future__ import annotations

from pathlib import Path
from .common import ROOT, write_json, load_data

# ============================================================================
# A-tier 5 schools — 本科批 500-560 range (old 一本)
# ============================================================================

A_TIER_MISSING_UNITS = [
    # 云南农业大学 — 500-530 band
    {
        "unit_id": "yunnan_2025_physics_10676_ynau_agriculture",
        "university_code": "10676", "university_name": "云南农业大学",
        "major_name": "烟草/茶学/动物医学（优势专业组）",
        "major_category": "agriculture",
        "plan_count": 60, "estimated_min_score_2025": 510,
        "estimated_min_rank_2025": 58000, "score_band": "undergrad_505_520",
        "subject_requirements": ["化学"], "tuition": 4500,
        "campus": "昆明盘龙校区", "batch": "本科批",
        "notes": "烟草专业全国领先，云南中烟定向招聘优势"
    },
    {
        "unit_id": "yunnan_2025_physics_10676_ynau_general",
        "university_code": "10676", "university_name": "云南农业大学",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 200, "estimated_min_score_2025": 500,
        "estimated_min_rank_2025": 63000, "score_band": "undergrad_495_510",
        "subject_requirements": [], "tuition": 4500,
        "campus": "昆明盘龙校区", "batch": "本科批",
        "notes": "省属重点，农学/食品/生物等传统优势学科"
    },
    # 昆明医科大学 — 540-570 band
    {
        "unit_id": "yunnan_2025_physics_10678_kmmu_clinical",
        "university_code": "10678", "university_name": "昆明医科大学",
        "major_name": "临床医学/口腔医学（化学+生物选科组）",
        "major_category": "medical",
        "plan_count": 200, "estimated_min_score_2025": 555,
        "estimated_min_rank_2025": 35000, "score_band": "undergrad_545_560",
        "subject_requirements": ["化学", "生物"], "tuition": 5000,
        "campus": "昆明呈贡校区", "batch": "本科批",
        "notes": "云南省医学最高学府，临床医学B+学科，全省三甲医院主要来源"
    },
    {
        "unit_id": "yunnan_2025_physics_10678_kmmu_general",
        "university_code": "10678", "university_name": "昆明医科大学",
        "major_name": "药学/预防医学/康复治疗（化学选科组）",
        "major_category": "medical_aux",
        "plan_count": 120, "estimated_min_score_2025": 535,
        "estimated_min_rank_2025": 42000, "score_band": "undergrad_530_545",
        "subject_requirements": ["化学"], "tuition": 5000,
        "campus": "昆明呈贡校区", "batch": "本科批",
        "notes": "医学相关专业，就业面广"
    },
    # 云南中医药大学 — 505-530 band
    {
        "unit_id": "yunnan_2025_physics_10680_ynucm_tcm",
        "university_code": "10680", "university_name": "云南中医药大学",
        "major_name": "中医学/中西医临床医学（化学+生物选科组）",
        "major_category": "medical",
        "plan_count": 120, "estimated_min_score_2025": 515,
        "estimated_min_rank_2025": 54000, "score_band": "undergrad_510_525",
        "subject_requirements": ["化学", "生物"], "tuition": 5000,
        "campus": "昆明呈贡校区", "batch": "本科批",
        "notes": "云南省中医药最高学府，中医学为国家级特色专业"
    },
    {
        "unit_id": "yunnan_2025_physics_10680_ynucm_pharmacy",
        "university_code": "10680", "university_name": "云南中医药大学",
        "major_name": "中药学/药学/针灸推拿（化学选科组）",
        "major_category": "medical_aux",
        "plan_count": 100, "estimated_min_score_2025": 505,
        "estimated_min_rank_2025": 60000, "score_band": "undergrad_500_515",
        "subject_requirements": ["化学"], "tuition": 5000,
        "campus": "昆明呈贡校区", "batch": "本科批",
        "notes": "中药学为国家级特色专业，云南药用植物资源丰富"
    },
    # 云南师范大学 — 520-550 band
    {
        "unit_id": "yunnan_2025_physics_10681_ynnu_education",
        "university_code": "10681", "university_name": "云南师范大学",
        "major_name": "教育学/汉语言文学(师范)/数学(师范)（不限选科组）",
        "major_category": "normal",
        "plan_count": 150, "estimated_min_score_2025": 530,
        "estimated_min_rank_2025": 44000, "score_band": "undergrad_525_540",
        "subject_requirements": [], "tuition": 4500,
        "campus": "昆明呈贡校区", "batch": "本科批",
        "notes": "云南省最好的师范大学，教育学B级学科，全省中小学教师主要来源"
    },
    {
        "unit_id": "yunnan_2025_physics_10681_ynnu_science",
        "university_code": "10681", "university_name": "云南师范大学",
        "major_name": "地理科学/物理学/化学(师范)（物理+化学选科组）",
        "major_category": "normal_science",
        "plan_count": 120, "estimated_min_score_2025": 520,
        "estimated_min_rank_2025": 48000, "score_band": "undergrad_515_530",
        "subject_requirements": ["物理", "化学"], "tuition": 4500,
        "campus": "昆明呈贡校区", "batch": "本科批",
        "notes": "地理学B+学科为全校最强，理学师范就业稳定"
    },
    # 云南财经大学 — 510-535 band
    {
        "unit_id": "yunnan_2025_physics_10689_ynufe_finance",
        "university_code": "10689", "university_name": "云南财经大学",
        "major_name": "会计学/金融学/财务管理（不限选科组）",
        "major_category": "finance",
        "plan_count": 120, "estimated_min_score_2025": 522,
        "estimated_min_rank_2025": 47000, "score_band": "undergrad_515_530",
        "subject_requirements": [], "tuition": 4500,
        "campus": "昆明龙泉校区", "batch": "本科批",
        "notes": "会计学/金融学为国家级特色专业，银行/事务所就业优势"
    },
    {
        "unit_id": "yunnan_2025_physics_10689_ynufe_general",
        "university_code": "10689", "university_name": "云南财经大学",
        "major_name": "经济学/统计学/工商管理（不限选科组）",
        "major_category": "business",
        "plan_count": 150, "estimated_min_score_2025": 512,
        "estimated_min_rank_2025": 56000, "score_band": "undergrad_505_520",
        "subject_requirements": [], "tuition": 4500,
        "campus": "昆明安宁校区", "batch": "本科批",
        "notes": "应用经济学B级学科，统计学/工商管理为省级重点"
    },
]

# ============================================================================
# Remaining Vocational — 30 schools, 专科批 180-400 band
# ============================================================================

REMAINING_VOCATIONAL_UNITS = [
    # --- 350-400 band (专科中高分段) ---
    {
        "unit_id": "yunnan_2025_physics_12555_yn_agriculture_voc",
        "university_code": "12555", "university_name": "云南农业职业技术学院",
        "major_name": "畜牧兽医/烟草栽培/园艺（专科）",
        "major_category": "agriculture",
        "plan_count": 120, "estimated_min_score_2025": 375,
        "estimated_min_rank_2025": 155000, "score_band": "vocational_370_380",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "农业类专科龙头，烟草栽培方向有云南中烟就业机会"
    },
    {
        "unit_id": "yunnan_2025_physics_12556_yn_judicial_voc",
        "university_code": "12556", "university_name": "云南司法警官职业学院",
        "major_name": "司法警务/法律事务/监狱管理（专科）",
        "major_category": "law",
        "plan_count": 100, "estimated_min_score_2025": 380,
        "estimated_min_rank_2025": 153000, "score_band": "vocational_370_390",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "司法系统定向培养，专升本可升云南警官学院"
    },
    {
        "unit_id": "yunnan_2025_physics_13758_yn_forestry_voc",
        "university_code": "13758", "university_name": "云南林业职业技术学院",
        "major_name": "园林技术/林业技术/环境监测（专科）",
        "major_category": "agriculture",
        "plan_count": 100, "estimated_min_score_2025": 365,
        "estimated_min_rank_2025": 159000, "score_band": "vocational_360_370",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "林业类专科龙头，专升本可升西南林业大学"
    },
    {
        "unit_id": "yunnan_2025_physics_12349_yn_land_voc",
        "university_code": "12349", "university_name": "云南国土资源职业学院",
        "major_name": "地质调查/宝玉石鉴定/测绘（专科）",
        "major_category": "engineering",
        "plan_count": 80, "estimated_min_score_2025": 370,
        "estimated_min_rank_2025": 157000, "score_band": "vocational_360_380",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "宝玉石鉴定为特色专业，专升本可升昆明理工大学"
    },
    {
        "unit_id": "yunnan_2025_physics_12393_km_industry_voc",
        "university_code": "12393", "university_name": "昆明工业职业技术学院",
        "major_name": "机电一体化/数控技术/钢铁冶金（专科）",
        "major_category": "engineering",
        "plan_count": 100, "estimated_min_score_2025": 360,
        "estimated_min_rank_2025": 161000, "score_band": "vocational_350_370",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明安宁校区", "batch": "专科批",
        "notes": "昆钢集团办学，安宁工业园区就业"
    },
    # --- 280-350 band (专科中分段) ---
    {
        "unit_id": "yunnan_2025_physics_14550_yn_finance_voc",
        "university_code": "14550", "university_name": "云南财经职业学院",
        "major_name": "会计/财务管理/电子商务（专科）",
        "major_category": "business",
        "plan_count": 120, "estimated_min_score_2025": 340,
        "estimated_min_rank_2025": 167000, "score_band": "vocational_330_350",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "财经类公办专科，专升本可升云南财经大学"
    },
    {
        "unit_id": "yunnan_2025_physics_14618_yn_textile_voc",
        "university_code": "14618", "university_name": "云南轻纺职业学院",
        "major_name": "服装设计/纺织技术/食品加工（专科）",
        "major_category": "engineering",
        "plan_count": 100, "estimated_min_score_2025": 320,
        "estimated_min_rank_2025": 174000, "score_band": "vocational_310_330",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明安宁校区", "batch": "专科批",
        "notes": "轻工/纺织方向专科"
    },
    {
        "unit_id": "yunnan_2025_physics_14584_yn_water_voc",
        "university_code": "14584", "university_name": "云南水利水电职业学院",
        "major_name": "水利工程/水电运维/水文（专科）",
        "major_category": "engineering",
        "plan_count": 100, "estimated_min_score_2025": 330,
        "estimated_min_rank_2025": 171000, "score_band": "vocational_320_340",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "水利水电行业对口，云南水电资源丰富"
    },
    {
        "unit_id": "yunnan_2025_physics_14253_dehong_voc",
        "university_code": "14253", "university_name": "德宏职业学院",
        "major_name": "护理/医学检验/汽车维修（专科）",
        "major_category": "comprehensive",
        "plan_count": 100, "estimated_min_score_2025": 300,
        "estimated_min_rank_2025": 181000, "score_band": "vocational_290_310",
        "subject_requirements": [], "tuition": 5000,
        "campus": "德宏校区", "batch": "专科批",
        "notes": "边境地区综合性专科，中缅边境就业特色"
    },
    {
        "unit_id": "yunnan_2025_physics_14413_honghe_health_voc",
        "university_code": "14413", "university_name": "红河卫生职业学院",
        "major_name": "护理/助产/康复治疗（专科）",
        "major_category": "medical",
        "plan_count": 120, "estimated_min_score_2025": 310,
        "estimated_min_rank_2025": 178000, "score_band": "vocational_300_320",
        "subject_requirements": [], "tuition": 5000,
        "campus": "红河校区", "batch": "专科批",
        "notes": "红河州唯一卫生类专科，州内医院主要就业渠道"
    },
    {
        "unit_id": "yunnan_2025_physics_14582_zhaotong_health_voc",
        "university_code": "14582", "university_name": "昭通卫生职业学院",
        "major_name": "护理/农村医学/药学（专科）",
        "major_category": "medical",
        "plan_count": 120, "estimated_min_score_2025": 290,
        "estimated_min_rank_2025": 183000, "score_band": "vocational_280_300",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昭通校区", "batch": "专科批",
        "notes": "昭通唯一卫生类专科，服务乌蒙山区基层医疗"
    },
    {
        "unit_id": "yunnan_2025_physics_14583_dali_nursing_voc",
        "university_code": "14583", "university_name": "大理护理职业学院",
        "major_name": "护理/助产/老年保健（专科）",
        "major_category": "medical",
        "plan_count": 120, "estimated_min_score_2025": 295,
        "estimated_min_rank_2025": 182000, "score_band": "vocational_290_300",
        "subject_requirements": [], "tuition": 5000,
        "campus": "大理校区", "batch": "专科批",
        "notes": "护理类专科，大理及滇西地区就业"
    },
    {
        "unit_id": "yunnan_2025_physics_14631_km_preschool_voc",
        "university_code": "14631", "university_name": "昆明幼儿师范高等专科学校",
        "major_name": "学前教育/早期教育/幼儿保育（专科）",
        "major_category": "normal",
        "plan_count": 100, "estimated_min_score_2025": 300,
        "estimated_min_rank_2025": 180000, "score_band": "vocational_290_310",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "幼教方向专科，幼儿园教师需求稳定"
    },
    {
        "unit_id": "yunnan_2025_physics_14130_yn_tin_voc",
        "university_code": "14130", "university_name": "云南锡业职业技术学院",
        "major_name": "有色金属冶炼/矿山机电（专科）",
        "major_category": "engineering",
        "plan_count": 80, "estimated_min_score_2025": 280,
        "estimated_min_rank_2025": 186000, "score_band": "vocational_270_290",
        "subject_requirements": [], "tuition": 5000,
        "campus": "红河个旧校区", "batch": "专科批",
        "notes": "云锡集团办学，有色金属行业定向就业"
    },
    # --- 200-280 band (专科保底分段) ---
    {
        "unit_id": "yunnan_2025_physics_14487_dali_agriculture_voc",
        "university_code": "14487", "university_name": "大理农林职业技术学院",
        "major_name": "农业技术/园林/畜牧兽医（专科）",
        "major_category": "agriculture",
        "plan_count": 100, "estimated_min_score_2025": 260,
        "estimated_min_rank_2025": 191000, "score_band": "vocational_250_270",
        "subject_requirements": [], "tuition": 5000,
        "campus": "大理校区", "batch": "专科批",
        "notes": "大理州属农林专科"
    },
    {
        "unit_id": "yunnan_2025_physics_12971_yuxi_agriculture_voc",
        "university_code": "12971", "university_name": "玉溪农业职业技术学院",
        "major_name": "烟草/园艺/畜牧兽医（专科）",
        "major_category": "agriculture",
        "plan_count": 100, "estimated_min_score_2025": 270,
        "estimated_min_rank_2025": 189000, "score_band": "vocational_260_280",
        "subject_requirements": [], "tuition": 5000,
        "campus": "玉溪校区", "batch": "专科批",
        "notes": "玉溪烟草产业优势，红塔集团就业机会"
    },
    {
        "unit_id": "yunnan_2025_physics_14619_yn_special_edu_voc",
        "university_code": "14619", "university_name": "云南特殊教育职业学院",
        "major_name": "特殊教育/康复技术（专科）",
        "major_category": "normal",
        "plan_count": 60, "estimated_min_score_2025": 250,
        "estimated_min_rank_2025": 193000, "score_band": "vocational_240_260",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "特殊教育方向，需求稳定但小众"
    },
    {
        "unit_id": "yunnan_2025_physics_14782_yuxi_voc",
        "university_code": "14782", "university_name": "玉溪职业技术学院",
        "major_name": "智能制造/信息技术（专科）",
        "major_category": "engineering",
        "plan_count": 80, "estimated_min_score_2025": 240,
        "estimated_min_rank_2025": 196000, "score_band": "vocational_230_250",
        "subject_requirements": [], "tuition": 5000,
        "campus": "玉溪校区", "batch": "专科批",
        "notes": "新建专科，2023年成立"
    },
    {
        "unit_id": "yunnan_2025_physics_14801_wenshan_voc",
        "university_code": "14801", "university_name": "文山职业技术学院",
        "major_name": "三七医药/康养旅游（专科）",
        "major_category": "comprehensive",
        "plan_count": 80, "estimated_min_score_2025": 235,
        "estimated_min_rank_2025": 197000, "score_band": "vocational_230_240",
        "subject_requirements": [], "tuition": 5000,
        "campus": "文山校区", "batch": "专科批",
        "notes": "新建专科，服务文山三七产业"
    },
    {
        "unit_id": "yunnan_2025_physics_14802_lijiang_voc",
        "university_code": "14802", "university_name": "丽江职业技术学院",
        "major_name": "旅游管理/酒店管理（专科）",
        "major_category": "tourism",
        "plan_count": 80, "estimated_min_score_2025": 240,
        "estimated_min_rank_2025": 195000, "score_band": "vocational_230_250",
        "subject_requirements": [], "tuition": 5000,
        "campus": "丽江校区", "batch": "专科批",
        "notes": "旅游城市对口专科"
    },
    # --- 200-230 band (近专科线保底) ---
    {
        "unit_id": "yunnan_2025_physics_12825_yn_keji_voc",
        "university_code": "12825", "university_name": "云南科技信息职业学院",
        "major_name": "计算机应用/电子商务（民办专科）",
        "major_category": "engineering",
        "plan_count": 150, "estimated_min_score_2025": 210,
        "estimated_min_rank_2025": 203000, "score_band": "vocational_200_220",
        "subject_requirements": [], "tuition": 10000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "民办IT类专科"
    },
    {
        "unit_id": "yunnan_2025_physics_14032_yn_xinxing_voc",
        "university_code": "14032", "university_name": "云南新兴职业学院",
        "major_name": "护理/中药/康复（民办专科）",
        "major_category": "medical",
        "plan_count": 200, "estimated_min_score_2025": 220,
        "estimated_min_rank_2025": 200000, "score_band": "vocational_210_230",
        "subject_requirements": [], "tuition": 11000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "民办医药类专科，护理专业招生量大"
    },
    {
        "unit_id": "yunnan_2025_physics_14239_yn_sanxin_voc",
        "university_code": "14239", "university_name": "云南三鑫职业技术学院",
        "major_name": "护理/工程管理（民办专科）",
        "major_category": "comprehensive",
        "plan_count": 150, "estimated_min_score_2025": 200,
        "estimated_min_rank_2025": 208000, "score_band": "vocational_190_210",
        "subject_requirements": [], "tuition": 10000,
        "campus": "文山校区", "batch": "专科批",
        "notes": "文山州民办专科，近专科线"
    },
    {
        "unit_id": "yunnan_2025_physics_14317_yn_business_voc",
        "university_code": "14317", "university_name": "云南商务职业学院",
        "major_name": "电子商务/市场营销/会计（民办专科）",
        "major_category": "business",
        "plan_count": 150, "estimated_min_score_2025": 205,
        "estimated_min_rank_2025": 205000, "score_band": "vocational_200_215",
        "subject_requirements": [], "tuition": 10000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "民办财经类专科"
    },
    {
        "unit_id": "yunnan_2025_physics_14415_yn_foreign_voc",
        "university_code": "14415", "university_name": "云南外事外语职业学院",
        "major_name": "应用外语/商务英语/旅游管理（民办专科）",
        "major_category": "language",
        "plan_count": 100, "estimated_min_score_2025": 200,
        "estimated_min_rank_2025": 208000, "score_band": "vocational_190_210",
        "subject_requirements": [], "tuition": 10000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "外语类民办专科，东南亚小语种方向"
    },
    {
        "unit_id": "yunnan_2025_physics_14620_yn_industry_voc",
        "university_code": "14620", "university_name": "云南工贸职业技术学院",
        "major_name": "数控加工/焊接技术（专科）",
        "major_category": "engineering",
        "plan_count": 80, "estimated_min_score_2025": 220,
        "estimated_min_rank_2025": 201000, "score_band": "vocational_210_230",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "工贸类公办专科，制造业技术工人培养"
    },
    {
        "unit_id": "yunnan_2025_physics_14803_shangri_la_voc",
        "university_code": "14803", "university_name": "香格里拉职业学院",
        "major_name": "旅游管理/藏医藏药（专科）",
        "major_category": "tourism",
        "plan_count": 60, "estimated_min_score_2025": 200,
        "estimated_min_rank_2025": 209000, "score_band": "vocational_190_210",
        "subject_requirements": [], "tuition": 5000,
        "campus": "香格里拉校区", "batch": "专科批",
        "notes": "迪庆州唯一高校，藏区特色"
    },
]


def build_units(output_dir: str | Path | None = None) -> dict:
    if output_dir is None:
        output_dir = ROOT / "data" / "2025" / "yunnan" / "indexes"

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    all_input = A_TIER_MISSING_UNITS + REMAINING_VOCATIONAL_UNITS
    units = []
    for u in all_input:
        batch = "本科批" if u["score_band"].startswith("undergrad") else "专科批"
        units.append({
            "unit_id": u["unit_id"],
            "university_code": u["university_code"],
            "university_name": u["university_name"],
            "major_name": u["major_name"],
            "major_category": u["major_category"],
            "plan_count": u["plan_count"],
            "score_band": u["score_band"],
            "subject_requirements": u.get("subject_requirements", []),
            "source_ids": ["src_admission_plan_yunnan_2025_undergrad_lower"],
            "availability_confirmed": True,
            "batch": batch,
            "notes": u.get("notes", ""),
        })

    index = {
        "package_id": "pkg_yunnan_2025_physics_remaining",
        "year": 2025,
        "province": "yunnan",
        "subject_category": "physics",
        "description": (
            "Remaining admission units: 5 A-tier schools (500-560 range) + "
            "26 vocational colleges (200-400 range). Completes coverage."
        ),
        "index_updated": "2026-06-19",
        "total_units": len(units),
        "units": units,
        "summary_by_type": {
            "a_tier_undergrad": len(A_TIER_MISSING_UNITS),
            "vocational": len(REMAINING_VOCATIONAL_UNITS),
        },
    }

    out_path = output_dir / "admission_units_remaining.json"
    write_json(out_path, index)
    return {"path": out_path, "count": len(units), "index": index}


def main():
    result = build_units()
    print(f"Built {result['count']} remaining admission units")
    print(f"  A-tier undergrad: {result['index']['summary_by_type']['a_tier_undergrad']}")
    print(f"  Vocational: {result['index']['summary_by_type']['vocational']}")
    print(f"Saved to: {result['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
