"""Bridge between case-embedded source_documents and a data package source_index.

Three resolution modes:
- inline-only: case has full SourceDocument records, no package provided
- package-lookup: case's source_ids are looked up in the package
- hybrid: inline records take precedence; package fills remaining references

Outputs a LinkResult with resolved sources, unresolved IDs, use-coverage, and
authority conflicts between inline and package records.
"""

from __future__ import annotations

from typing import Any

from .common import load_data, list_from_payload


# Downstream uses that require at least one source in allowed_uses.
TRACKED_USES = [
    "hard_constraints",
    "final_plan",
    "low_risk",
    "major_exit",
    "university_profile",
    "city_industry",
    "career_path",
    "candidate_explanation",
]


def _extract_referenced_ids(case_payload: dict[str, Any]) -> set[str]:
    """Collect every source_id string referenced anywhere in the case."""
    ids: set[str] = set()

    for src in list_from_payload(case_payload, "source_documents"):
        sid = src.get("source_id")
        if isinstance(sid, str) and sid:
            ids.add(sid)

    for unit in list_from_payload(case_payload, "admission_units"):
        for sid in unit.get("source_ids") or []:
            if isinstance(sid, str) and sid:
                ids.add(sid)
        for field in ("official_plan_source", "charter_source"):
            val = unit.get(field)
            if isinstance(val, str) and val:
                ids.add(val)

    plan = case_payload.get("volunteer_plan")
    if isinstance(plan, dict):
        for sid in plan.get("source_ids") or []:
            if isinstance(sid, str) and sid:
                ids.add(sid)
        for option in plan.get("plans") or []:
            for volunteer in option.get("volunteers") or []:
                for sid in volunteer.get("source_ids") or []:
                    if isinstance(sid, str) and sid:
                        ids.add(sid)

    return ids


