---
name: gaokao-source-governance
description: "Source governance and evidence management for Gaokao planning. Use when Codex needs to classify official and third-party sources, decide whether data may support hard admission rules, create source_document records, bind source_ids to claims, or prevent unofficial data from being used as final evidence."
---

# Gaokao Source Governance

## Role

Decide whether a source can be used and how it should be recorded. Hard constraints require A0/A1 evidence.
When a data package exists for the planning year, cross-validate case sources against it to detect missing IDs, authority conflicts, and use-coverage gaps.

## Workflow

1. Identify source publisher, year, province, school, document type, and retrieval path.
2. Classify authority level with `source_priority.yaml`.
3. Decide allowed uses: hard rule, supporting context, cross-check only, or lead only.
4. Create or update a `source_document` record.
5. Validate source records with the deterministic script when records are available.
6. If a data package exists for the planning year, run package cross-validation.
7. Flag conflicts, stale year, unverifiable claims, and third-party-only evidence.

## Script Entries

### Inline source validation only

```powershell
python -m decision_engine.validate_source --input <case-or-source-json> --output <validation-json>
```

### Inline validation + data package cross-check (recommended when a package exists)

```powershell
python -m decision_engine.validate_source \
  --input <case-or-source-json> \
  --package-manifest data/{year}/{province}/manifest.json \
  --output <validation-json>
```

Package cross-check additionally reports:
- `unresolved_ids` — source_ids referenced in the case but not found in either inline records or the package
- `verified_by_package` — inline records confirmed by the package
- `inline_only_ids` — inline records not yet in the package
- `package_only_ids` — package sources not referenced by the case
- `authority_conflicts` — authority_level or source_status mismatches between inline and package
- Per-use coverage: which downstream uses (hard_constraints, final_plan, low_risk, etc.) are covered by resolved sources

Use the script before downstream skills rely on `source_id`, `authority_level`, `allowed_uses`, or `source_status`.
Treat any `unresolved_ids` as a blocker for hard constraints and final plan evidence.

## Source Resolution Logic (source_linker)

The linker resolves sources from three paths:
- **inline + package**: source_id is in both → use inline record, confirm match with package
- **inline only**: source_id is in case but not in package → accepted but flag as unverified against package
- **package only**: source_id is in package but not referenced by case → informational, not an error
- **unresolved**: source_id referenced in case but not in either → blocking

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/config/source_priority.yaml` | Authority levels, allowed uses, conflict rules |
| `../../shared/schemas/source_document.schema.json` | SourceDocument schema |
| `../../shared/schemas/data_package_manifest.schema.json` | Data package manifest schema |
| `../../shared/references/source_governance.md` | Source governance narrative rules |
| `../../shared/references/decision_engine_usage.md` | All script commands including package validation |
| `../../decision_engine/validate_source.py` | Inline + package validation script |
| `../../decision_engine/source_linker.py` | Source resolution and cross-validation logic |
| `../../decision_engine/data_builder.py` | Data package loader |

## Boundaries

Do not parse full admission plans or generate recommendations. Return source usability and evidence requirements.
Do not modify the data package `manifest.json` or `source_index.json`; those are managed by `gaokao-annual-data-builder`.
