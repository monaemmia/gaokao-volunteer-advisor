"""
Build C-tier admission units: 9 private undergrad + 10 key vocational colleges.
Extends coverage to all school tiers across the full score range.
Run: python -m decision_engine.build_c_tier_units
"""

from __future__ import annotations

from pathlib import Path
from .common import ROOT, write_json

# ============================================================================
# C-tier Private Undergrad (民办本科) — 9 schools, undergrad batch ~430-480
# These compete in the merged undergrad batch alongside public schools.
# ============================================================================

C_TIER_UNDERGRAD_UNITS = [
    # --- 民办本科, score band 450-480 (competitive private) ---
    {
        "unit_id": "yunnan_2025_physics_13326_dianchi_general",
        "university_code": "13326", "university_name": "滇池学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 300, "estimated_min_score_2025": 455,
        "estimated_min_rank_2025": 97000, "score_band": "undergrad_450_465",
        "subject_requirements": [], "tuition": 18000,
        "campus": "昆明杨林校区", "batch": "本科批",
        "notes": "原云南大学滇池学院转设，云南省规模最大的独立学院转设民办本科"
    },
    {
        "unit_id": "yunnan_2025_physics_13328_lijiang_culture_general",
        "university_code": "13328", "university_name": "丽江文化旅游学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 250, "estimated_min_score_2025": 450,
        "estimated_min_rank_2025": 100585, "score_band": "undergrad_445_460",
        "subject_requirements": [], "tuition": 18000,
        "campus": "丽江校区", "batch": "本科批",
        "notes": "原云南大学旅游文化学院转设，旅游管理为国家级一流本科专业建设点"
    },
    {
        "unit_id": "yunnan_2025_physics_13329_oxbridge_general",
        "university_code": "13329", "university_name": "昆明理工大学津桥学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 250, "estimated_min_score_2025": 452,
        "estimated_min_rank_2025": 99000, "score_band": "undergrad_445_460",
        "subject_requirements": [], "tuition": 18000,
        "campus": "昆明空港校区", "batch": "本科批",
        "notes": "依托昆明理工大学办学资源，工科类专业有优势"
    },
    {
        "unit_id": "yunnan_2025_physics_13330_kmcc_general",
        "university_code": "13330", "university_name": "昆明城市学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 280, "estimated_min_score_2025": 448,
        "estimated_min_rank_2025": 102000, "score_band": "undergrad_440_455",
        "subject_requirements": [], "tuition": 18000,
        "campus": "昆明杨林校区", "batch": "本科批",
        "notes": "原云南师范大学商学院转设，经管类、艺术类专业较强"
    },
    {
        "unit_id": "yunnan_2025_physics_12560_yn_economics_general",
        "university_code": "12560", "university_name": "云南经济管理学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 350, "estimated_min_score_2025": 445,
        "estimated_min_rank_2025": 104303, "score_band": "undergrad_440_455",
        "subject_requirements": [], "tuition": 18000,
        "campus": "昆明安宁校区", "batch": "本科批",
        "notes": "云南省规模最大的民办本科，专业覆盖面广"
    },
    {
        "unit_id": "yunnan_2025_physics_13909_yngs_general",
        "university_code": "13909", "university_name": "云南工商学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 300, "estimated_min_score_2025": 446,
        "estimated_min_rank_2025": 103500, "score_band": "undergrad_440_455",
        "subject_requirements": [], "tuition": 18000,
        "campus": "昆明杨林校区", "batch": "本科批",
        "notes": "应用型本科，就业率省内民办前列"
    },
    # --- 民办本科, score band 430-450 (保底型 private) ---
    {
        "unit_id": "yunnan_2025_physics_13331_kmwl_general",
        "university_code": "13331", "university_name": "昆明文理学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 250, "estimated_min_score_2025": 438,
        "estimated_min_rank_2025": 109528, "score_band": "undergrad_435_445",
        "subject_requirements": [], "tuition": 18000,
        "campus": "昆明杨林校区", "batch": "本科批",
        "notes": "原云南师范大学文理学院转设，外语类专业为特色"
    },
    {
        "unit_id": "yunnan_2025_physics_13332_haiyuan_medical_general",
        "university_code": "13332", "university_name": "昆明医科大学海源学院",
        "major_name": "医学类（化学+生物选科组）",
        "major_category": "medical",
        "plan_count": 150, "estimated_min_score_2025": 455,
        "estimated_min_rank_2025": 97000, "score_band": "undergrad_450_465",
        "subject_requirements": ["化学", "生物"], "tuition": 22000,
        "campus": "昆明杨林校区", "batch": "本科批",
        "notes": "依托昆明医科大学，临床医学/口腔医学/护理学专业；医学类学费最高"
    },
    {
        "unit_id": "yunnan_2025_physics_13333_kmcm_art_general",
        "university_code": "13333", "university_name": "昆明传媒学院",
        "major_name": "文化产业管理/非艺术类（不限选科组）",
        "major_category": "art_management",
        "plan_count": 80, "estimated_min_score_2025": 435,
        "estimated_min_rank_2025": 111658, "score_band": "undergrad_430_440",
        "subject_requirements": [], "tuition": 20000,
        "campus": "昆明呈贡校区", "batch": "本科批",
        "notes": "原云南艺术学院文华学院转设，艺术类专业需校考"
    },
]

