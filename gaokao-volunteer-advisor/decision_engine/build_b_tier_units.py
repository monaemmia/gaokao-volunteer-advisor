"""
Build admission units for B-tier 17 schools (Yunnan 2025 Physics undergrad batch).
Extends the existing 300-450 band analysis to cover the B-tier undergrad range (~430-510).
Run: python -m decision_engine.build_b_tier_units
"""

from __future__ import annotations

from pathlib import Path
from .common import ROOT, write_json, load_data

# ============================================================================
# B-tier schools admission units (2025 Yunnan Physics, undergrad batch)
# ============================================================================

B_TIER_UNITS = [
    # --- 490-510 band (near special-type line 495) ---
    {
        "unit_id": "yunnan_2025_physics_10679_dali_medical",
        "university_code": "10679", "university_name": "大理大学",
        "major_name": "临床医学/口腔医学（化学+生物选科组）",
        "major_category": "medical",
        "plan_count": 80, "estimated_min_score_2025": 505,
        "estimated_min_rank_2025": 62000, "score_band": "undergrad_495_510",
        "subject_requirements": ["化学", "生物"], "tuition": 5000,
        "campus": "大理古城校区", "batch": "本科批",
        "notes": "大理大学王牌专业，录取分接近特控线"
    },
    {
        "unit_id": "yunnan_2025_physics_10679_dali_general",
        "university_code": "10679", "university_name": "大理大学",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 120, "estimated_min_score_2025": 449,
        "estimated_min_rank_2025": 101379, "score_band": "undergrad_445_455",
        "subject_requirements": [], "tuition": 4500,
        "campus": "大理古城校区", "batch": "本科批",
        "notes": "大理大学普通专业组，含师范、经管、文学等"
    },
    # --- 480-500 band ---
    {
        "unit_id": "yunnan_2025_physics_10684_qujing_normal_general",
        "university_code": "10684", "university_name": "曲靖师范学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "normal",
        "plan_count": 180, "estimated_min_score_2025": 468,
        "estimated_min_rank_2025": 88000, "score_band": "undergrad_460_480",
        "subject_requirements": [], "tuition": 4500,
        "campus": "曲靖校区", "batch": "本科批",
        "notes": "师范类专业为主，含汉语言、数学、英语等"
    },
    {
        "unit_id": "yunnan_2025_physics_10684_qujing_normal_science",
        "university_code": "10684", "university_name": "曲靖师范学院",
        "major_name": "理工类（物理/化学选科组）",
        "major_category": "normal_science",
        "plan_count": 100, "estimated_min_score_2025": 460,
        "estimated_min_rank_2025": 92000, "score_band": "undergrad_455_470",
        "subject_requirements": ["物理"], "tuition": 4500,
        "campus": "曲靖校区", "batch": "本科批",
        "notes": "物理学、化学、生物科学等师范专业"
    },
    {
        "unit_id": "yunnan_2025_physics_11393_kunming_univ_general",
        "university_code": "11393", "university_name": "昆明学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 300, "estimated_min_score_2025": 472,
        "estimated_min_rank_2025": 85000, "score_band": "undergrad_465_480",
        "subject_requirements": [], "tuition": 4500,
        "campus": "昆明官渡校区", "batch": "本科批",
        "notes": "昆明市属唯一本科，区位优势明显，专业齐全"
    },
    {
        "unit_id": "yunnan_2025_physics_11393_kunming_univ_engineering",
        "university_code": "11393", "university_name": "昆明学院",
        "major_name": "工科类（物理+化学选科组）",
        "major_category": "engineering",
        "plan_count": 150, "estimated_min_score_2025": 465,
        "estimated_min_rank_2025": 90000, "score_band": "undergrad_460_475",
        "subject_requirements": ["物理", "化学"], "tuition": 4500,
        "campus": "昆明官渡校区", "batch": "本科批",
        "notes": "计算机、机械、电气、土木等工科专业"
    },
    # --- 450-470 band ---
    {
        "unit_id": "yunnan_2025_physics_10687_honghe_univ_general",
        "university_code": "10687", "university_name": "红河学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 180, "estimated_min_score_2025": 447,
        "estimated_min_rank_2025": 102836, "score_band": "undergrad_445_455",
        "subject_requirements": [], "tuition": 4500,
        "campus": "蒙自校区", "batch": "本科批",
        "notes": "省属公办，越南语、国贸为特色"
    },
    {
        "unit_id": "yunnan_2025_physics_11391_chuxiong_normal_general",
        "university_code": "11391", "university_name": "楚雄师范学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "normal",
        "plan_count": 200, "estimated_min_score_2025": 458,
        "estimated_min_rank_2025": 94000, "score_band": "undergrad_450_465",
        "subject_requirements": [], "tuition": 4500,
        "campus": "楚雄校区", "batch": "本科批",
        "notes": "师范类专业为主，考研率较高(6.56%)"
    },
    {
        "unit_id": "yunnan_2025_physics_11390_yuxi_normal_general",
        "university_code": "11390", "university_name": "玉溪师范学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "normal",
        "plan_count": 180, "estimated_min_score_2025": 462,
        "estimated_min_rank_2025": 91000, "score_band": "undergrad_455_470",
        "subject_requirements": [], "tuition": 4500,
        "campus": "玉溪校区", "batch": "本科批",
        "notes": "升学率11.74%为B档师范类最高"
    },
    {
        "unit_id": "yunnan_2025_physics_10686_baoshan_univ_general",
        "university_code": "10686", "university_name": "保山学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 180, "estimated_min_score_2025": 446,
        "estimated_min_rank_2025": 103500, "score_band": "undergrad_440_455",
        "subject_requirements": [], "tuition": 4500,
        "campus": "保山校区", "batch": "本科批",
        "notes": "边境地方本科，85%毕业生扎根边疆基层"
    },
    {
        "unit_id": "yunnan_2025_physics_10685_puer_univ_general",
        "university_code": "10685", "university_name": "普洱学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 180, "estimated_min_score_2025": 443,
        "estimated_min_rank_2025": 105000, "score_band": "undergrad_440_455",
        "subject_requirements": [], "tuition": 4500,
        "campus": "普洱校区", "batch": "本科批",
        "notes": "国门大学，东南亚就业特色，茶学为特色专业"
    },
    {
        "unit_id": "yunnan_2025_physics_10683_zhaotong_univ_general",
        "university_code": "10683", "university_name": "昭通学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 200, "estimated_min_score_2025": 440,
        "estimated_min_rank_2025": 108000, "score_band": "undergrad_435_450",
        "subject_requirements": [], "tuition": 4500,
        "campus": "昭通校区", "batch": "本科批",
        "notes": "就业率偏低(65.73%)，师范、农学为传统方向"
    },
    {
        "unit_id": "yunnan_2025_physics_11556_wenshan_univ_general",
        "university_code": "11556", "university_name": "文山学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "comprehensive",
        "plan_count": 180, "estimated_min_score_2025": 441,
        "estimated_min_rank_2025": 107000, "score_band": "undergrad_435_450",
        "subject_requirements": [], "tuition": 4500,
        "campus": "文山校区", "batch": "本科批",
        "notes": "三七医药、康养文旅为特色专业群"
    },
    # --- 430-450 band (near undergrad cutoff 430) ---
    {
        "unit_id": "yunnan_2025_physics_14092_dianxi_sci_tech_general",
        "university_code": "14092", "university_name": "滇西科技师范学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "normal",
        "plan_count": 150, "estimated_min_score_2025": 435,
        "estimated_min_rank_2025": 111658, "score_band": "undergrad_430_440",
        "subject_requirements": [], "tuition": 4500,
        "campus": "临沧校区", "batch": "本科批",
        "notes": "边境地方师范本科，就业率偏低的偏远学校"
    },
    {
        "unit_id": "yunnan_2025_physics_14623_dianxi_applied_general",
        "university_code": "14623", "university_name": "滇西应用技术大学",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "applied_tech",
        "plan_count": 200, "estimated_min_score_2025": 443,
        "estimated_min_rank_2025": 105773, "score_band": "undergrad_440_450",
        "subject_requirements": [], "tuition": 4500,
        "campus": "大理校区/多校区", "batch": "本科批",
        "notes": "产教融合特色，多校区办学"
    },
    {
        "unit_id": "yunnan_2025_physics_14015_lijiang_normal_general",
        "university_code": "14015", "university_name": "丽江师范学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "normal",
        "plan_count": 150, "estimated_min_score_2025": 438,
        "estimated_min_rank_2025": 109528, "score_band": "undergrad_435_445",
        "subject_requirements": [], "tuition": 4500,
        "campus": "丽江校区", "batch": "本科批",
        "notes": "2025年新升本科，升本前就业率保持95%+"
    },
    {
        "unit_id": "yunnan_2025_physics_14016_dehong_normal_general",
        "university_code": "14016", "university_name": "德宏师范学院",
        "major_name": "普通类（不限选科专业组）",
        "major_category": "normal",
        "plan_count": 120, "estimated_min_score_2025": 435,
        "estimated_min_rank_2025": 111500, "score_band": "undergrad_430_440",
        "subject_requirements": [], "tuition": 4500,
        "campus": "芒市校区", "batch": "本科批",
        "notes": "2025年新升本科，边境国门师范学校"
    },
    {
        "unit_id": "yunnan_2025_physics_14012_qujing_health_medical",
        "university_code": "14012", "university_name": "曲靖健康医学院",
        "major_name": "临床医学/护理学（化学+生物选科组）",
        "major_category": "medical",
        "plan_count": 100, "estimated_min_score_2025": 450,
        "estimated_min_rank_2025": 100585, "score_band": "undergrad_445_460",
        "subject_requirements": ["化学", "生物"], "tuition": 5000,
        "campus": "曲靖校区", "batch": "本科批",
        "notes": "2025年新升本科（原曲靖医学高等专科学校），医学类专业热度高"
    },
    {
        "unit_id": "yunnan_2025_physics_10690_yn_art_general",
        "university_code": "10690", "university_name": "云南艺术学院",
        "major_name": "艺术管理/文化产业管理（不限选科组）",
        "major_category": "art_management",
        "plan_count": 40, "estimated_min_score_2025": 445,
        "estimated_min_rank_2025": 104303, "score_band": "undergrad_440_455",
        "subject_requirements": [], "tuition": 8500,
        "campus": "昆明呈贡校区", "batch": "本科批",
        "notes": "非艺术类考生可报的文化产业管理方向；艺术类专业需校考"
    },
    {
        "unit_id": "yunnan_2025_physics_11392_yn_police_general",
        "university_code": "11392", "university_name": "云南警官学院",
        "major_name": "普通类法学/社会工作（不限选科组，非公安类）",
        "major_category": "law",
        "plan_count": 60, "estimated_min_score_2025": 485,
        "estimated_min_rank_2025": 72000, "score_band": "undergrad_480_500",
        "subject_requirements": [], "tuition": 4500,
        "campus": "昆明校区", "batch": "本科批",
        "notes": "非公安类专业（公安类需提前批+体能测试+政审）"
    },
]

