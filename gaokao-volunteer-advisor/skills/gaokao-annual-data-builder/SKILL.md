---
name: gaokao-annual-data-builder
description: "Annual data-building workflow for Gaokao volunteer planning. Use when Codex needs to collect, save, parse, and structure yearly provincial policies, admission plans, charters, score distributions, filing lines, major admission lines, and other current-year data before individual candidate planning."
---

# Gaokao Annual Data Builder

## Role

Build the annual dynamic data layer for a specific (year, province, subject_category, batch) scope.
Preserve raw files, parsed text, structured records, source metadata, and package indexes.
Output a machine-readable data package that other skills consume.

## Directory Layout

```
data/{year}/{province_code}/
  manifest.json                  # DataPackageManifest — package entry point
  sources/                       # One SourceDocument JSON per collected source
    src_*.json
  raw/                           # Original files (PDF, XLSX, HTML, image)
    *.pdf / *.xlsx / ...
  parsed/                        # Parsed text and structured JSON
    *.txt / *.json
    tables/                      # Extracted tables as CSV
      *.csv
  indexes/
    source_index.json            # Aggregated lightweight index of all sources
    admission_units_index.json   # Unit-level source coverage map
```

## Workflow

1. Confirm target year, province, batch, and subject_category with the user.
2. Create `data/{year}/{province_code}/` directory and initialize `manifest.json` with `status: building`.
3. For each required data type (province_policy → admission_plan → score_distribution → filing_line → major_admission_line → charter → university_profile → employment_report):
   a. Collect raw file, save under `raw/`, compute SHA-256 checksum.
   b. Parse to plain text or structured JSON, save under `parsed/`.
   c. Extract tables used for decisions, save as CSV under `parsed/tables/`.
   d. Write a SourceDocument record under `sources/src_{type}_{scope}_{year}_{slug}.json`.
4. Build `indexes/source_index.json` aggregating all source entries.
5. Build `indexes/admission_units_index.json` mapping unit_ids to source IDs.
6. Update `manifest.json`: fill `source_ids`, `completeness`, `gaps`, `manual_review_required`; set `status: partial` or `status: complete`.
7. Run validation script to confirm schemas pass.

## Validation Script

```bash
# Validate the data package
python -m decision_engine.data_builder --manifest data/2025/yunnan/manifest.json

# Save validation report
python -m decision_engine.data_builder --manifest data/2025/yunnan/manifest.json \
  --output evaluations/generated/data_package_validation.json

# List sources authorized for a specific use
python -m decision_engine.data_builder --manifest data/2025/yunnan/manifest.json \
  --use hard_constraints
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/data_package_manifest.schema.json` | Manifest schema |
| `../../shared/schemas/source_document.schema.json` | SourceDocument schema |
| `../../shared/schemas/admission_unit.schema.json` | Admission unit schema |
| `../../shared/schemas/province_rule.schema.json` | Province adapter schema |
| `../../shared/config/source_priority.yaml` | Authority levels, allowed uses, conflict rules |
| `../../shared/config/province_adapters/{province}.yaml` | Province-specific rules |
| `../../shared/references/annual_data_build_guide.md` | Detailed build guide |
| `../../shared/references/source_governance.md` | Source governance rules |
| `../../decision_engine/data_builder.py` | Load and validate script |

## Source ID Format

```
src_{source_type}_{province_code}_{year}_{slug}
```

Examples:
- `src_province_policy_yunnan_2025_gaokao`
- `src_admission_plan_yunnan_2025_batch1_li`
- `src_filing_line_yunnan_2025_batch1_li`

## Required Data Types by Downstream Use

| Downstream Use | Required Source Types |
|----------------|----------------------|
| hard_constraints | province_policy, admission_plan |
| final_plan | admission_plan, score_distribution |
| low_risk / risk_ranking | score_distribution, filing_line, major_admission_line |
| university_profile | university_profile |
| major_exit | employment_report |
| career_path | employment_report |

## Completeness and Gap Rules

- `completeness` fields must be set for every data type in scope.
- Any `missing` completeness entry must appear in `gaps` with the correct `impact`.
- `blocks_hard_filter` or `blocks_final_plan` gaps must be noted in `manual_review_required`.
- A package with `status: complete` must have no `missing` entries for hard_constraints or final_plan types.

## Governance Constraints

- Raw file must be saved before writing SourceDocument. Never write a SourceDocument without `raw_file_path` if the file is available.
- Checksum (SHA-256) is required for all locally stored files.
- C-level sources (third_party_platform, forum_social) may only be used as `collection_lead`; they cannot enter `source_ids` for any A1/B1/B2 use.
- Source status must be one of: current / verified_historical / stale / conflicted / unverified / archived.
- Stale or unverified sources must appear in `manual_review_required`.

## Boundaries

Do not generate individual volunteer plans. This skill prepares reusable annual data consumed by other skills.
Do not modify `candidate_profile` records; candidate data is managed by `gaokao-candidate-profiler`.
