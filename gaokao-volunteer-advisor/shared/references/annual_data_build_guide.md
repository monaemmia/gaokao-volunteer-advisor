# Annual Data Build Guide

## Purpose

This guide defines what annual data must be refreshed, in what order, and to what standard, before individual candidate planning begins. A complete data package is the prerequisite for hard filtering, risk ranking, plan generation, and final review.

## Required Data Types

Collect all applicable data types for the target `(year, province, subject_category, batch)`:

| Data Type | Source Type | Authority Level | Used For |
|-----------|-------------|----------------|---------|
| Provincial enrollment policy | `province_policy` | A1 | hard_constraints, final_plan |
| Admission plan (current year) | `admission_plan` | A1 | hard_constraints, final_plan |
| Admission charter (per university) | `admission_charter` | A1 | hard_constraints, final_plan |
| Score distribution (`一分一段表`) | `score_distribution` | B1 | low_risk, final_plan |
| Filing lines (`投档控制线`) | `filing_line` | B1 | low_risk, risk_ranking |
| Major admission lines (`专业录取线`) | `major_admission_line` | B1 | risk_ranking |
| University profile | `university_profile` | B2 | university_profile |
| Employment quality report | `employment_report` | B2 | major_exit, career_path |
| Training plan | `training_plan` | B2 | major_exit, career_path |
| National major catalog | `major_catalog` | A0 | hard_constraints |

## Collection Order

1. **Province policy**: determine batch structure, volunteer-unit rules, tie-breaking, withdrawal rules, and special-plan handling.
2. **Admission plan**: define all available admission units for the year.
3. **Score distribution**: required for rank conversion and risk-band estimation.
4. **Filing lines**: mark the minimum score/rank to enter each batch.
5. **Major admission lines**: provide historical actual cut-offs.
6. **Admission charters**: define special requirements, transfer/adjustment scope, withdrawal rules, and school-level constraints. Do not release a final plan before collecting this layer for target schools.
7. **University profiles, employment reports, training plans**: support explanation and fit analysis.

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
      *.csv               # Extracted tables
  indexes/
    source_index.json          # All sources with authority and use metadata
    admission_units_index.json # Unit-to-source mapping for plan validation
```

## SourceDocument Required Fields

Every SourceDocument must include:

- `source_id`: follows `src_{type}_{scope}_{year}_{slug}` format
- `source_type`: one of the enumerated types in `source_document.schema.json`
- `source_title`: full official document title in Chinese
- `authority_level`: `A0` / `A1` / `B1` / `B2` / `C`
- `source_status`: `current` / `verified_historical` / `stale` / `conflicted` / `unverified` / `archived`
- `allowed_uses`: list from the schema enum
- `raw_file_path`: required when a file was saved locally
- `checksum`: SHA-256 of the raw file
- `parsed_text_path`: required when parsed
- `citation_text`: required for candidate-facing claims, max 300 chars

## Manifest Completeness Rules

After collecting sources, update `manifest.json`:

- Set each `completeness` field to one of `complete` / `partial` / `missing` / `not_applicable`
- For every `missing` or `partial` that affects decisions, add a `gaps` entry with the correct `impact`
- Use `blocks_hard_filter` when hard-rule checking cannot run safely
- Use `blocks_final_plan` when the plan may still be discussed internally but must not be released as final
- Use `blocks_risk_ranking` when ranking confidence is not sufficient
- Add affected gap types to `manual_review_required`

## Final-Plan Release Rules

`final_plan` is not ready unless all of the following are true:

- `province_policy` is present and `completeness.province_policy == "complete"`
- `admission_plan` is present and `completeness.admission_plan == "complete"`
- `admission_charter` is present and `completeness.admission_charter == "complete"`
- `score_distribution` is present and `completeness.score_distribution == "complete"`
- There is no `stale` or `unverified` source bound to `final_plan`
- There is no manifest gap with `impact` of `blocks_hard_filter` or `blocks_final_plan`

## Conflict Handling

- When two A1 sources conflict for the same scope, add a `conflict_summaries` entry
- Set `resolution_status: open` until resolved
- List affected `blocked_uses`
- Do not proceed to final plan generation until all open conflicts are resolved or escalated

## Quality Checks Before Marking Complete

Run:

```bash
python -m decision_engine.data_builder --manifest data/{year}/{province_code}/manifest.json
```

Confirm all of the following:

- No schema validation errors
- All declared `source_ids` have matching files
- `use_readiness.hard_constraints.ready: true`
- `use_readiness.final_plan.ready: true`
- `use_readiness.final_plan.missing_source_types` is empty
- `use_readiness.final_plan.incomplete_source_types` is empty
- No stale or unverified sources for `hard_constraints` or `final_plan`
- No open conflicts in `conflict_summaries`

Only after this check passes should `manifest.status` be updated to `complete`.

## Prohibited Actions

- Do not generate a SourceDocument without first saving the raw file locally
- Do not use a C-level source for anything other than `collection_lead`
- Do not mark a source as `current` if it is from a prior year without explicit confirmation
- Do not skip the checksum requirement for locally stored files
- Do not delete or overwrite a `raw/` file once it has been registered
