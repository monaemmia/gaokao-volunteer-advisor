#!/usr/bin/env python3
"""Batch test runner for Gaokao Advisor pipeline.

Runs multiple test cases through demo_pipeline and produces a consolidated report.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

# Ensure the decision_engine package is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from decision_engine.demo_pipeline import run_demo
from decision_engine.common import load_data

OUTPUT_DIR = Path(__file__).resolve().parent / "generated"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def color_text(text: str, color: str) -> str:
    """Add ANSI color codes (Windows compatible in modern terminals)."""
    codes = {
        "red": "\033[91m", "green": "\033[92m", "yellow": "\033[93m",
        "blue": "\033[94m", "magenta": "\033[95m", "cyan": "\033[96m",
        "reset": "\033[0m", "bold": "\033[1m",
    }
    return f"{codes.get(color, '')}{text}{codes['reset']}"


def run_single_case(case_path: Path) -> dict[str, Any] | None:
    """Run a single test case and return results."""
    try:
        case = load_data(case_path)
        result = run_demo(case, package=None)
        summary = result.get("summary", {})

        # Write result to output
        out_name = case_path.stem + "_result.json"
        out_path = OUTPUT_DIR / out_name
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        return {
            "case_file": case_path.name,
            "case_id": result.get("case_id"),
            "description": case.get("description", ""),
            "errors": [],
            "warnings": [],
            "result": result,
            "summary": summary,
            "output_file": str(out_path),
        }
    except Exception as e:
        return {
            "case_file": case_path.name,
            "case_id": None,
            "description": "",
            "errors": [str(e)],
            "warnings": [],
            "result": None,
            "summary": {},
            "output_file": None,
        }


def analyze_results(all_results: list[dict]) -> None:
    """Produce a comprehensive analysis report."""
    print("\n" + "=" * 90)
    print(color_text("  高考志愿填报插件 - 多维度批量测试报告", "bold"))
    print("=" * 90)

    total = len(all_results)
    passed = 0
    failed = 0
    errored = 0
    issues_found: list[dict] = []

    print(f"\n测试用例总数: {total}\n")

    for i, r in enumerate(all_results, 1):
        name = r["case_file"]
        desc = r.get("description", "")
        errors = r.get("errors", [])
        summary = r.get("summary", {})

        # Short description
        short_desc = desc[:60] + "..." if len(desc) > 60 else desc

        if errors:
            errored += 1
            status = color_text("ERROR", "red")
        elif summary.get("final_review_passed"):
            passed += 1
            status = color_text("PASS", "green")
        else:
            failed += 1
            status = color_text("FAIL", "yellow")

        print(f"  [{status}] {i:2d}. {name}")
        print(f"        {short_desc}")

        if errors:
            for e in errors:
                print(f"        {color_text('ERROR:', 'red')} {e}")
            continue

        # Summary details
        cv = summary.get("candidate_valid", "?")
        sv = summary.get("sources_valid", "?")
        excluded = summary.get("excluded_count", 0)
        safety = summary.get("safety_candidate_count", 0)
        manual = summary.get("manual_review_count", 0)
        blocking = summary.get("final_review_blocking_count", 0)
        plan_count = summary.get("plan_count", 0)
        unit_count = summary.get("admission_unit_count", 0)

        cv_str = color_text("✓", "green") if cv else color_text("✗", "red")
        sv_str = color_text("✓", "green") if sv else color_text("✗", "red")

        print(f"        考生:{cv_str} 来源:{sv_str} 单元:{unit_count} "
              f"排除:{excluded} 保底候选:{safety} 需复核:{manual} "
              f"阻塞:{blocking} 有效方案:{plan_count}")

        # Analyze issues
        result = r.get("result", {})

        # Check candidate validation warnings
        cv_result = result.get("candidate_validation", {})
        cv_warnings = cv_result.get("warnings", [])
        if cv_warnings:
            for w in cv_warnings[:3]:
                print(f"        {color_text('WARN:', 'yellow')} {w[:80]}")

        # Check blocking issues
        fr = result.get("final_review", {})
        blocking_issues = fr.get("blocking_issues", [])
        if blocking_issues:
            for bi in blocking_issues[:3]:
                print(f"        {color_text('BLOCK:', 'red')} {str(bi)[:80]}")

        # Check for unit schema errors
        schema_errors = result.get("unit_schema_errors", {})
        if schema_errors:
            for k, v in schema_errors.items():
                if v:
                    print(f"        {color_text('SCHEMA:', 'red')} {k}: {v[0] if isinstance(v, list) else v}")

        # Check plan schema errors
        plan = result.get("volunteer_plan", {})
        plan_errors = plan.get("schema_errors", [])
        if plan_errors:
            for pe in plan_errors[:2]:
                print(f"        {color_text('PLAN ERR:', 'red')} {str(pe)[:80]}")

        # Track issues
        if cv_warnings:
            issues_found.append({
                "case": name,
                "type": "candidate_warning",
                "details": cv_warnings[:3],
            })
        if blocking_issues:
            issues_found.append({
                "case": name,
                "type": "blocking_issue",
                "details": blocking_issues,
            })
        if plan_errors:
            issues_found.append({
                "case": name,
                "type": "plan_schema_error",
                "details": plan_errors[:2],
            })

        # KB gap check
        kb_gaps = summary.get("major_exit_kb_gap_count", 0)
        if kb_gaps > 0:
            print(f"        {color_text('KB GAP:', 'magenta')} {kb_gaps}个专业出口有知识库缺口")

        # Volatility check
        vol_count = summary.get("volatile_unit_note_count", 0)
        if vol_count > 0:
            print(f"        {color_text('VOLATILE:', 'cyan')} {vol_count}个单元存在大小年波动")

        print()

    # Summary statistics
    print("=" * 90)
    print(color_text("  汇总统计", "bold"))
    print("=" * 90)
    print(f"  通过 (final_review_passed=true): {color_text(str(passed), 'green')}")
    print(f"  未通过 (final_review_passed=false): {color_text(str(failed), 'yellow')}")
    print(f"  运行错误: {color_text(str(errored), 'red') if errored else '0'}")
    print(f"  总计: {total}")

    success_rate = passed / total * 100 if total > 0 else 0
    print(f"  通过率: {success_rate:.1f}%")

    # Analyze by category
    print(f"\n{color_text('  维度分析', 'bold')}")
    print("  " + "-" * 80)

    # Count issues by type
    issue_types: dict[str, int] = {}
    for issue in issues_found:
        t = issue["type"]
        issue_types[t] = issue_types.get(t, 0) + 1

    for itype, count in issue_types.items():
        print(f"  {itype}: {count} 个案例")

    # Check specific dimensions
    dims = [
        ("高分+名校导向", "high_score"),
        ("中等分数+城市导向", "city_first"),
        ("低分+专科", "vocational"),
        ("无偏好迷茫型", "confused"),
        ("色盲体检限制", "color_blindness"),
        ("新高考元年", "reform_first"),
        ("历史类+考公", "history_public"),
        ("信息错误+旧名称", "mismatch"),
        ("硬预算+民办排除", "hard_budget"),
        ("传统文理省", "traditional"),
        ("全都不匹配边缘", "all_mismatch"),
        ("普通家庭就业型", "ordinary"),
    ]

    print(f"\n{color_text('  各维度测试结果', 'bold')}")
    print("  " + "-" * 80)

    for dim_name, dim_key in dims:
        matching = [r for r in all_results if dim_key in (r.get("case_id") or "")]
        if matching:
            r = matching[0]
            summary = r.get("summary", {})
            errors = r.get("errors", [])
            if errors:
                print(f"  {dim_name:20s}: {color_text('ERROR', 'red')}")
            elif summary.get("final_review_passed"):
                print(f"  {dim_name:20s}: {color_text('PASS', 'green')} "
                      f"(排除{summary.get('excluded_count',0)}, "
                      f"保底{summary.get('safety_candidate_count',0)})")
            else:
                blocking = summary.get("final_review_blocking_count", 0)
                print(f"  {dim_name:20s}: {color_text('FAIL', 'yellow')} "
                      f"(阻塞{blocking}个)")

    # Cross-dimensional analysis
    print(f"\n{color_text('  跨维度发现', 'bold')}")
    print("  " + "-" * 80)

    all_results_ok = [r for r in all_results if not r.get("errors")]

    # 1. Safety unit coverage
    no_safety = [r for r in all_results_ok
                 if r.get("summary", {}).get("safety_candidate_count", 0) == 0
                 and r.get("summary", {}).get("admission_unit_count", 0) > 0]
    if no_safety:
        names = [r["case_file"] for r in no_safety]
        print(f"  无保底候选的案例 ({len(no_safety)}个):")
        for n in names:
            print(f"    - {n}")

    # 2. All excluded
    all_excluded = [r for r in all_results_ok
                    if r.get("summary", {}).get("excluded_count", 0) == r.get("summary", {}).get("admission_unit_count", 0)
                    and r.get("summary", {}).get("admission_unit_count", 0) > 0]
    if all_excluded:
        names = [r["case_file"] for r in all_excluded]
        print(f"  所有单元均被排除的案例 ({len(all_excluded)}个):")
        for n in names:
            print(f"    - {n}")

    # 3. KB gaps
    kb_gap_cases = [r for r in all_results_ok
                    if r.get("summary", {}).get("major_exit_kb_gap_count", 0) > 0]
    if kb_gap_cases:
        print(f"  有专业知识库缺口的案例 ({len(kb_gap_cases)}个):")
        for r in kb_gap_cases:
            print(f"    - {r['case_file']}: {r['summary']['major_exit_kb_gap_count']}个缺口")

    # 4. Volatility
    vol_cases = [r for r in all_results_ok
                 if r.get("summary", {}).get("volatile_unit_note_count", 0) > 0]
    if vol_cases:
        print(f"  存在大小年波动的案例 ({len(vol_cases)}个):")
        for r in vol_cases:
            print(f"    - {r['case_file']}: {r['summary']['volatile_unit_note_count']}个波动单元")

    # 5. Manual review items
    manual_cases = [(r, r.get("summary", {}).get("manual_review_count", 0))
                    for r in all_results_ok
                    if r.get("summary", {}).get("manual_review_count", 0) > 0]
    if manual_cases:
        print(f"  有需人工复核项的案例 ({len(manual_cases)}个):")
        for r, count in manual_cases:
            print(f"    - {r['case_file']}: {count}项需复核")

    # Output the report
    print(f"\n{color_text('  详细结果文件', 'bold')}")
    print("  " + "-" * 80)
    for r in all_results_ok:
        print(f"  {r['case_file']}: {r.get('output_file', 'N/A')}")

    print(f"\n{color_text('  测试完成', 'bold')}")
    print("=" * 90)


def main():
    sample_dir = Path(__file__).resolve().parent / "sample_cases"
    # Collect all case JSON files except the very large one
    case_files = sorted(sample_dir.glob("case_*.json"))
    # Skip the 88k-line vocational case (too large for batch)
    case_files = [f for f in case_files if "400_vocational" not in f.name]

    all_results = []
    for cf in case_files:
        print(f"Running: {cf.name}...", end=" ", flush=True)
        result = run_single_case(cf)
        if result:
            all_results.append(result)
            print(color_text("OK", "green"))
        else:
            all_results.append({
                "case_file": cf.name,
                "case_id": None,
                "description": "",
                "errors": ["Failed to run"],
                "warnings": [],
                "result": None,
                "summary": {},
                "output_file": None,
            })
            print(color_text("FAIL", "red"))

    analyze_results(all_results)


if __name__ == "__main__":
    main()
