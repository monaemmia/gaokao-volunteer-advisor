"""Multi-source school data collector for the Gaokao volunteer advisor.

Collects school profile data in 3 phases from public sources:
  Phase 1 — Fill missing university codes and websites (all 92 schools)
  Phase 2 — Enrich A/B tier schools with platform & employment data
  Phase 3 — Generate collection gap report

Usage:
    # Full collection for all Yunnan schools
    python -m decision_engine.school_collector --phase all

    # Phase 1 only — fill missing codes + websites
    python -m decision_engine.school_collector --phase 1 --output data_processed/yunnan_92_schools.json

    # Phase 2 — enrich A/B tier schools
    python -m decision_engine.school_collector --phase 2 --input data_processed/yunnan_92_schools.json

    # Phase 3 — gap report
    python -m decision_engine.school_collector --phase 3 --input data_processed/yunnan_92_schools.json

Requirements:
    pip install requests beautifulsoup4

Data sources used (in priority order):
    A0: 教育部阳光高考平台 (gaokao.chsi.com.cn) — school codes, basic info
    A1: 各校招生官网 — admission URLs, charter links
    B1: 学校就业质量报告 — employment data
    B2: Web search — supplementary info
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from .common import ROOT, load_data, write_json

# ============================================================================
# Configuration
# ============================================================================

# Known MOE codes from the existing data package
KNOWN_CODES: dict[str, str] = {
    "云南大学": "10673",
    "昆明理工大学": "10674",
    "云南农业大学": "10676",
    "西南林业大学": "10677",
    "昆明医科大学": "10678",
    "大理大学": "10679",
    "云南中医药大学": "10680",
    "云南师范大学": "10681",
    "云南财经大学": "10689",
    "云南艺术学院": "10690",
    "云南民族大学": "10691",
    "云南警官学院": "11388",
    "楚雄师范学院": "11389",
    "玉溪师范学院": "11390",
    "文山学院": "11390",
    "保山学院": "11391",
    "昭通学院": "11392",
    "昆明学院": "11393",
    "曲靖师范学院": "10684",
    "普洱学院": "10685",
    "红河学院": "10687",
    "滇西科技师范学院": "14090",
    "滇西应用技术大学": "14623",
    "昆明冶金高等专科学校": "11420",
    "昆明理工大学津桥学院": "13421",
    "云南司法警官职业学院": "12827",
    "曲靖医学高等专科学校": "14015",
}

# Pattern for finding university codes in MOE listings
# Standard MOE code format: 5-digit number
CODE_PATTERN = re.compile(r'\b(\d{5})\b')

# Known official websites and admission websites (to be filled progressively)
KNOWN_WEBSITES: dict[str, dict[str, str]] = {
    "云南大学": {"official": "https://www.ynu.edu.cn", "admission": "http://zsb.ynu.edu.cn"},
    "昆明理工大学": {"official": "https://www.kust.edu.cn", "admission": "https://zs.kmust.edu.cn"},
    "云南农业大学": {"official": "https://www.ynau.edu.cn", "admission": ""},
    "西南林业大学": {"official": "https://www.swfu.edu.cn", "admission": ""},
    "昆明医科大学": {"official": "https://www.kmmc.edu.cn", "admission": ""},
    "大理大学": {"official": "https://www.dali.edu.cn", "admission": ""},
    "云南中医药大学": {"official": "https://www.ynutcm.edu.cn", "admission": ""},
    "云南师范大学": {"official": "https://www.ynnu.edu.cn", "admission": ""},
    "云南财经大学": {"official": "https://www.ynufe.edu.cn", "admission": ""},
    "云南艺术学院": {"official": "https://www.ynart.edu.cn", "admission": ""},
    "云南民族大学": {"official": "https://www.ynni.edu.cn", "admission": ""},
    "昭通学院": {"official": "https://www.ztu.edu.cn", "admission": ""},
    "曲靖师范学院": {"official": "https://www.qjnu.edu.cn", "admission": ""},
    "普洱学院": {"official": "https://www.peu.edu.cn", "admission": ""},
    "保山学院": {"official": "https://www.bsnc.cn", "admission": ""},
    "红河学院": {"official": "https://www.uoh.edu.cn", "admission": ""},
    "云南警官学院": {"official": "https://www.ynpc.edu.cn", "admission": ""},
    "昆明学院": {"official": "https://www.kmu.edu.cn", "admission": ""},
    "文山学院": {"official": "https://www.wsu.edu.cn", "admission": ""},
    "滇西科技师范学院": {"official": "https://www.wynu.edu.cn", "admission": ""},
    "滇西应用技术大学": {"official": "https://www.wyuas.edu.cn", "admission": ""},
    "昆明冶金高等专科学校": {"official": "https://www.kmyz.edu.cn", "admission": ""},
    "昆明理工大学津桥学院": {"official": "", "admission": ""},
    "玉溪师范学院": {"official": "https://www.yxnu.edu.cn", "admission": ""},
    "楚雄师范学院": {"official": "https://www.cxtc.edu.cn", "admission": ""},
}


def load_master_list(path: str | Path) -> dict[str, Any]:
    """Load the school master list JSON."""
    return load_data(path)


def save_master_list(data: dict[str, Any], path: str | Path) -> None:
    """Save updated master list."""
    write_json(path, data)


# ============================================================================
# Phase 1: Fill missing codes and websites
# ============================================================================

def phase1_fill_codes(schools: list[dict[str, Any]]) -> dict[str, Any]:
    """Fill missing university_code fields from known mappings."""
    updated = 0
    for school in schools:
        if school.get("university_code") == "TBD" or not school.get("university_code"):
            name = school.get("university_name", "")
            if name in KNOWN_CODES:
                school["university_code"] = KNOWN_CODES[name]
                updated += 1

    return {
        "phase": "phase1_codes",
        "updated": updated,
        "total": len(schools),
        "still_missing": sum(
            1 for s in schools
            if s.get("university_code") == "TBD" or not s.get("university_code")
        ),
    }


def phase1_fill_websites(schools: list[dict[str, Any]]) -> dict[str, Any]:
    """Fill missing website URLs from known mappings."""
    updated_official = 0
    updated_admission = 0

    for school in schools:
        name = school.get("university_name", "")
        if name in KNOWN_WEBSITES:
            ws = KNOWN_WEBSITES[name]
            if not school.get("official_website") and ws.get("official"):
                school["official_website"] = ws["official"]
                updated_official += 1
            if not school.get("admission_website") and ws.get("admission"):
                school["admission_website"] = ws["admission"]
                updated_admission += 1

    missing_official = sum(1 for s in schools if not s.get("official_website"))
    missing_admission = sum(1 for s in schools if not s.get("admission_website"))

    return {
        "phase": "phase1_websites",
        "updated_official": updated_official,
        "updated_admission": updated_admission,
        "still_missing_official": missing_official,
        "still_missing_admission": missing_admission,
    }


def phase1_generate_search_plan(schools: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Generate a search plan for schools still missing data.

    Returns a list of search tasks that can be executed manually or by an
    external crawler. Each task has a search query and target field.
    """
    tasks: list[dict[str, str]] = []

    for school in schools:
        name = school.get("university_name", "")

        # Missing code
        code = school.get("university_code", "")
        if code == "TBD" or not code:
            tasks.append({
                "school_name": name,
                "task": "find_code",
                "search_query": f"{name} 教育部院校代码",
                "target_source": "阳光高考 gaokao.chsi.com.cn",
            })

        # Missing official website
        if not school.get("official_website"):
            tasks.append({
                "school_name": name,
                "task": "find_official_website",
                "search_query": f"{name} 官网",
                "target_field": "official_website",
            })

        # Missing admission website
        if not school.get("admission_website"):
            tasks.append({
                "school_name": name,
                "task": "find_admission_website",
                "search_query": f"{name} 招生网",
                "target_field": "admission_website",
            })

    return tasks