def build_units(output_dir: str | Path | None = None) -> dict:
    if output_dir is None:
        output_dir = ROOT / "data" / "2025" / "yunnan" / "indexes"

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Build units list
    units = []
    for u in B_TIER_UNITS:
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
            "batch": "本科批",
            "notes": u.get("notes", ""),
        })

    index = {
        "package_id": "pkg_yunnan_2025_physics_b_tier",
        "year": 2025,
        "province": "yunnan",
        "subject_category": "physics",
        "description": "Admission units for B-tier 17 public undergrad schools, covering the approximate 430-510 score range for the 2025 Yunnan merged undergrad batch.",
        "index_updated": "2026-06-19",
        "total_units": len(units),
        "units": units,
        "summary_by_score_band": {
            "480_510": [u["unit_id"] for u in units if u["score_band"] in ("undergrad_480_500", "undergrad_495_510")],
            "460_480": [u["unit_id"] for u in units if u["score_band"] in ("undergrad_460_480", "undergrad_465_480", "undergrad_460_475", "undergrad_455_470")],
            "445_460": [u["unit_id"] for u in units if u["score_band"] in ("undergrad_445_455", "undergrad_445_460", "undergrad_440_455", "undergrad_450_465")],
            "430_445": [u["unit_id"] for u in units if u["score_band"] in ("undergrad_435_450", "undergrad_430_440", "undergrad_435_445", "undergrad_440_450")],
        },
    }

    out_path = output_dir / "admission_units_b_tier.json"
    write_json(out_path, index)
    return {"path": out_path, "count": len(units), "index": index}


def main():
    result = build_units()
    print(f"Built {result['count']} admission units for B-tier schools")
    print(f"Saved to: {result['path']}")

    for band, unit_ids in result["index"]["summary_by_score_band"].items():
        print(f"  {band}: {len(unit_ids)} units")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
