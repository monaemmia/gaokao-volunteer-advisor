"""Enrich the 400-vocational case file with tags, university_level, city_industry_tags, etc."""
import json
from pathlib import Path

CASE_FILE = Path(r"c:\Users\monae\Desktop\高考志愿填报\gaokao-volunteer-advisor\evaluations\sample_cases\case_400_vocational_yunnan.json")

# ── School metadata mappings ──────────────────────────────────────────────────
# Based on index data notes + public knowledge about each school
SCHOOL_META = {
    # Undergrad schools
    "大理大学": {
        "university_level": "省属强",
        "tags": ["medical_education", "ethnic_studies"],
        "city": "大理",
        "school_province": "云南省",
        "city_industry_tags": ["医疗健康", "旅游服务", "教育"],
    },
    "红河学院": {
        "university_level": "普通公办",
        "tags": ["border_trade", "language_studies"],
        "city": "蒙自",
        "school_province": "云南省",
        "city_industry_tags": ["交通物流", "旅游服务"],
    },
    "西南林业大学": {
        "university_level": "省属强",
        "tags": ["forestry", "agriculture"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["现代农业", "教育", "信息技术"],
    },
    "滇西应用技术大学": {
        "university_level": "普通公办",
        "tags": ["applied_tech", "industry_education_integration"],
        "city": "大理",
        "school_province": "云南省",
        "city_industry_tags": ["旅游服务", "医疗健康", "现代农业"],
    },
    "云南民族大学": {
        "university_level": "省属强",
        "tags": ["ethnic_studies", "public_sector", "language_studies"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["教育", "信息技术", "旅游服务"],
    },
    "昆明理工大学": {
        "university_level": "省属强",
        "tags": ["engineering", "employment_friendly", "mining_metallurgy"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["制造业", "矿业冶金", "信息技术"],
        "school_industry_background": "冶金矿业",
    },
    "昭通学院": {
        "university_level": "普通公办",
        "tags": ["normal_education", "agriculture"],
        "city": "昭通",
        "school_province": "云南省",
        "city_industry_tags": ["教育", "现代农业"],
    },
    "普洱学院": {
        "university_level": "普通公办",
        "tags": ["tea_science", "agriculture", "normal_education"],
        "city": "普洱",
        "school_province": "云南省",
        "city_industry_tags": ["现代农业", "旅游服务", "教育"],
    },
    "滇西科技师范学院": {
        "university_level": "普通公办",
        "tags": ["normal_education"],
        "city": "临沧",
        "school_province": "云南省",
        "city_industry_tags": ["教育"],
    },
    "文山学院": {
        "university_level": "普通公办",
        "tags": ["normal_education"],
        "city": "文山",
        "school_province": "云南省",
        "city_industry_tags": ["教育", "现代农业"],
    },
    "保山学院": {
        "university_level": "普通公办",
        "tags": ["normal_education"],
        "city": "保山",
        "school_province": "云南省",
        "city_industry_tags": ["教育", "旅游服务"],
    },
    "昆明理工大学津桥学院": {
        "university_level": "民办",
        "tags": ["private_college", "comprehensive"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["信息技术", "制造业"],
    },
    # Vocational schools
    "曲靖医学高等专科学校": {
        "university_level": "省属重点高职",
        "tags": ["employment_friendly", "medical_industry", "stable_demand"],
        "city": "曲靖",
        "school_province": "云南省",
        "city_industry_tags": ["医疗健康"],
    },
    "昆明冶金高等专科学校": {
        "university_level": "国家示范高职",
        "tags": ["employment_friendly", "mining_industry", "manufacturing", "engineering"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["矿业冶金", "制造业"],
        "school_industry_background": "冶金矿业",
    },
    "楚雄医药高等专科学校": {
        "university_level": "省属重点高职",
        "tags": ["employment_friendly", "medical_industry", "pharmaceutical"],
        "city": "楚雄",
        "school_province": "云南省",
        "city_industry_tags": ["医疗健康"],
    },
    "云南司法警官职业学院": {
        "university_level": "省属重点高职",
        "tags": ["public_sector", "law_enforcement"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["教育"],
    },
    "云南交通职业技术学院": {
        "university_level": "国家示范高职",
        "tags": ["employment_friendly", "transportation_industry", "state_owned_enterprise"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["交通物流", "制造业"],
        "school_industry_background": "交通铁道",
    },
    "保山中医药高等专科学校": {
        "university_level": "省属重点高职",
        "tags": ["employment_friendly", "medical_industry", "traditional_chinese_medicine"],
        "city": "保山",
        "school_province": "云南省",
        "city_industry_tags": ["医疗健康"],
    },
    "云南国防工业职业技术学院": {
        "university_level": "省示范高职",
        "tags": ["employment_friendly", "manufacturing", "defense_industry"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["制造业", "信息技术"],
    },
    "云南国土资源职业学院": {
        "university_level": "省示范高职",
        "tags": ["employment_friendly", "mining_industry", "geology"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["矿业冶金", "现代农业"],
    },
    "云南农业职业技术学院": {
        "university_level": "省示范高职",
        "tags": ["agriculture", "animal_husbandry"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["现代农业"],
    },
    "云南能源职业技术学院": {
        "university_level": "省示范高职",
        "tags": ["employment_friendly", "energy_industry", "state_grid_related", "mining_industry"],
        "city": "曲靖",
        "school_province": "云南省",
        "city_industry_tags": ["能源产业", "电力产业", "矿业冶金"],
        "school_industry_background": "能源电力",
    },
    "云南旅游职业学院": {
        "university_level": "省示范高职",
        "tags": ["tourism", "service_industry"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["旅游服务"],
    },
    "云南轻纺职业学院": {
        "university_level": "普通公办专科",
        "tags": ["light_industry", "textile"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["制造业"],
    },
    "云南机电职业技术学院": {
        "university_level": "省示范高职",
        "tags": ["employment_friendly", "manufacturing", "mechanical_electrical"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["制造业", "信息技术"],
        "school_industry_background": "装备制造",
    },
    "云南林业职业技术学院": {
        "university_level": "省示范高职",
        "tags": ["forestry", "agriculture", "environmental"],
        "city": "昆明",
        "school_province": "云南省",
        "city_industry_tags": ["现代农业", "旅游服务"],
    },
}

# ── Major-specific tag overrides based on major_name ──────────────────────────
MAJOR_TAG_OVERRIDES = {
    # Boost specific majors with additional tags
    "发电厂及电力系统": ["employment_friendly", "energy_industry", "state_grid_related", "electric_power"],
    "供用电技术": ["employment_friendly", "energy_industry", "state_grid_related", "electric_power"],
    "电力系统自动化": ["employment_friendly", "energy_industry", "state_grid_related", "electric_power"],
    "电力系统继电保护": ["employment_friendly", "energy_industry", "state_grid_related", "electric_power"],
    "数控技术": ["employment_friendly", "manufacturing"],
    "机电一体化": ["employment_friendly", "manufacturing"],
    "新能源汽车技术": ["employment_friendly", "manufacturing", "new_energy"],
    "临床医学": ["employment_friendly", "medical_industry", "stable_demand"],
    "口腔医学": ["employment_friendly", "medical_industry", "stable_demand"],
    "护理": ["employment_friendly", "medical_industry", "stable_demand"],
    "护理学": ["employment_friendly", "medical_industry", "stable_demand"],
    "针灸推拿": ["employment_friendly", "medical_industry", "traditional_chinese_medicine"],
    "中药学": ["employment_friendly", "medical_industry", "pharmaceutical"],
    "药学": ["employment_friendly", "medical_industry", "pharmaceutical"],
    "道路桥梁": ["employment_friendly", "transportation_industry", "infrastructure"],
    "轨道交通": ["employment_friendly", "transportation_industry", "state_owned_enterprise"],
    "煤矿开采": ["employment_friendly", "energy_industry", "mining_industry"],
}

def enrich_case():
    data = json.loads(CASE_FILE.read_text(encoding="utf-8"))
    units = data.get("admission_units") or []

    for unit in units:
        name = unit.get("university_name", "").strip()
        meta = SCHOOL_META.get(name)

        if meta:
            # Set university_level if missing
            if not unit.get("university_level"):
                unit["university_level"] = meta["university_level"]

            # Merge school tags with unit tags
            existing_tags = set(unit.get("tags") or [])
            existing_tags.update(meta.get("tags", []))
            unit["tags"] = sorted(existing_tags)

            # Set city if empty
            if not unit.get("city"):
                unit["city"] = meta.get("city", "")

            # Set school_province if missing
            if not unit.get("school_province"):
                unit["school_province"] = meta.get("school_province", "")

            # Set city_industry_tags
            if not unit.get("city_industry_tags"):
                unit["city_industry_tags"] = meta.get("city_industry_tags", [])

            # Set school_industry_background if missing
            if not unit.get("school_industry_background") and meta.get("school_industry_background"):
                unit["school_industry_background"] = meta["school_industry_background"]

        # Apply major-specific tag overrides
        major_list = unit.get("majors") or []
        major_strs = []
        for m in major_list:
            if isinstance(m, str):
                major_strs.append(m)
            elif isinstance(m, dict):
                major_strs.append(m.get("major_name") or m.get("name") or "")
        major_text = (unit.get("major_name") or "") + " " + " ".join(major_strs)
        extra_tags = set()
        for kw, tags in MAJOR_TAG_OVERRIDES.items():
            if kw in major_text:
                extra_tags.update(tags)
        if extra_tags:
            existing = set(unit.get("tags") or [])
            existing.update(extra_tags)
            unit["tags"] = sorted(existing)

        # Set is_private for 津桥学院
        if "津桥" in name or "津桥" in str(unit.get("notes", "")):
            unit["is_private"] = True
        elif "民办" in str(meta.get("tags", [])) or "民办" in str(unit.get("university_level", "")):
            unit["is_private"] = True

    # Save enriched case
    CASE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Enriched {len(units)} units in {CASE_FILE}")
    for unit in units:
        print(f"  {unit['unit_id']}: level={unit.get('university_level','?')}, "
              f"tags={unit.get('tags',[])[:3]}..., city_tags={unit.get('city_industry_tags',[])}")

if __name__ == "__main__":
    enrich_case()