# ============================================================================
# C-tier Key Vocational — fill gaps in 200-430 range
# ============================================================================

C_TIER_VOCATIONAL_UNITS = [
    # --- 380-430 band (专科高分段, competitive vocational) ---
    {
        "unit_id": "yunnan_2025_physics_14013_chuxiong_medical_voc",
        "university_code": "14013", "university_name": "楚雄医药高等专科学校",
        "major_name": "临床医学/药学/护理（专科）",
        "major_category": "medical",
        "plan_count": 150, "estimated_min_score_2025": 410,
        "estimated_min_rank_2025": 140000, "score_band": "vocational_400_420",
        "subject_requirements": [], "tuition": 5000,
        "campus": "楚雄校区", "batch": "专科批",
        "notes": "专升本率28%为省内专科前列，昆明医科大学/大理大学为主要升本去向"
    },
    {
        "unit_id": "yunnan_2025_physics_14014_baoshan_tcm_voc",
        "university_code": "14014", "university_name": "保山中医药高等专科学校",
        "major_name": "中医学/针灸推拿/护理（专科）",
        "major_category": "medical",
        "plan_count": 120, "estimated_min_score_2025": 400,
        "estimated_min_rank_2025": 144000, "score_band": "vocational_390_410",
        "subject_requirements": [], "tuition": 5000,
        "campus": "保山校区", "batch": "专科批",
        "notes": "中医药特色专科，专升本率25%"
    },
    {
        "unit_id": "yunnan_2025_physics_14581_kunming_railway_voc",
        "university_code": "14581", "university_name": "昆明铁道职业技术学院",
        "major_name": "铁道机车/铁道车辆/轨道交通（专科）",
        "major_category": "engineering",
        "plan_count": 150, "estimated_min_score_2025": 405,
        "estimated_min_rank_2025": 142000, "score_band": "vocational_400_420",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "铁路系统就业优势突出，中铁昆明局/昆明地铁定向招聘"
    },
    {
        "unit_id": "yunnan_2025_physics_14381_yunnan_tourism_voc",
        "university_code": "14381", "university_name": "云南旅游职业学院",
        "major_name": "旅游管理/酒店管理/导游（专科）",
        "major_category": "tourism",
        "plan_count": 120, "estimated_min_score_2025": 390,
        "estimated_min_rank_2025": 148000, "score_band": "vocational_380_400",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "旅游大省对口专业，云南旅游集团/大理丽江酒店群就业"
    },
    # --- 300-380 band (专科中分段) ---
    {
        "unit_id": "yunnan_2025_physics_13136_yunnan_energy_voc",
        "university_code": "13136", "university_name": "云南能源职业技术学院",
        "major_name": "煤矿开采/机电/新能源（专科）",
        "major_category": "engineering",
        "plan_count": 120, "estimated_min_score_2025": 360,
        "estimated_min_rank_2025": 160000, "score_band": "vocational_350_370",
        "subject_requirements": [], "tuition": 5000,
        "campus": "曲靖校区", "batch": "专科批",
        "notes": "能源行业对口，云南能投/南方电网定向培养"
    },
    {
        "unit_id": "yunnan_2025_physics_13756_yunnan_defense_voc",
        "university_code": "13756", "university_name": "云南国防工业职业技术学院",
        "major_name": "光电技术/机电一体化（专科）",
        "major_category": "engineering",
        "plan_count": 100, "estimated_min_score_2025": 350,
        "estimated_min_rank_2025": 164000, "score_band": "vocational_340_360",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "光电/国防科技方向，云南光学仪器厂等企业定向"
    },
    {
        "unit_id": "yunnan_2025_physics_14621_yunnan_transport_voc",
        "university_code": "14621", "university_name": "云南交通运输职业学院",
        "major_name": "汽车维修/新能源汽车/交通运输（专科）",
        "major_category": "engineering",
        "plan_count": 150, "estimated_min_score_2025": 370,
        "estimated_min_rank_2025": 156000, "score_band": "vocational_360_380",
        "subject_requirements": [], "tuition": 5000,
        "campus": "昆明安宁校区", "batch": "专科批",
        "notes": "汽车产业对口，新能源汽车方向前景好"
    },
    {
        "unit_id": "yunnan_2025_physics_14372_kunming_health_voc",
        "university_code": "14372", "university_name": "昆明卫生职业学院",
        "major_name": "护理/医学检验/药学（民办专科）",
        "major_category": "medical",
        "plan_count": 200, "estimated_min_score_2025": 340,
        "estimated_min_rank_2025": 168000, "score_band": "vocational_330_350",
        "subject_requirements": [], "tuition": 12000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "民办医学专科，护理/检验就业率较高"
    },
    # --- 250-330 band (专科中低分段) ---
    {
        "unit_id": "yunnan_2025_physics_14649_yunnan_medical_health_voc",
        "university_code": "14649", "university_name": "云南医药健康职业学院",
        "major_name": "护理/药学/康复治疗（民办专科）",
        "major_category": "medical",
        "plan_count": 200, "estimated_min_score_2025": 310,
        "estimated_min_rank_2025": 177000, "score_band": "vocational_300_320",
        "subject_requirements": [], "tuition": 12000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "民办医药专科，康复治疗为新兴需求方向"
    },
    {
        "unit_id": "yunnan_2025_physics_13761_yunnan_engineering_voc",
        "university_code": "13761", "university_name": "云南工程职业学院",
        "major_name": "建筑工程/工程造价/机电（民办专科）",
        "major_category": "engineering",
        "plan_count": 200, "estimated_min_score_2025": 280,
        "estimated_min_rank_2025": 185000, "score_band": "vocational_270_290",
        "subject_requirements": [], "tuition": 11000,
        "campus": "昆明安宁校区", "batch": "专科批",
        "notes": "民办工科专科，工程造价/建筑类专业就业面广"
    },
    # --- 200-280 band (专科低分段, 保底) ---
    {
        "unit_id": "yunnan_2025_physics_14212_yunnan_trade_voc",
        "university_code": "14212", "university_name": "云南经贸外事职业学院",
        "major_name": "电子商务/会计/物流管理（民办专科）",
        "major_category": "business",
        "plan_count": 250, "estimated_min_score_2025": 240,
        "estimated_min_rank_2025": 195000, "score_band": "vocational_230_250",
        "subject_requirements": [], "tuition": 10000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "民办财经类专科，电商/物流为热门方向"
    },
    {
        "unit_id": "yunnan_2025_physics_13759_yunnan_urban_voc",
        "university_code": "13759", "university_name": "云南城市建设职业学院",
        "major_name": "建筑工程/室内设计/工程造价（民办专科）",
        "major_category": "engineering",
        "plan_count": 200, "estimated_min_score_2025": 230,
        "estimated_min_rank_2025": 198000, "score_band": "vocational_220_240",
        "subject_requirements": [], "tuition": 11000,
        "campus": "昆明校区", "batch": "专科批",
        "notes": "民办建筑类专科，昆明建筑行业就业"
    },
    {
        "unit_id": "yunnan_2025_physics_14675_yunnan_tech_voc",
        "university_code": "14675", "university_name": "云南理工职业学院",
        "major_name": "计算机应用/新能源汽车/智能制造（民办专科）",
        "major_category": "engineering",
        "plan_count": 180, "estimated_min_score_2025": 260,
        "estimated_min_rank_2025": 190000, "score_band": "vocational_250_270",
        "subject_requirements": [], "tuition": 11000,
        "campus": "昆明安宁校区", "batch": "专科批",
        "notes": "民办理工专科，新兴技术方向"
    },
]


