"""Validate SourceDocument records against schema and governance rules.

Supports two modes:
- Inline validation: validates records embedded in a case JSON.
- Package cross-validation: additionally links inline records against a data
  package loaded with data_builder, reporting unresolved IDs, authority
  conflicts, and per-use coverage gaps.
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from .common import ROOT, add_io_args, list_from_payload, load_data, validate_schema, write_json


def _source_config() -> dict[str, Any]:
    return load_data(ROOT / "shared" / "config" / "source_priority.yaml")


def validate_source(source: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or _source_config()
    errors = validate_schema(source, "source_document")
    warnings: list[str] = []
    source_type = source.get("source_type")
    type_rule = (config.get("source_types") or {}).get(source_type, {})

    for field in type_rule.get("required_fields") or []:
        if source.get(field) in (None, "", []):
            errors.append(f"{field}: required by source_type {source_type}")

    default_authority = type_rule.get("default_authority")
    if default_authority and source.get("authority_level") != default_authority:
        warnings.append(
            f"authority_level: {source.get('authority_level')} differs from default {default_authority} for {source_type}"
        )

    if source.get("authority_level") == "C" and source.get("allowed_uses"):
        disallowed = [
            use
            for use in source.get("allowed_uses") or []
            if use not in {"collection_lead", "candidate_explanation"}
        ]
        if disallowed:
            errors.append(f"allowed_uses: C-level sources cannot support {', '.join(disallowed)}")

    if source.get("raw_file_path") and not source.get("checksum"):
        errors.append("checksum: required when raw_file_path is present")

    if source.get("source_status") == "conflicted" and not source.get("conflict_sources"):
        warnings.append("conflict_sources: recommended when source_status is conflicted")

    if source.get("source_status") in {"stale", "unverified"} and "final_plan" in (source.get("allowed_uses") or []):
        errors.append("allowed_uses: stale or unverified source cannot be used for final_plan")

    return {
        "source_id": source.get("source_id"),
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
    }


def validate_sources(sources: list[dict[str, Any]]) -> dict[str, Any]:
    config = _source_config()
    results = [validate_source(source, config) for source in sources]
    return {
        "valid": all(item["valid"] for item in results),
        "source_count": len(results),
        "results": results,
    }


def validate_sources_with_package(
    case_payload: dict[str, Any],
    package: dict[str, Any],
) -> dict[str, Any]:
    """Validate inline sources AND cross-check against a data package.

    Runs individual source schema/governance validation on all resolved records,
    then adds package cross-validation results (unresolved IDs, authority
    conflicts, use-coverage gaps).
    """
    from .source_linker import validate_case_against_package

    xref = validate_case_against_package(case_payload, package)
    resolved_sources = xref["link_result"]["resolved_sources"]

    inline_validation = validate_sources(resolved_sources)

    combined_valid = inline_validation["valid"] and xref["valid"]

    return {
        "valid": combined_valid,
        "source_count": inline_validation["source_count"],
        "results": inline_validation["results"],
        "package_xref": xref,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate SourceDocument records.")
    add_io_args(parser)
    parser.add_argument(
        "--package-manifest",
        help="Optional path to a data package manifest.json. When provided, cross-validates case sources against the package.",
    )
    args = parser.parse_args()

    payload = load_data(args.input)

    if args.package_manifest:
        from .data_builder import load_package
        package = load_package(args.package_manifest)
        result = validate_sources_with_package(payload, package)
    else:
        sources = list_from_payload(payload, "source_documents")
        result = validate_sources(sources)

    if args.output:
        write_json(args.output, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
