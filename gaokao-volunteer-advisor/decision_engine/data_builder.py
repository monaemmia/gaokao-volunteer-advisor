"""Load and validate a Gaokao annual data package from a manifest file.

Usage:
    python -m decision_engine.data_builder --manifest data/2025/yunnan/manifest.json
    python -m decision_engine.data_builder --manifest data/2025/yunnan/manifest.json --output evaluations/generated/data_package_validation.json
    python -m decision_engine.data_builder --manifest data/2025/yunnan/manifest.json --use hard_constraints
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .common import load_data, validate_schema, write_json


# Required source types per downstream use.
_USE_REQUIREMENTS: dict[str, list[str]] = {
    "hard_constraints": ["province_policy", "admission_plan", "admission_charter"],
    "final_plan":       ["province_policy", "admission_plan", "admission_charter", "score_distribution"],
    "low_risk":         ["score_distribution", "filing_line"],
    "risk_ranking":     ["score_distribution", "filing_line", "major_admission_line"],
    "university_profile": ["university_profile"],
    "major_exit":       ["employment_report"],
    "career_path":      ["employment_report"],
}

# Completeness values that count as "present".
_PRESENT = {"complete", "partial"}
_STRICT_COMPLETE_USES = {"hard_constraints", "final_plan"}
_GAP_IMPACTS_BY_USE = {
    "hard_constraints": {"blocks_hard_filter"},
    "final_plan": {"blocks_hard_filter", "blocks_final_plan"},
    "risk_ranking": {"blocks_risk_ranking"},
}


def load_package(manifest_path: str | Path) -> dict[str, Any]:
    """Load manifest, source index, and all SourceDocument records."""
    manifest_path = Path(manifest_path)
    manifest = load_data(manifest_path)
    pkg_dir = manifest_path.parent

    source_index_path = manifest.get("source_index_path")
    source_index: dict[str, Any] = {}
    if source_index_path:
        idx_path = pkg_dir / source_index_path
        if idx_path.exists():
            source_index = load_data(idx_path)

    units_index_path = manifest.get("admission_units_index_path")
    units_index: dict[str, Any] = {}
    if units_index_path:
        ui_path = pkg_dir / units_index_path
        if ui_path.exists():
            units_index = load_data(ui_path)

    sources: list[dict[str, Any]] = []
    for entry in source_index.get("sources") or []:
        file_rel = entry.get("file")
        if file_rel:
            src_path = pkg_dir / file_rel
            if src_path.exists():
                sources.append(load_data(src_path))

    package = {
        "manifest": manifest,
        "source_index": source_index,
        "units_index": units_index,
        "sources": sources,
    }
    package["validation_report"] = validate_package(package)
    return package


def _source_types_present(sources: list[dict[str, Any]]) -> set[str]:
    return {
        source_type
        for source_type in (src.get("source_type") for src in sources)
        if isinstance(source_type, str) and source_type
    }


def _use_blocking_gaps(gaps: list[dict[str, Any]], use: str) -> list[str]:
    impacts = _GAP_IMPACTS_BY_USE.get(use, set())
    return [
        str(gap.get("gap_type"))
        for gap in gaps
        if gap.get("impact") in impacts and gap.get("gap_type")
    ]


def validate_package(package: dict[str, Any]) -> dict[str, Any]:
    """Validate a loaded data package and return a structured report."""
    manifest: dict[str, Any] = package.get("manifest") or {}
    sources: list[dict[str, Any]] = package.get("sources") or []

    errors: list[str] = []
    warnings: list[str] = []
    source_results: list[dict[str, Any]] = []

    # 1. Validate manifest schema.
    manifest_errors = validate_schema(manifest, "data_package_manifest")
    errors.extend(f"manifest: {e}" for e in manifest_errors)

    # 2. Validate each SourceDocument record.
    for src in sources:
        src_id = src.get("source_id", "<unknown>")
        src_errors = validate_schema(src, "source_document")
        source_results.append({
            "source_id": src_id,
            "valid": len(src_errors) == 0,
            "errors": src_errors,
        })
        errors.extend(f"source {src_id}: {e}" for e in src_errors)

    # 3. Check manifest source_ids match loaded sources.
    declared_ids = set(manifest.get("source_ids") or [])
    loaded_ids = {s.get("source_id") for s in sources}
    missing_in_files = declared_ids - loaded_ids
    extra_in_files = loaded_ids - declared_ids
    for sid in sorted(missing_in_files):
        warnings.append(f"source_id '{sid}' declared in manifest but no file loaded")
    for sid in sorted(extra_in_files):
        warnings.append(f"source file loaded for '{sid}' but not listed in manifest source_ids")

    # 4. Completeness checks.
    completeness: dict[str, str] = manifest.get("completeness") or {}
    completeness_issues: list[str] = []
    for coverage_type, status in completeness.items():
        if status == "missing":
            completeness_issues.append(f"{coverage_type}: missing")
        elif status == "partial":
            completeness_issues.append(f"{coverage_type}: partial")

    # 5. Gap impact summary.
    gaps: list[dict[str, Any]] = manifest.get("gaps") or []
    blocking_gaps = [g for g in gaps if g.get("impact") in {"blocks_hard_filter", "blocks_final_plan", "blocks_risk_ranking"}]

    # 6. Use-readiness check.
    source_types_present = _source_types_present(sources)
    use_readiness: dict[str, Any] = {}
    for use, required_types in _USE_REQUIREMENTS.items():
        missing_types = [t for t in required_types if t not in source_types_present]
        incomplete_types = [
            t
            for t in required_types
            if completeness.get(t) not in ({"complete"} if use in _STRICT_COMPLETE_USES else _PRESENT)
        ]
        stale_or_unverified_types = sorted({
            str(src.get("source_type"))
            for src in sources
            if src.get("source_type") in required_types
            and use in (src.get("allowed_uses") or [])
            and src.get("source_status") in {"stale", "unverified"}
        })
        blocking_gap_types = _use_blocking_gaps(gaps, use)
        use_readiness[use] = {
            "ready": not (missing_types or incomplete_types or stale_or_unverified_types or blocking_gap_types),
            "missing_source_types": missing_types,
            "incomplete_source_types": incomplete_types,
            "stale_or_unverified_source_types": stale_or_unverified_types,
            "blocking_gap_types": blocking_gap_types,
        }

    # 7. Stale / unverified source warnings.
    for src in sources:
        status = src.get("source_status")
        if status in {"stale", "unverified"}:
            warnings.append(f"source '{src.get('source_id')}' has status '{status}'")
        if src.get("confidence_level") == "low":
            warnings.append(f"source '{src.get('source_id')}' has low confidence")

    # 8. Manual review items.
    manual_review = manifest.get("manual_review_required") or []

    package_valid = len(errors) == 0

    return {
        "package_id": manifest.get("package_id"),
        "year": manifest.get("year"),
        "province": manifest.get("province"),
        "subject_category": manifest.get("subject_category"),
        "batch": manifest.get("batch"),
        "status": manifest.get("status"),
        "valid": package_valid,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "source_count": len(sources),
        "source_results": source_results,
        "completeness": completeness,
        "completeness_issues": completeness_issues,
        "blocking_gaps": [g.get("gap_type") for g in blocking_gaps],
        "use_readiness": use_readiness,
        "manual_review_required": manual_review,
    }


def get_sources_for_use(package: dict[str, Any], use: str) -> list[dict[str, Any]]:
    """Return SourceDocument records authorized for a given downstream use."""
    sources: list[dict[str, Any]] = package.get("sources") or []
    return [s for s in sources if use in (s.get("allowed_uses") or [])]


def get_source_by_id(package: dict[str, Any], source_id: str) -> dict[str, Any] | None:
    for src in package.get("sources") or []:
        if src.get("source_id") == source_id:
            return src
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Load and validate a Gaokao annual data package.")
    parser.add_argument("--manifest", required=True, help="Path to the package manifest.json.")
    parser.add_argument("--output", help="Optional output JSON path for the validation report.")
    parser.add_argument("--use", help="Print sources authorized for this use (e.g. hard_constraints).")
    args = parser.parse_args()

    package = load_package(args.manifest)
    report = validate_package(package)

    if args.use:
        authorized = get_sources_for_use(package, args.use)
        print(f"\nSources authorized for use '{args.use}' ({len(authorized)} found):")
        for src in authorized:
            print(f"  [{src.get('authority_level')}] {src.get('source_id')} — {src.get('source_title')}")

    if args.output:
        write_json(args.output, report)
        print(f"\nValidation report written to {args.output}")
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))

    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