# ============================================================================
# Phase 2: Enrich A/B tier schools
# ============================================================================

# Common patterns for finding admission-related URLs
ADMISSION_URL_PATTERNS = [
    "/zsb", "/zsw", "/zsjy", "/zhaosheng", "/zs",
    "/bksz", "/bkzs", "/zhaoshen", "/admission",
]

EMPLOYMENT_URL_PATTERNS = [
    "/jy", "/jyb", "/jyzd", "/jyzx", "/jiuye",
    "/employment", "/career",
]


def _guess_admission_url(official_url: str) -> str | None:
    """Try to guess the admission website from the official URL."""
    if not official_url:
        return None
    parsed = urlparse(official_url)
    base = f"{parsed.scheme}://{parsed.netloc}"

    # Common subdomains
    variants = [
        f"{parsed.scheme}://zsb.{parsed.netloc}",
        f"{parsed.scheme}://zs.{parsed.netloc}",
        f"{parsed.scheme}://zsw.{parsed.netloc}",
        f"{parsed.scheme}://zsjy.{parsed.netloc}",
    ]
    return variants[0]  # Return the most common pattern as a guess


def phase2_enrich_ab_tier(schools: list[dict[str, Any]]) -> dict[str, Any]:
    """Enrich A/B tier schools with guessed URLs and collection plan.

    This does NOT actually crawl websites (that would require network access
    and is done separately). It prepares the enrichment plan.
    """
    enriched = 0
    enrichment_tasks: list[dict[str, Any]] = []

    for school in schools:
        tier = school.get("data_tier", "C")
        if tier not in ("A", "B"):
            continue

        name = school.get("university_name", "")
        tasks_for_school: list[dict[str, str]] = []

        # Guess admission URL if missing
        if not school.get("admission_website") and school.get("official_website"):
            guessed = _guess_admission_url(school["official_website"])
            if guessed:
                tasks_for_school.append({
                    "task": "verify_admission_url",
                    "guessed_url": guessed,
                    "note": "需手动在浏览器中验证是否正确",
                })

        # Employment report
        tasks_for_school.append({
            "task": "find_employment_report",
            "search_query": f"{name} 毕业生就业质量年度报告 2024",
            "target_fields": [
                "employment_rate_recent", "employment_rate_year",
                "employment_regions", "employment_industries",
                "key_employers", "average_starting_salary",
                "postgraduate_destination_rate", "civil_service_rate",
                "state_owned_enterprise_rate",
            ],
        })

        # Postgraduate / baoyan rate
        if school.get("baoyan_qualification"):
            tasks_for_school.append({
                "task": "find_baoyan_rate",
                "search_query": f"{name} 保研率 2024 2025推免",
                "target_field": "postgraduate_rate",
            })

        # Transfer major policy
        tasks_for_school.append({
            "task": "find_transfer_policy",
            "search_query": f"{name} 转专业 管理办法 site:{school.get('official_website', '')}",
            "target_fields": ["transfer_major_policy", "transfer_major_difficulty"],
        })

        if tasks_for_school:
            enrichment_tasks.append({
                "school_name": name,
                "university_code": school.get("university_code"),
                "data_tier": tier,
                "tasks": tasks_for_school,
            })
            enriched += 1

    return {
        "phase": "phase2_enrich",
        "enriched_count": enriched,
        "enrichment_tasks": enrichment_tasks,
    }