def _package_sources(package: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Build a {source_id: record} map from a loaded package."""
    result: dict[str, dict[str, Any]] = {}
    for src in package.get("sources") or []:
        sid = src.get("source_id")
        if isinstance(sid, str) and sid:
            result[sid] = src
    # Also cover lightweight index entries for IDs whose full records failed to load.
    for entry in (package.get("source_index") or {}).get("sources") or []:
        sid = entry.get("source_id")
        if sid and sid not in result:
            result[sid] = entry
    return result


def link_sources(
    case_payload: dict[str, Any],
    package: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolve all source references from a case against an optional data package.

    Returns a dict with:
      resolved_sources      – full SourceDocument-like records (inline wins over package)
      resolved_ids          – sorted list of resolved source_ids
      unresolved_ids        – source_ids referenced in case but found nowhere
      inline_only_ids       – referenced inline, not present in package
      package_only_ids      – in package, not referenced by case (informational)
      verified_by_package   – referenced inline AND found in package (cross-checked)
      authority_conflicts   – inline vs package discrepancies in authority_level or source_status
      use_coverage          – per-use coverage based on resolved sources
      has_gaps              – True if unresolved_ids is non-empty
    """
    inline_map: dict[str, dict[str, Any]] = {
        src["source_id"]: src
        for src in list_from_payload(case_payload, "source_documents")
        if isinstance(src.get("source_id"), str)
    }
    referenced_ids = _extract_referenced_ids(case_payload)
    pkg_map = _package_sources(package) if package else {}

    resolved: dict[str, dict[str, Any]] = {}
    for sid in referenced_ids:
        if sid in inline_map:
            resolved[sid] = inline_map[sid]
        elif sid in pkg_map:
            resolved[sid] = pkg_map[sid]

    unresolved_ids = sorted(referenced_ids - set(resolved))
    inline_only_ids = sorted(sid for sid in inline_map if not pkg_map or sid not in pkg_map)
    package_only_ids = sorted(pkg_map.keys() - referenced_ids)
    verified_by_package = sorted(sid for sid in inline_map if pkg_map and sid in pkg_map)

    # Detect authority/status conflicts between inline and package records.
    conflicts: list[dict[str, str]] = []
    for sid in verified_by_package:
        inline = inline_map[sid]
        pkg = pkg_map[sid]
        for field in ("authority_level", "source_status"):
            iv = inline.get(field)
            pv = pkg.get(field)
            if iv and pv and iv != pv:
                conflicts.append({
                    "source_id": sid,
                    "field": field,
                    "inline_value": str(iv),
                    "package_value": str(pv),
                })

    # Use-coverage: which downstream uses are covered by at least one resolved source?
    use_coverage: dict[str, Any] = {}
    for use in TRACKED_USES:
        covering = [
            src.get("source_id")
            for src in resolved.values()
            if use in (src.get("allowed_uses") or [])
        ]
        use_coverage[use] = {
            "covered": len(covering) > 0,
            "source_count": len(covering),
            "source_ids": sorted(s for s in covering if s),
        }

    # Package-level use readiness (independent of case sources).
    package_use_readiness: dict[str, Any] = {}
    if package:
        pkg_manifest: dict[str, Any] = package.get("manifest") or {}
        package_use_readiness = (
            (package.get("validation_report") or {}).get("use_readiness") or {}
        )

    return {
        "resolved_count": len(resolved),
        "resolved_ids": sorted(resolved),
        "resolved_sources": list(resolved.values()),
        "unresolved_ids": unresolved_ids,
        "inline_only_ids": inline_only_ids,
        "package_only_ids": package_only_ids,
        "verified_by_package": verified_by_package,
        "authority_conflicts": conflicts,
        "use_coverage": use_coverage,
        "package_use_readiness": package_use_readiness,
        "has_gaps": len(unresolved_ids) > 0,
    }


def check_use_coverage(
    link_result: dict[str, Any],
    use: str,
) -> bool:
    """Return True if resolved sources cover the given use."""
    return (link_result.get("use_coverage") or {}).get(use, {}).get("covered", False)


def validate_case_against_package(
    case_payload: dict[str, Any],
    package: dict[str, Any],
) -> dict[str, Any]:
    """Full cross-validation: link sources + check coverage + report package gaps."""
    link = link_sources(case_payload, package)
    manifest: dict[str, Any] = package.get("manifest") or {}
    pkg_gaps: list[dict[str, Any]] = manifest.get("gaps") or []
    blocking_gap_types = [g.get("gap_type") for g in pkg_gaps if g.get("impact") in {"blocks_hard_filter", "blocks_final_plan"}]

    blocking_issues: list[str] = []
    warnings: list[str] = []

    if link["unresolved_ids"]:
        for sid in link["unresolved_ids"]:
            blocking_issues.append(f"source_id '{sid}' 在 case 中引用但在内嵌记录和数据包中均未找到。")

    if link["authority_conflicts"]:
        for c in link["authority_conflicts"]:
            warnings.append(
                f"source '{c['source_id']}' 字段 '{c['field']}' 内嵌值 '{c['inline_value']}' 与数据包值 '{c['package_value']}' 不一致。"
            )

    for use in ("hard_constraints", "final_plan"):
        if not check_use_coverage(link, use):
            blocking_issues.append(f"解析后的来源不覆盖 '{use}'，无法进入该阶段。")

    for gap_type in blocking_gap_types:
        warnings.append(f"数据包存在阻断性缺口：{gap_type}")

    pkg_status = manifest.get("status")
    if pkg_status == "building":
        blocking_issues.append("数据包状态为 building，尚未完成采集。")
    elif pkg_status == "stale":
        blocking_issues.append("数据包状态为 stale，请先更新数据包。")
    elif pkg_status == "partial":
        warnings.append("数据包状态为 partial，部分资料缺失，建议在完整包上运行最终方案。")

    return {
        "valid": len(blocking_issues) == 0,
        "blocking_issues": blocking_issues,
        "warnings": warnings,
        "link_result": link,
        "package_id": manifest.get("package_id"),
        "package_status": pkg_status,
    }
