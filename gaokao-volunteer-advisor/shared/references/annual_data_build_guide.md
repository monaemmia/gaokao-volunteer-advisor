# Annual Data Build Guide

## Purpose

This guide defines what annual data must be refreshed, in what order, and to what standard, before individual candidate planning begins. A complete data package is the prerequisite for hard filtering, risk ranking, plan generation, and final review.

## Required Data Types

Collect all applicable data types for the target (year, province, subject_category, batch):

| Data Type | Source Type | Authority Level | Used For |
|-----------|-------------|----------------|---------|
| Provincial enrollment policy | `province_policy` | A1 | hard_constraints |
| Admission plan (current year) | `admission_plan` | A1 | hard_constraints, final_plan |
| Admission charter (per university) | `admission_charter` | A1 | hard_constraints |
| Score distribution (一分一段表) | `score_distribution` | B1 | low_risk, final_plan |
| Filing lines (投档控制线) | `filing_line` | B1 | low_risk, risk_ranking |
| Major admission lines (专业录取线) | `major_admission_line` | B1 | risk_ranking |
| University profile | `university_profile` | B2 | university_profile |
| Employment quality report | `employment_report` | B2 | major_exit, career_path |
| National major catalog | `major_catalog` | A0 | hard_constraints (subject category binding) |

## Collection Order

1. **Province policy** first — determines batch count, rule structure, volunteer slot limits, withdrawal rules.
2. **Admission plan** — defines all available admission units for the year.
3. **Score distribution** — required for rank conversion and risk band estimation.
4. **Filing lines** — marks the minimum score/rank to enter each batch.
5. **Major admission lines** — per-university, per-major actual cut-offs; often published after enrollment ends.
6. **Admission charters** — defines special requirements, withdrawal and adjustment rules per university.
7. **University profiles, employment reports, training plans** — support explanation and fit analysis.

## Directory Structure

```
data/{year}/{province_code}/
  manifest.json           # package_id, completeness, gaps, source_ids
  sources/
    src_*.json            # One SourceDocument per collected source
  raw/
    *.pdf / *.xlsx / ...  # Original files, never modified
  parsed/
    *.txt / *.json        # Parsed text or structured JSON
    tables/
      *.csv               # Extracted tables (admission plan rows, score lines, etc.)
  indexes/
    source_index.json          # All sources with authority and use metadata
    admission_units_index.json # Unit-to-source mapping for plan validation
```

## SourceDocument Required Fields

Every SourceDocument must include:
- `source_id` — follows `src_{type}_{scope}_{year}_{slug}` format
- `source_type` — one of the enumerated types in source_document.schema.json
- `source_title` — full official document title in Chinese
- `authority_level` — A0 / A1 / B1 / B2 / C (see source_priority.yaml)
- `source_status` — current / verified_historical / stale / conflicted / unverified / archived
- `allowed_uses` — list from the schema enum
- `raw_file_path` — required when a file was saved locally
- `checksum` — SHA-256 of the raw file
- `parsed_text_path` — required when parsed
- `citation_text` — required for candidate-facing claims (max 300 characters)

## Manifest Completeness Rules

After collecting sources, update `manifest.json`:

- Set each `completeness` field to: `complete` / `partial` / `missing` / `not_applicable`
- For every `missing` or `partial` that affects decisions, add a `gaps` entry with the correct `impact`:
  - `blocks_hard_filter` — prevents hard filtering from running accurately
  - `blocks_final_plan` — prevents final plan generation
  - `blocks_risk_ranking` — prevents risk ranking
  - `advisory_only` — data gap is noted but does not block the pipeline
- Add affected gap types to `manual_review_required`

## Conflict Handling

- When two A1 sources conflict for the same scope, add a `conflict_summaries` entry
- Set `resolution_status: open` until resolved
- List affected `blocked_uses`
- Do not proceed to final plan generation until all open conflicts are resolved or escalated

## Quality Checks Before Marking Complete

Run `python -m decision_engine.data_builder --manifest data/{year}/{province_code}/manifest.json` and confirm:

- No schema validation errors
- All declared `source_ids` have matching files
- `use_readiness.hard_constraints.ready: true`
- `use_readiness.final_plan.ready: true`
- No stale or unverified sources for hard_constraints or final_plan uses
- No open conflicts in `conflict_summaries`

Only after this check passes should `manifest.status` be updated to `complete`.

## Prohibited Actions

- Do not generate a SourceDocument without first saving the raw file locally
- Do not use a C-level source (forum, third-party platform) for anything other than `collection_lead`
- Do not mark a source as `current` if it is from a prior year without explicit confirmation
- Do not skip the checksum requirement for locally stored files
- Do not delete or overwrite a `raw/` file once it has been registered
