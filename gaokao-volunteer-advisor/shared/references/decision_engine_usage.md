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

### Source Validation with Data Package Cross-Check

When a data package exists for the planning year, add `--package-manifest` for cross-validation:

```powershell
python -m decision_engine.validate_source \
  --input evaluations\sample_cases\case_package_xref_test.json \
  --package-manifest data\2025\yunnan\manifest.json \
  --output evaluations\generated\source_package_validation.json
```

The output adds a `package_xref` section with:
- `link_result.unresolved_ids` — source_ids referenced in the case but found nowhere (blocking)
- `link_result.verified_by_package` — inline source_ids confirmed by the package
- `link_result.inline_only_ids` — inline records not in the package
- `link_result.package_only_ids` — package sources not referenced by the case
- `link_result.authority_conflicts` — discrepancies between inline and package records
- `link_result.use_coverage` — per-use coverage (hard_constraints, final_plan, low_risk, etc.)

Treat any `unresolved_ids` as a blocker before proceeding to hard filtering or plan generation.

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

Use in one of two modes:

1. **Draft mode** — before final review, generate a review draft for internal checking.
2. **Formal mode** — after final review passes, generate the final family-facing report.

```powershell
# Draft for final review / internal checking
python -m decision_engine.report_writer --plan evaluations\generated\volunteer_plan.json --risk-results evaluations\generated\risk_results.json --source-documents evaluations\sample_cases\case_ordinary_family_employment.json --draft-mode --output evaluations\generated\family_readable_report_draft.md

# Formal report (requires passed final review)
python -m decision_engine.report_writer --plan evaluations\generated\volunteer_plan.json --final-review evaluations\generated\final_review_result.json --risk-results evaluations\generated\risk_results.json --source-documents evaluations\sample_cases\case_ordinary_family_employment.json --output evaluations\generated\family_readable_report.md
```

Formal mode fails fast when `final_review.passed = false` or `--final-review` is omitted. The report writer formats structured decisions only. It must not change risk levels, categories, exclusions, or review warnings.

## Final Review

Use after plan generation. A draft report may be supplied so the reviewer can scan for forbidden promise language.

```powershell
python -m decision_engine.final_reviewer --plan evaluations\generated\volunteer_plan.json --hard-filter-results evaluations\generated\hard_filter_results.json --risk-results evaluations\generated\risk_results.json --candidate-validation evaluations\generated\candidate_validation.json --source-validation evaluations\generated\source_validation.json --report evaluations\generated\family_readable_report_draft.md --output evaluations\generated\final_review_result.json
```

The reviewer checks plan schema, true safety units, excluded-unit carryover, hard-filter blockers, manual review items, source gaps, and forbidden admission promises.

## Demo Pipeline

Use as a smoke test after changing schemas, sample cases, hard-filter logic, or risk logic:

```powershell
python -m decision_engine.demo_pipeline --case evaluations\sample_cases\case_ordinary_family_employment.json --output evaluations\generated\case_ordinary_family_employment_result.json
```

The pipeline runs candidate validation, source validation, admission-unit schema validation, hard filtering, risk ranking, volunteer-plan generation, and final review.

### Demo Pipeline with Package Cross-Validation

```powershell
python -m decision_engine.demo_pipeline \
  --case evaluations\sample_cases\case_package_xref_test.json \
  --package-manifest data\2025\yunnan\manifest.json \
  --output evaluations\generated\case_package_xref_result.json
```

When `--package-manifest` is provided:
- Source validation uses `validate_sources_with_package()` (inline + linker)
- `final_reviewer.review_plan()` receives `package_link_result` and surfaces unresolved IDs as `data_gaps` and blocking issues
- The summary adds `package_id`, `package_valid`, and `unresolved_source_count`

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

## Fit Scorer

Use after hard filtering and risk ranking to rank surviving units by multidimensional fit:

```powershell
# Score all units (filter + risk run internally if not provided)
python -m decision_engine.fit_scorer --input evaluations\sample_cases\case_ordinary_family_employment.json --output evaluations\generated\fit_scores.json

# With pre-computed filter and risk results (faster)
python -m decision_engine.fit_scorer \
  --input evaluations\sample_cases\case_ordinary_family_employment.json \
  --hard-filter-results evaluations\generated\hard_filter_results.json \
  --risk-results evaluations\generated\risk_results.json \
  --output evaluations\generated\fit_scores.json
```

Each result in `results[]` contains:
- `unit_id`, `detected_strategy`, `strategy_type`
- `scores` — 8 per-dimension raw scores (0–10): `admission_safety`, `adjustment_safety`, `major_exit_fit`, `personal_preference`, `family_fit`, `school_platform`, `school_major_strength`, `city_industry_fit`
- `total_score` — strategy-weighted composite (0–10)
- `per_strategy_scores` — totals under all 7 strategies
- `positive_factors` — dimensions ≥ 7.5
- `negative_factors` — dimensions ≤ 4.0
- `dimension_notes` — brief reasoning per dimension

Strategy is auto-detected from `career_goals`, `tags`, `risk_preference`, and `family_constraints`.
Supported strategies: `safety_first`, `employment_first`, `school_platform`, `major_first`, `city_first`, `public_sector`, `ordinary_balanced`.

Do not use fit scores as hard thresholds. Use alongside risk results and final review.

## Major Exit Analyzer

Use to evaluate study content, career exits, dependencies, and candidate fit for any major:

```powershell
# Single major (no candidate context)
python -m decision_engine.major_exit_analyzer --major "矿业工程" --output evaluations\generated\major_exit_mining.json

# Single major with candidate fit scoring
python -m decision_engine.major_exit_analyzer --major "矿业工程" --candidate evaluations\sample_cases\case_package_xref_test.json --output evaluations\generated\major_exit_mining.json

# All majors in a case file
python -m decision_engine.major_exit_analyzer \
  --input evaluations\sample_cases\case_package_xref_test.json \
  --candidate evaluations\sample_cases\case_package_xref_test.json \
  --output evaluations\generated\major_exit_profiles.json
```

Each `MajorExitProfile` contains `study_profile`, `career_profile`, `dependency_profile`, `fit_profile`, `risk_profile`, `decision_notes`, and `evidence`.
- `evidence.rule_based: true` confirms the output is deterministic.
- `evidence.gaps` lists missing data when the major is not in the built-in KB.
- `fit_profile.candidate_fit_score` (0–10) is only present when `--candidate` is provided.

KB currently covers: 电气类, 自动化, 计算机类/软件/AI, 能源动力, 土木, 矿业, 临床医学, 法学.
For majors outside the KB, surface `evidence.gaps` to the final reviewer before using the profile.

## Output Handling

- Treat script output as structured evidence for downstream skills.
- Preserve `matched_rules`, `failed_reasons`, `review_required`, `risk_tags`, `risk_reasons`, and `manual_review_items`.
- Preserve `category`, `overall_warning`, `excluded_units`, and `final_review_checklist` from generated volunteer plans.
- Preserve `final_review_result` and do not approve final reports when `passed` is false.
- Preserve `fit_scores` `positive_factors`, `negative_factors`, and `detected_strategy` when passing scores to explanation builder.
- Preserve `major_exit_profiles` `evidence.gaps` and surface them to final review when gaps exist.
- Do not hide validation failures; propagate them to final review.
- Do not use sample data as real admissions evidence.
