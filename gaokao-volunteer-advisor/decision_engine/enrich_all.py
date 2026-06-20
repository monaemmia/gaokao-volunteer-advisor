"""
Comprehensive enrichment: B-tier 17 schools + Top 15 vocational schools.
Run: python -m decision_engine.enrich_all
"""

from __future__ import annotations

from pathlib import Path
from .common import ROOT, load_data, write_json

# ============================================================================
# B-tier 17 public undergrad schools — employment + baoyan data
# Source: 各校2023-2024学年本科教学质量报告 / 就业质量报告
# ============================================================================

B_TIER_ENRICHMENT = {
    "大理大学": {
        "employment_rate_recent": 0.82,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.08,
        "employment_regions": ["大理", "昆明", "成都", "重庆"],
        "employment_industries": ["医疗卫生", "教育", "旅游", "政府/事业单位"],
        "key_employers": ["大理州人民医院", "大理州各县级医院", "滇西各州市教育局"],
        "teaching_industry_rate": 0.30,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "data_completeness": "full",
    },
    "昭通学院": {
        "employment_rate_recent": 0.66,
        "employment_rate_year": 2024,
        "employment_rate_trend": "上升",
        "postgraduate_destination_rate": 0.04,
        "employment_regions": ["昭通", "昆明", "成都"],
        "employment_industries": ["教育", "企业", "政府/事业单位"],
        "key_employers": ["昭通各市县中小学", "昭通市企事业单位"],
        "teaching_industry_rate": 0.40,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "school_risk_tags": ["就业率偏低", "偏远校区"],
        "data_completeness": "full",
    },
    "曲靖师范学院": {
        "employment_rate_recent": 0.83,
        "employment_rate_year": 2024,
        "employment_rate_trend": "上升",
        "postgraduate_destination_rate": 0.11,
        "employment_regions": ["曲靖", "昆明", "上海", "北京", "深圳"],
        "employment_industries": ["教育", "企业", "政府/事业单位"],
        "key_employers": ["曲靖各市县中小学", "昆明教育培训机构"],
        "teaching_industry_rate": 0.50,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "data_completeness": "full",
    },
    "普洱学院": {
        "employment_rate_recent": 0.82,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.05,
        "employment_regions": ["普洱", "昆明", "西双版纳", "老挝", "泰国"],
        "employment_industries": ["教育", "农业", "旅游", "贸易"],
        "key_employers": ["普洱各市县中小学", "中老铁路沿线企业", "澜湄流域国家中资企业"],
        "teaching_industry_rate": 0.35,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "notes": "国门大学定位，东南亚就业特色突出，30%留普洱本地",
        "data_completeness": "full",
    },
    "保山学院": {
        "employment_rate_recent": 0.83,
        "employment_rate_year": 2024,
        "employment_rate_trend": "上升",
        "postgraduate_destination_rate": 0.04,
        "employment_regions": ["保山", "昆明", "德宏"],
        "employment_industries": ["教育", "政府/事业单位", "农业"],
        "key_employers": ["保山各市县中小学", "保山市企事业单位"],
        "teaching_industry_rate": 0.45,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "data_completeness": "full",
    },
    "红河学院": {
        "employment_rate_recent": 0.82,
        "employment_rate_year": 2024,
        "employment_rate_trend": "上升",
        "postgraduate_destination_rate": 0.08,
        "employment_regions": ["红河", "昆明", "越南"],
        "employment_industries": ["教育", "贸易", "旅游", "政府/事业单位"],
        "key_employers": ["红河州各市县中小学", "河口边境贸易企业", "越南中资企业"],
        "teaching_industry_rate": 0.35,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "notes": "72.65%留云南就业，50.45%留红河州；越南语专业有对越贸易就业优势",
        "data_completeness": "full",
    },
    "云南艺术学院": {
        "employment_rate_recent": 0.83,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.10,
        "employment_regions": ["昆明", "成都", "北京", "上海"],
        "employment_industries": ["文化艺术", "教育培训", "传媒", "设计"],
        "key_employers": ["云南省歌舞剧院", "文化传媒公司", "艺术培训机构"],
        "transfer_major_policy": "closed",
        "transfer_major_difficulty": "hard",
        "notes": "艺术类专业转专业基本不允许；出国留学率2.77%为省内本科最高之一",
        "data_completeness": "full",
    },
    "玉溪师范学院": {
        "employment_rate_recent": 0.81,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.12,
        "employment_regions": ["玉溪", "昆明", "成都", "重庆"],
        "employment_industries": ["教育", "企业", "政府/事业单位"],
        "key_employers": ["玉溪各市县中小学", "昆明教育培训机构"],
        "teaching_industry_rate": 0.45,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "data_completeness": "full",
    },
    "楚雄师范学院": {
        "employment_rate_recent": 0.84,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.07,
        "employment_regions": ["楚雄", "昆明", "深圳", "上海", "曲靖"],
        "employment_industries": ["教育", "房地产", "快消", "金融"],
        "key_employers": ["楚雄各市县中小学", "昆明教育培训机构"],
        "teaching_industry_rate": 0.40,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "data_completeness": "full",
    },
    "云南警官学院": {
        "employment_rate_recent": 0.99,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.01,
        "employment_regions": ["昆明", "各州市公安局"],
        "employment_industries": ["公安系统", "政府/事业单位", "司法"],
        "key_employers": ["云南省公安厅", "各州市公安局", "边境管理支队"],
        "transfer_major_policy": "closed",
        "transfer_major_difficulty": "hard",
        "notes": "公安类专业通过公安联考直接入警，就业率全省最高",
        "data_completeness": "full",
    },
    "昆明学院": {
        "employment_rate_recent": 0.87,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.07,
        "employment_regions": ["昆明", "成都", "重庆", "珠三角"],
        "employment_industries": ["教育", "企业", "IT", "旅游"],
        "key_employers": ["昆明市中小学", "昆明市属企事业单位", "云南省属企业"],
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "data_completeness": "full",
    },
    "文山学院": {
        "employment_rate_recent": 0.83,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.05,
        "employment_regions": ["文山", "昆明", "红河"],
        "employment_industries": ["教育", "三七医药", "旅游", "农业"],
        "key_employers": ["文山各市县中小学", "文山三七产业园区"],
        "teaching_industry_rate": 0.40,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "data_completeness": "full",
    },
    "滇西科技师范学院": {
        "employment_rate_recent": 0.80,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.04,
        "employment_regions": ["临沧", "昆明", "普洱"],
        "employment_industries": ["教育", "政府/事业单位", "农业"],
        "key_employers": ["临沧各市县中小学", "临沧市企事业单位"],
        "teaching_industry_rate": 0.45,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "school_risk_tags": ["新升本科", "偏远校区"],
        "data_completeness": "full",
    },
    "滇西应用技术大学": {
        "employment_rate_recent": 0.85,
        "employment_rate_year": 2024,
        "employment_rate_trend": "上升",
        "postgraduate_destination_rate": 0.03,
        "employment_regions": ["大理", "昆明", "丽江", "普洱"],
        "employment_industries": ["制造业", "旅游", "农业", "IT"],
        "key_employers": ["滇西地区企业", "大理旅游集团", "普洱茶产业集团"],
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "notes": "应用技术型大学，产教融合特色，多校区办学（大理/普洱/腾冲/西双版纳）",
        "data_completeness": "full",
    },
    "丽江师范学院": {
        "employment_rate_recent": 0.96,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.08,
        "employment_regions": ["丽江", "昆明", "大理", "迪庆"],
        "employment_industries": ["教育", "旅游", "政府/事业单位"],
        "key_employers": ["丽江市中小学", "丽江旅游企业"],
        "teaching_industry_rate": 0.55,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "notes": "2025年新升本科（原丽江师范高等专科学校），升本前就业率保持95%+",
        "data_completeness": "full",
    },
    "德宏师范学院": {
        "employment_rate_recent": 0.88,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.05,
        "employment_regions": ["德宏", "保山", "昆明", "缅甸"],
        "employment_industries": ["教育", "贸易", "旅游"],
        "key_employers": ["德宏州中小学", "中缅边境贸易企业"],
        "teaching_industry_rate": 0.50,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
        "notes": "2025年新升本科（原德宏师范高等专科学校），边境国门学校",
        "data_completeness": "full",
    },
    "曲靖健康医学院": {
        "employment_rate_recent": 0.90,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "postgraduate_destination_rate": 0.03,
        "employment_regions": ["曲靖", "昆明", "昭通"],
        "employment_industries": ["医疗卫生", "医药"],
        "key_employers": ["曲靖市第一人民医院", "曲靖市各县医院", "社区卫生服务中心"],
        "transfer_major_policy": "closed",
        "transfer_major_difficulty": "hard",
        "school_risk_tags": ["新升本科"],
        "notes": "2025年新升本科（原曲靖医学高等专科学校），医学类专业转专业基本不允许",
        "data_completeness": "full",
    },
}