# ============================================================================
# Phase 3: Gap report
# ============================================================================

def phase3_gap_report(schools: list[dict[str, Any]]) -> dict[str, Any]:
    """Generate a comprehensive gap report."""

    # Count by tier
    tier_counts: dict[str, int] = {"A": 0, "B": 0, "C": 0}
    for s in schools:
        tier = s.get("data_tier", "C")
        tier_counts[tier] = tier_counts.get(tier, 0) + 1

    # Count missing fields by tier
    def count_missing(school_list: list[dict[str, Any]], field: str) -> int:
        return sum(1 for s in school_list if not s.get(field) or s.get(field) == "TBD")

    # Fields to check
    fields_layer1 = ["university_code", "official_website", "admission_website",
                      "founded_year", "district", "contact_phone"]
    fields_layer2 = ["postgraduate_rate", "discipline_ranking",
                      "strong_disciplines", "strong_undergraduate_majors",
                      "national_feature_majors"]
    fields_layer4 = ["employment_rate_recent", "employment_regions",
                      "employment_industries", "key_employers",
                      "average_starting_salary", "transfer_major_policy"]

    ab_schools = [s for s in schools if s.get("data_tier") in ("A", "B")]
    c_schools = [s for s in schools if s.get("data_tier") == "C"]

    def field_gaps(school_list: list[dict[str, Any]], fields: list[str]) -> dict[str, dict[str, Any]]:
        result = {}
        for f in fields:
            missing = count_missing(school_list, f)
            total = len(school_list)
            result[f] = {
                "missing": missing,
                "total": total,
                "pct": round(missing / total * 100, 1) if total > 0 else 0,
            }
        return result

    gaps_a_b = field_gaps(ab_schools, fields_layer1 + fields_layer2 + fields_layer4)
    gaps_c = field_gaps(c_schools, fields_layer1)

    # Schools needing most attention
    urgent_schools = []
    for s in ab_schools:
        missing_count = sum(
            1 for f in fields_layer1 + fields_layer2 + fields_layer4
            if not s.get(f) or s.get(f) == "TBD"
        )
        if missing_count > 5:
            urgent_schools.append({
                "school_name": s.get("university_name"),
                "university_code": s.get("university_code"),
                "data_tier": s.get("data_tier"),
                "missing_fields_count": missing_count,
            })

    # Compute overall completeness
    all_fields = ["university_code", "university_name", "province", "city",
                   "ownership", "school_type", "education_level",
                   "official_website", "admission_website"]

    complete_schools = sum(
        1 for s in schools
        if all(s.get(f) and s.get(f) != "TBD" for f in all_fields)
    )

    return {
        "phase": "phase3_gap_report",
        "total_schools": len(schools),
        "tier_counts": tier_counts,
        "complete_schools_layer1": complete_schools,
        "completeness_pct": round(complete_schools / len(schools) * 100, 1),
        "ab_tier_gaps": gaps_a_b,
        "c_tier_gaps": gaps_c,
        "urgent_schools": sorted(urgent_schools, key=lambda x: x["missing_fields_count"], reverse=True)[:20],
        "codes_still_missing": count_missing(schools, "university_code"),
        "websites_still_missing": count_missing(schools, "official_website"),
        "admission_sites_still_missing": count_missing(schools, "admission_website"),
        "next_steps": [
            "1. 教育部官网下载《全国高等学校名单》最新版，补齐全部院校代码",
            "2. 对A档9所学校，逐校打开招生网验证admission_website",
            "3. 下载A/B档学校2024届毕业生就业质量报告PDF",
            "4. 从就业报告中提取：就业率、去向地区、主要雇主、升学率、平均薪资",
            "5. 查询教育部学科评估结果，填入discipline_ranking",
            "6. 从学校教务处网站获取转专业政策",
        ],
    }


