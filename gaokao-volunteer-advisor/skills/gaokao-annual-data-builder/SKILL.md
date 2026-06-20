---
name: gaokao-annual-data-builder
description: "Annual data-building workflow for Gaokao volunteer planning. Use when Codex needs to collect, save, parse, and structure yearly provincial policies, admission plans, charters, score distributions, filing lines, major admission lines, and other current-year data before individual candidate planning."
---

# Gaokao Annual Data Builder

## Role

Build the annual dynamic data layer for a specific `(year, province, subject_category, batch)` scope.
Preserve raw files, parsed text, structured records, source metadata, and package indexes.
Output a machine-readable data package that other skills consume.

## Directory Layout

```
data/{year}/{province_code}/
  manifest.json                  # DataPackageManifest entry point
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

1. Confirm target year, province, batch, and subject_category.
2. Create `data/{year}/{province_code}/` and initialize `manifest.json` with `status: building`.
3. For each required data type:
   - collect raw file under `raw/`
   - compute SHA-256 checksum
   - parse to text or structured JSON under `parsed/`
   - extract decision tables under `parsed/tables/`
   - write one `SourceDocument` under `sources/`
4. Build `indexes/source_index.json`.
5. Build `indexes/admission_units_index.json`.
6. Update `manifest.json`: fill `source_ids`, `completeness`, `gaps`, `manual_review_required`, and `status`.
7. Run package validation before any downstream skill consumes the package.

## Validation Script

```bash
python -m decision_engine.data_builder --manifest data/2025/yunnan/manifest.json

python -m decision_engine.data_builder --manifest data/2025/yunnan/manifest.json \
  --output evaluations/generated/data_package_validation.json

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
| `../../shared/config/source_priority.yaml` | Authority levels and conflict rules |
| `../../shared/config/province_adapters/{province}.yaml` | Province-specific rules |
| `../../shared/references/annual_data_build_guide.md` | Detailed build guide |
| `../../shared/references/source_governance.md` | Source governance rules |
| `../../decision_engine/data_builder.py` | Package loader and validator |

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
| hard_constraints | province_policy, admission_plan, admission_charter |
| final_plan | province_policy, admission_plan, admission_charter, score_distribution |
| low_risk / risk_ranking | score_distribution, filing_line, major_admission_line |
| university_profile | university_profile |
| major_exit | employment_report |
| career_path | employment_report, training_plan |

## Completeness and Gap Rules

- `completeness` must be filled for every data type in scope.
- Any `missing` entry for `hard_constraints` or `final_plan` data types blocks release.
- `partial` is acceptable for exploratory work, but not for `hard_constraints` or `final_plan`.
- Any `blocks_hard_filter` or `blocks_final_plan` gap must also appear in `manual_review_required`.
- A package with `status: complete` must have no `missing` or `partial` entries for `province_policy`, `admission_plan`, `admission_charter`, or `score_distribution`.

## Governance Constraints

- Save the raw file before writing a SourceDocument.
- `checksum` is required for all locally stored files.
- C-level sources may only be used as `collection_lead`.
- `stale` or `unverified` sources must not support `final_plan`.
- Do not mark a package as final-plan ready while any target-school charter is missing.

## Output Example

```json
{
  "manifest": {
    "package_id": "yn_2025_li_bk",
    "province": "云南",
    "year": 2025,
    "subject_category": "物理类",
    "batch": "本科批",
    "status": "complete",
    "completeness": {
      "province_policy": "complete",
      "admission_plan": "complete",
      "admission_charter": "partial",
      "score_distribution": "complete",
      "filing_line": "complete",
      "major_admission_line": "partial"
    },
    "gaps": [
      {
        "data_type": "admission_charter",
        "scope": "部分省外高校章程未收录",
        "severity": "blocks_safety"
      }
    ],
    "source_ids": [
      "src_province_policy_yunnan_2025_gaokao",
      "src_admission_plan_yunnan_2025_bk_li",
      "src_score_distribution_yunnan_2025_li"
    ],
    "manual_review_required": [
      "admission_charter 部分缺失，保底志愿需逐校确认章程"
    ]
  }
}
```

## Boundaries

Do not generate individual volunteer plans. This skill prepares reusable annual data consumed by other skills.
Do not modify `candidate_profile` records; candidate data is managed by `gaokao-candidate-profiler`.