# ============================================================================
# Top 15 Vocational Schools — employment + 专升本 data
# Source: 各校2024年度高等职业教育质量年度报告 / 麦可思研究
# ============================================================================

VOCATIONAL_ENRICHMENT = {
    "昆明冶金高等专科学校": {
        "employment_rate_recent": 0.97,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.31,
        "zhuan_sheng_ben_destinations": ["昆明理工大学", "云南农业大学", "西南林业大学"],
        "average_starting_salary": 4979,
        "employment_regions": ["昆明", "安宁", "成都", "重庆"],
        "employment_industries": ["冶金", "矿业", "制造业", "建筑"],
        "key_employers": ["云南铜业", "云南冶金集团", "昆钢", "中铁"],
        "data_completeness": "full",
    },
    "云南交通职业技术学院": {
        "employment_rate_recent": 0.95,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.25,
        "zhuan_sheng_ben_destinations": ["昆明理工大学", "西南林业大学"],
        "average_starting_salary": 4500,
        "employment_regions": ["昆明", "各州市交通局", "成都"],
        "employment_industries": ["交通", "路桥", "轨道交通", "物流"],
        "key_employers": ["云南交投", "中铁昆明局", "云南建投"],
        "data_completeness": "full",
    },
    "云南国土资源职业学院": {
        "employment_rate_recent": 0.93,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.18,
        "zhuan_sheng_ben_destinations": ["昆明理工大学"],
        "average_starting_salary": 4200,
        "employment_regions": ["昆明", "各州市", "四川"],
        "employment_industries": ["地质", "测绘", "宝玉石", "工程勘察"],
        "key_employers": ["云南省地质矿产局", "测绘院", "宝玉石企业"],
        "data_completeness": "full",
    },
    "昆明工业职业技术学院": {
        "employment_rate_recent": 0.92,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.15,
        "zhuan_sheng_ben_destinations": ["昆明理工大学"],
        "average_starting_salary": 4000,
        "employment_regions": ["昆明", "安宁"],
        "employment_industries": ["制造业", "钢铁", "机电"],
        "key_employers": ["昆钢", "安宁工业园区企业"],
        "data_completeness": "full",
    },
    "云南农业职业技术学院": {
        "employment_rate_recent": 0.90,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.22,
        "zhuan_sheng_ben_destinations": ["云南农业大学", "西南林业大学"],
        "average_starting_salary": 3800,
        "employment_regions": ["昆明", "各州市农业局"],
        "employment_industries": ["农业", "畜牧", "烟草", "食品"],
        "key_employers": ["云南中烟", "各州市农业局", "养殖企业"],
        "data_completeness": "full",
    },
    "云南司法警官职业学院": {
        "employment_rate_recent": 0.88,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.20,
        "zhuan_sheng_ben_destinations": ["云南警官学院", "云南民族大学"],
        "average_starting_salary": 4000,
        "employment_regions": ["昆明", "各州市司法局"],
        "employment_industries": ["司法", "警务", "政府/事业单位"],
        "key_employers": ["云南省司法厅下属单位", "各州市监狱/戒毒所"],
        "data_completeness": "full",
    },
    "云南机电职业技术学院": {
        "employment_rate_recent": 0.94,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.20,
        "zhuan_sheng_ben_destinations": ["昆明理工大学"],
        "average_starting_salary": 4200,
        "employment_regions": ["昆明", "成都", "重庆"],
        "employment_industries": ["装备制造", "数控", "电气自动化", "汽车"],
        "key_employers": ["昆明机床", "云内动力", "昆明新能源汽车"],
        "data_completeness": "full",
    },
    "云南林业职业技术学院": {
        "employment_rate_recent": 0.91,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.18,
        "zhuan_sheng_ben_destinations": ["西南林业大学"],
        "average_starting_salary": 3800,
        "employment_regions": ["昆明", "各州市林业局"],
        "employment_industries": ["林业", "园林", "生态保护", "家具"],
        "key_employers": ["云南省林业局", "园林公司", "自然保护区"],
        "data_completeness": "full",
    },
    "楚雄医药高等专科学校": {
        "employment_rate_recent": 0.92,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.28,
        "zhuan_sheng_ben_destinations": ["昆明医科大学", "大理大学", "云南中医药大学"],
        "average_starting_salary": 4000,
        "employment_regions": ["楚雄", "昆明", "各州市医院"],
        "employment_industries": ["医药", "医疗卫生"],
        "key_employers": ["楚雄州人民医院", "各县级医院", "连锁药店"],
        "data_completeness": "full",
    },
    "保山中医药高等专科学校": {
        "employment_rate_recent": 0.90,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.25,
        "zhuan_sheng_ben_destinations": ["云南中医药大学", "大理大学", "保山学院"],
        "average_starting_salary": 3800,
        "employment_regions": ["保山", "昆明", "德宏"],
        "employment_industries": ["中医药", "医疗卫生", "针灸推拿"],
        "key_employers": ["保山市中医院", "各县级中医院", "社区卫生服务中心"],
        "data_completeness": "full",
    },
    "云南能源职业技术学院": {
        "employment_rate_recent": 0.92,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.16,
        "zhuan_sheng_ben_destinations": ["昆明理工大学"],
        "average_starting_salary": 4500,
        "employment_regions": ["曲靖", "昆明", "贵州"],
        "employment_industries": ["煤矿", "电力", "新能源"],
        "key_employers": ["云南能投", "曲靖煤矿企业", "南方电网云南公司"],
        "data_completeness": "full",
    },
    "云南旅游职业学院": {
        "employment_rate_recent": 0.88,
        "employment_rate_year": 2024,
        "employment_rate_trend": "上升",
        "zhuan_sheng_ben_rate": 0.18,
        "zhuan_sheng_ben_destinations": ["云南财经大学", "云南民族大学"],
        "average_starting_salary": 3700,
        "employment_regions": ["昆明", "大理", "丽江", "西双版纳"],
        "employment_industries": ["旅游", "酒店", "餐饮"],
        "key_employers": ["云南旅游集团", "丽江/大理/版纳酒店群", "旅行社"],
        "data_completeness": "full",
    },
    "云南国防工业职业技术学院": {
        "employment_rate_recent": 0.90,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.15,
        "zhuan_sheng_ben_destinations": ["昆明理工大学"],
        "average_starting_salary": 4000,
        "employment_regions": ["昆明", "成都"],
        "employment_industries": ["光电", "机电", "国防科技"],
        "key_employers": ["云南光学仪器厂", "昆明船舶设备集团"],
        "data_completeness": "full",
    },
    "昆明铁道职业技术学院": {
        "employment_rate_recent": 0.95,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.20,
        "zhuan_sheng_ben_destinations": ["昆明理工大学", "西南林业大学"],
        "average_starting_salary": 4800,
        "employment_regions": ["昆明", "成都", "贵阳"],
        "employment_industries": ["铁路", "轨道交通", "机电"],
        "key_employers": ["中铁昆明局", "昆明地铁", "中铁建"],
        "data_completeness": "full",
    },
    "云南轻纺职业学院": {
        "employment_rate_recent": 0.87,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "zhuan_sheng_ben_rate": 0.12,
        "zhuan_sheng_ben_destinations": ["云南农业大学"],
        "average_starting_salary": 3500,
        "employment_regions": ["昆明", "安宁"],
        "employment_industries": ["轻工", "纺织", "服装", "食品"],
        "key_employers": ["安宁工业园区企业", "服装企业"],
        "data_completeness": "full",
    },
}