# ============================================================================
# Main entry point
# ============================================================================

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Multi-source school data collector for Gaokao volunteer advisor."
    )
    parser.add_argument(
        "--phase",
        choices=["1", "2", "3", "all"],
        default="all",
        help="Collection phase: 1=fill codes+websites, 2=enrich A/B tier, 3=gap report, all=1+2+3",
    )
    parser.add_argument(
        "--input",
        default=str(ROOT / "data_processed" / "yunnan_92_schools.json"),
        help="Path to the school master list JSON.",
    )
    parser.add_argument(
        "--output",
        help="Output path for updated master list (defaults to --input).",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        return 1

    output_path = Path(args.output) if args.output else input_path

    data = load_master_list(input_path)
    schools: list[dict[str, Any]] = data.get("schools", [])
    if not schools:
        print("Error: no schools found in master list", file=sys.stderr)
        return 1

    print(f"Loaded {len(schools)} schools from {input_path}")
    results: list[dict[str, Any]] = []

    # Phase 1
    if args.phase in ("1", "all"):
        print("\n=== Phase 1: Fill missing codes and websites ===")
        r1a = phase1_fill_codes(schools)
        print(f"  Codes updated: {r1a['updated']}, still missing: {r1a['still_missing']}")

        r1b = phase1_fill_websites(schools)
        print(f"  Official websites updated: {r1b['updated_official']}, still missing: {r1b['still_missing_official']}")
        print(f"  Admission websites updated: {r1b['updated_admission']}, still missing: {r1b['still_missing_admission']}")

        search_plan = phase1_generate_search_plan(schools)
        print(f"  Search tasks generated: {len(search_plan)}")

        results.extend([r1a, r1b])

        # Save search plan
        plan_path = output_path.parent / "search_plan_phase1.json"
        write_json(plan_path, {"tasks": search_plan})
        print(f"  Search plan saved to: {plan_path}")

    # Phase 2
    if args.phase in ("2", "all"):
        print("\n=== Phase 2: Enrich A/B tier schools ===")
        r2 = phase2_enrich_ab_tier(schools)
        print(f"  Schools with enrichment tasks: {r2['enriched_count']}")

        enrichment_path = output_path.parent / "enrichment_plan_phase2.json"
        write_json(enrichment_path, r2)
        print(f"  Enrichment plan saved to: {enrichment_path}")

        results.append(r2)

    # Phase 3
    if args.phase in ("3", "all"):
        print("\n=== Phase 3: Gap report ===")
        r3 = phase3_gap_report(schools)
        print(f"  Schools complete (Layer 1): {r3['complete_schools_layer1']}/{r3['total_schools']} ({r3['completeness_pct']}%)")
        print(f"  Codes still missing: {r3['codes_still_missing']}")
        print(f"  Official websites still missing: {r3['websites_still_missing']}")
        print(f"  Admission sites still missing: {r3['admission_sites_still_missing']}")

        gap_path = output_path.parent / "gap_report_phase3.json"
        write_json(gap_path, r3)
        print(f"  Gap report saved to: {gap_path}")

        results.append(r3)

    # Update metadata and save
    data["meta"]["data_completeness"] = "Layer1_basic_with_gaps"
    data["meta"]["last_collection_run"] = time.strftime("%Y-%m-%d")
    data["meta"]["collection_results"] = {
        "phases_run": args.phase,
        "codes_still_missing": sum(
            1 for s in schools
            if s.get("university_code") == "TBD" or not s.get("university_code")
        ),
        "websites_still_missing": sum(
            1 for s in schools if not s.get("official_website")
        ),
    }

    save_master_list(data, output_path)
    print(f"\nUpdated master list saved to: {output_path}")
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
