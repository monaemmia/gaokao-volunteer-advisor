# Decision Engine Usage

Run these commands from the plugin root. The scripts are deterministic helpers for validation, filtering, ranking, and sample pipeline checks. They do not replace source governance or final human-readable explanation.

## Candidate Validation

Use when a candidate profile is created or updated:

```powershell
python -m decision_engine.validate_candidate --input evaluations\sample_cases\case_ordinary_family_employment.json --output evaluations\generated\candidate_validation.json
```

Expected input can be either a raw `candidate_profile` object or a case file containing `candidate_profile`.

## Source Validation

Use after creating or editing SourceDocument records:

```powershell
python -m decision_engine.validate_source --input evaluations\sample_cases\case_ordinary_family_employment.json --output evaluations\generated\source_validation.json
```

Expected input can be a list of source records, a single source record, or a case file containing `source_documents`.

## Hard Filter

Use after candidate profile and admission units are available:

```powershell
python -m decision_engine.hard_filter --input evaluations\sample_cases\case_ordinary_family_employment.json --output evaluations\generated\hard_filter_results.json
```

Expected input must contain `candidate_profile` and `admission_units`.

## Risk Ranking

Use after hard filtering:

```powershell
python -m decision_engine.risk_ranker --input evaluations\sample_cases\case_ordinary_family_employment.json --hard-filter-results evaluations\generated\hard_filter_results.json --output evaluations\generated\risk_results.json
```

If hard-filter output is not provided, the risk ranker will run hard filtering internally.

## Plan Generation

Use after hard filtering and risk ranking:

```powershell
python -m decision_engine.plan_generator --input evaluations\sample_cases\case_ordinary_family_employment.json --hard-filter-results evaluations\generated\hard_filter_results.json --risk-results evaluations\generated\risk_results.json --output evaluations\generated\volunteer_plan.json
```

Expected input must contain `candidate_profile` and `admission_units`. Preserve `excluded_units`, `overall_warning`, `key_risk_warnings`, and `final_review_checklist` for final review and reporting.

## Markdown Report

Use after a `volunteer_plan` JSON has been generated and reviewed:

```powershell
python -m decision_engine.report_writer --plan evaluations\generated\volunteer_plan.json --output evaluations\generated\family_readable_report.md
```

The report writer formats structured decisions only. It must not change risk levels, categories, exclusions, or review warnings.

## Final Review

Use before any final or family-facing report is approved:

```powershell
python -m decision_engine.final_reviewer --plan evaluations\generated\volunteer_plan.json --hard-filter-results evaluations\generated\hard_filter_results.json --risk-results evaluations\generated\risk_results.json --candidate-validation evaluations\generated\candidate_validation.json --source-validation evaluations\generated\source_validation.json --report evaluations\generated\family_readable_report.md --output evaluations\generated\final_review_result.json
```

The reviewer checks plan schema, true safety units, excluded-unit carryover, hard-filter blockers, manual review items, source gaps, and forbidden admission promises.

## Demo Pipeline

Use as a smoke test after changing schemas, sample cases, hard-filter logic, or risk logic:

```powershell
python -m decision_engine.demo_pipeline --case evaluations\sample_cases\case_ordinary_family_employment.json --output evaluations\generated\case_ordinary_family_employment_result.json
```

The pipeline runs candidate validation, source validation, admission-unit schema validation, hard filtering, risk ranking, volunteer-plan generation, and final review.

## Data Package Validation

Use before any candidate planning begins to confirm the annual data package is valid:

```powershell
# Validate a data package
python -m decision_engine.data_builder --manifest data\2025\yunnan\manifest.json

# Save validation report
python -m decision_engine.data_builder --manifest data\2025\yunnan\manifest.json --output evaluations\generated\data_package_validation.json

# List sources authorized for a specific use
python -m decision_engine.data_builder --manifest data\2025\yunnan\manifest.json --use hard_constraints
python -m decision_engine.data_builder --manifest data\2025\yunnan\manifest.json --use final_plan
python -m decision_engine.data_builder --manifest data\2025\yunnan\manifest.json --use low_risk
```

Confirm `valid: true` and `use_readiness.hard_constraints.ready: true` before running hard filter on real candidate data.
A `partial` package status is acceptable for risk ranking but not for final plan approval.

## Output Handling

- Treat script output as structured evidence for downstream skills.
- Preserve `matched_rules`, `failed_reasons`, `review_required`, `risk_tags`, `risk_reasons`, and `manual_review_items`.
- Preserve `category`, `overall_warning`, `excluded_units`, and `final_review_checklist` from generated volunteer plans.
- Preserve `final_review_result` and do not approve final reports when `passed` is false.
- Do not hide validation failures; propagate them to final review.
- Do not use sample data as real admissions evidence.
