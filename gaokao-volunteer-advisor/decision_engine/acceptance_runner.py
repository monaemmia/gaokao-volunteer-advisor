"""Acceptance test runner — validates that final recommendations meet requirements.

Unlike demo_pipeline (schema-only) and evaluation_runner (final-review mutations on
one case), this runner asserts recommendation-level properties across every sample
case against declarative expectations in evaluations/acceptance_expectations.json.

For every case that produces plans it ALWAYS enforces two safety invariants:
  - no S0 unit appears in any plan's volunteer order;
  - no `not_as_safety` unit occupies a 保 (safety) slot.

Per-case declared checks: detected_strategy, candidate_valid, source_valid,
final_review_passed, must_have_safety, rule_fired, excluded_units, min_platform,
upgrade_path_present, consensus_status, stakeholder_invariant.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

from .common import ROOT, load_data, write_json
from .demo_pipeline import run_demo
from .fit_scorer import score_units
from .hard_filter import evaluate_units
from .risk_ranker import rank_units

SAMPLE_DIR = ROOT / "evaluations" / "sample_cases"
EXPECTATIONS = ROOT / "evaluations" / "acceptance_expectations.json"


def _hard_by_id(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {r["unit_id"]: r for r in result.get("hard_filter_results") or []}


def _fit_by_id(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {r["unit_id"]: r for r in result.get("fit_scores") or []}


def _risk_by_id(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {r["unit_id"]: r for r in result.get("risk_results") or []}


def _add(checks: list[dict[str, Any]], name: str, ok: bool, detail: str = "") -> None:
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


# --- universal safety invariants (always enforced when plans exist) ----------

def _check_safety_invariants(result: dict[str, Any], checks: list[dict[str, Any]]) -> None:
    plans = (result.get("volunteer_plan") or {}).get("plans") or []
    hard_by_id = _hard_by_id(result)
    s0_hits, not_as_safety_in_safety = [], []
    for plan in plans:
        for vol in plan.get("volunteers") or []:
            if vol.get("admission_risk") == "S0":
                s0_hits.append(f"{plan.get('strategy_type')}:{vol.get('unit_id')}")
            # The documented invariant: a unit with hard-filter STATUS not_as_safety
            # must never occupy a 保 slot. (Advisory not_as_safety_reasons text on an
            # otherwise valid safety unit — e.g. charter-missing low-confidence — is fine.)
            if vol.get("category") == "保":
                if hard_by_id.get(vol.get("unit_id"), {}).get("status") == "not_as_safety":
                    not_as_safety_in_safety.append(f"{plan.get('strategy_type')}:{vol.get('unit_id')}")
    if plans:
        _add(checks, "invariant:no_S0_in_plans", not s0_hits, "; ".join(s0_hits))
        _add(checks, "invariant:no_not_as_safety_in_保", not not_as_safety_in_safety, "; ".join(not_as_safety_in_safety))


# --- candidate-centered invariant: stripping stakeholder data must not move S/T/分层 ---

def _check_stakeholder_invariant(case: dict[str, Any], result: dict[str, Any], checks: list[dict[str, Any]]) -> None:
    candidate = case["candidate_profile"]
    units = case.get("admission_units") or []

    def signature(cand: dict[str, Any]) -> list[tuple]:
        hr = evaluate_units(cand, units)
        rr = rank_units(cand, units, hr)
        by = {r["unit_id"]: r for r in rr}
        return sorted(
            (uid, r.get("admission_risk"), r.get("adjustment_risk"), r.get("can_be_safety"),
             r.get("can_be_stable"), r.get("can_be_rush"))
            for uid, r in by.items()
        )

    with_views = signature(candidate)
    stripped = copy.deepcopy(candidate)
    stripped.pop("stakeholder_views", None)
    stripped.pop("decision_dynamics", None)
    without_views = signature(stripped)
    ok = with_views == without_views
    detail = "" if ok else "影响人意见改变了 S/T/分层（违反考生为中心不变量）"
    _add(checks, "stakeholder_invariant:risk_unchanged", ok, detail)


# --- per-case declared checks ------------------------------------------------

def _evaluate_case(stem: str, expect: dict[str, Any]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    case = load_data(SAMPLE_DIR / f"{stem}.json")
    result = run_demo(case)

    _check_safety_invariants(result, checks)

    if "candidate_valid" in expect:
        _add(checks, "candidate_valid", result["candidate_validation"]["valid"] == expect["candidate_valid"],
             f"actual={result['candidate_validation']['valid']}")
    if "source_valid" in expect:
        _add(checks, "source_valid", result["source_validation"]["valid"] == expect["source_valid"],
             f"actual={result['source_validation']['valid']}")
    if "final_review_passed" in expect:
        actual = result["final_review"]["passed"]
        _add(checks, "final_review_passed", actual == expect["final_review_passed"], f"actual={actual}")

    if "detected_strategy" in expect:
        fits = result.get("fit_scores") or []
        actual = fits[0].get("detected_strategy") if fits else None
        _add(checks, f"detected_strategy={expect['detected_strategy']}",
             actual == expect["detected_strategy"], f"actual={actual}")

    if expect.get("must_have_safety"):
        n = sum(1 for r in result.get("risk_results") or [] if r.get("can_be_safety"))
        _add(checks, "must_have_safety", n >= 1, f"safety_count={n}")

    if "rule_fired" in expect:
        hb = _hard_by_id(result)
        for uid, rule in expect["rule_fired"].items():
            fired = any(rule in r for r in (hb.get(uid, {}).get("matched_rules") or []))
            _add(checks, f"rule_fired[{uid}]~{rule}", fired,
                 f"matched_rules={hb.get(uid, {}).get('matched_rules')}")

    if "excluded_units" in expect:
        hb = _hard_by_id(result)
        for uid, rule in expect["excluded_units"].items():
            r = hb.get(uid, {})
            ok = r.get("status") in {"exclude", "not_final_plan"} and any(rule in x for x in (r.get("matched_rules") or []))
            _add(checks, f"excluded[{uid}]~{rule}", ok, f"status={r.get('status')} rules={r.get('matched_rules')}")

    if "min_platform" in expect:
        fb = _fit_by_id(result)
        for uid, floor in expect["min_platform"].items():
            actual = (fb.get(uid, {}).get("scores") or {}).get("school_platform")
            ok = isinstance(actual, (int, float)) and actual >= floor
            _add(checks, f"min_platform[{uid}]>={floor}", ok, f"actual={actual}")

    if "upgrade_path_present" in expect:
        present = (result.get("volunteer_plan") or {}).get("upgrade_path_preview") is not None
        _add(checks, "upgrade_path_present", present == expect["upgrade_path_present"], f"actual={present}")

    if "consensus_status" in expect:
        # consensus_status is annotated per volunteer; collect first occurrence per unit
        status_by_unit: dict[str, str] = {}
        for plan in (result.get("volunteer_plan") or {}).get("plans") or []:
            for vol in plan.get("volunteers") or []:
                status_by_unit.setdefault(vol.get("unit_id"), vol.get("consensus_status"))
        for uid, want in expect["consensus_status"].items():
            actual = status_by_unit.get(uid)
            _add(checks, f"consensus[{uid}]={want}", actual == want, f"actual={actual}")

    if expect.get("stakeholder_invariant"):
        _check_stakeholder_invariant(case, result, checks)

    return checks


def run_acceptance() -> dict[str, Any]:
    spec = load_data(EXPECTATIONS)
    cases = spec.get("cases") or {}
    case_results = []
    for stem, expect in cases.items():
        checks = _evaluate_case(stem, expect)
        passed = all(c["ok"] for c in checks)
        case_results.append({
            "case": stem,
            "passed": passed,
            "check_count": len(checks),
            "failed_checks": [c for c in checks if not c["ok"]],
            "checks": checks,
        })
    total_checks = sum(c["check_count"] for c in case_results)
    failed_checks = sum(len(c["failed_checks"]) for c in case_results)
    return {
        "suite": "recommendation_acceptance",
        "passed": all(c["passed"] for c in case_results),
        "case_count": len(case_results),
        "total_checks": total_checks,
        "failed_check_count": failed_checks,
        "cases": case_results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run recommendation acceptance tests across sample cases.")
    parser.add_argument("--output", help="Optional output JSON path.")
    parser.add_argument("--verbose", action="store_true", help="Print every check, not just failures.")
    args = parser.parse_args()
    result = run_acceptance()

    # Human-readable summary
    print(f"\n推荐结果验收：{result['case_count']} 个案例，{result['total_checks']} 项检查，"
          f"失败 {result['failed_check_count']} 项 → {'通过 ✅' if result['passed'] else '未通过 ❌'}\n")
    for c in result["cases"]:
        mark = "✅" if c["passed"] else "❌"
        print(f"  {mark} {c['case']:<34} ({c['check_count']} 项)")
        shown = c["checks"] if args.verbose else c["failed_checks"]
        for chk in shown:
            m = "ok" if chk["ok"] else "FAIL"
            print(f"       [{m}] {chk['check']}  {chk['detail']}")

    if args.output:
        write_json(args.output, result)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
