#!/usr/bin/env python3
"""Fix all test case JSON files to have valid schema-compliant values.

Issues fixed:
1. Add university_name and major_name to source_documents of type major_admission_line
2. Fix risk_preference values to match schema enum
"""
import json
from pathlib import Path

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_cases"

RISK_MAP = {
    "能承受一定风险": "均衡",
    "极度稳健": "保守",
    "不确定": "未知",
    "均衡偏激进": "均衡",
}

FILES_TO_FIX = [
    "case_high_score_school_first.json",
    "case_city_first_shenzhen.json",
    "case_low_score_vocational.json",
    "case_confused_candidate.json",
    "case_color_blindness.json",
    "case_new_gaokao_first_year.json",
    "case_history_public_sector.json",
    "case_exam_model_mismatch.json",
    "case_hard_budget_private.json",
    "case_traditional_province_mining.json",
    "case_all_mismatched_units.json",
]


def fix_file(filepath: Path) -> list[str]:
    changes = []
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Fix risk_preference
    candidate = data.get("candidate_profile", {})
    old_risk = candidate.get("risk_preference", "")
    if old_risk in RISK_MAP:
        new_risk = RISK_MAP[old_risk]
        candidate["risk_preference"] = new_risk
        changes.append(f"risk_preference: '{old_risk}' -> '{new_risk}'")

    # Fix source_documents: add university_name and major_name for major_admission_line
    for src in data.get("source_documents", []):
        if src.get("source_type") == "major_admission_line":
            if "university_name" not in src or src.get("university_name") is None:
                src["university_name"] = "多所样例高校"
                changes.append(f"source {src['source_id']}: added university_name")
            if "major_name" not in src or src.get("major_name") is None:
                src["major_name"] = "多个样例专业"
                changes.append(f"source {src['source_id']}: added major_name")

    # Fix admission_units: ensure charter_source is a string or null (not missing)
    for unit in data.get("admission_units", []):
        if "charter_source" not in unit:
            pass  # already uses null in most

    if changes:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"  Fixed {filepath.name}: {len(changes)} changes")
        for c in changes:
            print(f"    - {c}")
    else:
        print(f"  Skipped {filepath.name}: no changes needed")

    return changes


def main():
    print("Fixing test case files...\n")
    total = 0
    for filename in FILES_TO_FIX:
        path = SAMPLE_DIR / filename
        if path.exists():
            changes = fix_file(path)
            total += len(changes)
        else:
            print(f"  MISSING: {filename}")
    print(f"\nTotal changes: {total}")


if __name__ == "__main__":
    main()