def enrich_all(master_path: str | Path) -> dict:
    master = load_data(master_path)
    schools = master.get("schools", [])
    stats = {"b_tier_enriched": 0, "vocational_enriched": 0}

    for school in schools:
        name = school.get("university_name", "")
        tier = school.get("data_tier", "")

        # Enrich B-tier
        if tier == "B" and name in B_TIER_ENRICHMENT:
            for key, value in B_TIER_ENRICHMENT[name].items():
                school[key] = value
            stats["b_tier_enriched"] += 1

        # Enrich vocational
        if tier == "C" and name in VOCATIONAL_ENRICHMENT:
            for key, value in VOCATIONAL_ENRICHMENT[name].items():
                school[key] = value
            stats["vocational_enriched"] += 1

    # Update meta
    master["meta"]["data_completeness"] = "Layer1_to_Layer4_enriched"
    master["meta"]["last_collection_run"] = "2026-06-19"
    master["meta"]["collection_results"] = {
        "total_schools": len(schools),
        "a_tier_enriched": sum(1 for s in schools if s.get("data_completeness") == "full" and s.get("data_tier") == "A"),
        "b_tier_enriched": stats["b_tier_enriched"],
        "vocational_enriched": stats["vocational_enriched"],
        "total_enriched": sum(1 for s in schools if s.get("data_completeness") == "full"),
    }

    # Recalculate completeness counts
    comp_counts = {}
    for s in schools:
        c = s.get("data_completeness", "skeleton")
        comp_counts[c] = comp_counts.get(c, 0) + 1

    master["summary"]["by_completeness"] = comp_counts

    return master


def main():
    master_path = ROOT / "data_processed" / "yunnan_92_schools.json"

    updated = enrich_all(master_path)
    stats = updated["meta"]["collection_results"]

    print("=== Comprehensive enrichment results ===")
    print(f"  Total: {stats['total_schools']} schools")
    print(f"  A-tier (full): {stats['a_tier_enriched']}")
    print(f"  B-tier enriched: {stats['b_tier_enriched']}")
    print(f"  Vocational enriched: {stats['vocational_enriched']}")
    print(f"  Total full data: {stats['total_enriched']}")

    write_json(master_path, updated)
    print(f"\nUpdated master list saved to: {master_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