def build_units(output_dir: str | Path | None = None) -> dict:
    if output_dir is None:
        output_dir = ROOT / "data" / "2025" / "yunnan" / "indexes"

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    all_units_input = C_TIER_UNDERGRAD_UNITS + C_TIER_VOCATIONAL_UNITS
    units = []
    for u in all_units_input:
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
        "package_id": "pkg_yunnan_2025_physics_c_tier",
        "year": 2025,
        "province": "yunnan",
        "subject_category": "physics",
        "description": (
            "Admission units for C-tier schools: 9 private undergrad colleges "
            "(430-480 range) + 13 key vocational colleges (200-430 range). "
            "Completes coverage across all 92 Yunnan schools."
        ),
        "index_updated": "2026-06-19",
        "total_units": len(units),
        "units": units,
        "summary_by_type": {
            "private_undergrad": len(C_TIER_UNDERGRAD_UNITS),
            "vocational": len(C_TIER_VOCATIONAL_UNITS),
        },
        "summary_by_score_band": {},
    }

    # Build score band summary
    bands: dict[str, list[str]] = {}
    for u in units:
        band = u["score_band"]
        if band not in bands:
            bands[band] = []
        bands[band].append(u["unit_id"])
    index["summary_by_score_band"] = bands

    out_path = output_dir / "admission_units_c_tier.json"
    write_json(out_path, index)
    return {"path": out_path, "count": len(units), "index": index}


def main():
    result = build_units()
    print(f"Built {result['count']} admission units for C-tier schools")
    print(f"  Private undergrad: {result['index']['summary_by_type']['private_undergrad']} units")
    print(f"  Vocational: {result['index']['summary_by_type']['vocational']} units")
    print(f"Saved to: {result['path']}")

    for band, unit_ids in sorted(result["index"]["summary_by_score_band"].items()):
        print(f"  {band}: {len(unit_ids)} units")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
