# Decision Engine Usage

Run these commands from the repository root. The engine no longer depends on bundled sample cases or local annual data packages. You must provide your own structured JSON inputs generated from the live-search workflow.

## Input Convention

Use your own file names. Typical inputs are:

- `candidate.json` for a raw `candidate_profile`
- `case.json` for a full payload containing `candidate_profile`, `admission_units`, and optional `source_documents`
- `hard_filter.json`, `risk.json`, `fit.json`, `plan.json`, `final_review.json` for intermediate outputs

## Candidate Validation

```powershell
python -m decision_engine.validate_candidate --input candidate.json --output candidate_validation.json
```

## Source Validation

```powershell
python -m decision_engine.validate_source --input case.json --output source_validation.json
```

`validate_source` now validates only the inline `source_documents` you provide in the current payload.

## Hard Filter

```powershell
python -m decision_engine.hard_filter --input case.json --output hard_filter.json
```

## Risk Ranking

```powershell
python -m decision_engine.risk_ranker --input case.json --hard-filter-results hard_filter.json --output risk.json
```

If `--hard-filter-results` is omitted, hard filtering is run internally.

## Fit Scorer

```powershell
python -m decision_engine.fit_scorer --input case.json --hard-filter-results hard_filter.json --risk-results risk.json --output fit.json
```

## Major Exit Analyzer

```powershell
python -m decision_engine.major_exit_analyzer --major "人工智能" --output major_exit_ai.json
python -m decision_engine.major_exit_analyzer --input case.json --candidate case.json --output major_exit_profiles.json
```

## Plan Generator

```powershell
python -m decision_engine.plan_generator --input case.json --hard-filter-results hard_filter.json --risk-results risk.json --output plan.json
```

## Draft and Final Report

```powershell
python -m decision_engine.report_writer --plan plan.json --risk-results risk.json --source-documents case.json --draft-mode --output report_draft.md
python -m decision_engine.report_writer --plan plan.json --final-review final_review.json --risk-results risk.json --source-documents case.json --output report.md
```

Formal mode fails when `final_review.passed` is false or `--final-review` is omitted.

## Final Review

```powershell
python -m decision_engine.final_reviewer --plan plan.json --hard-filter-results hard_filter.json --risk-results risk.json --candidate-validation candidate_validation.json --source-validation source_validation.json --report report_draft.md --output final_review.json
```

## End-to-End Demo

```powershell
python -m decision_engine.demo_pipeline --case case.json --output case_result.json
```

This command is now just a generic end-to-end smoke test over the input payload you provide. It no longer assumes any bundled local case library.

## Output Handling

- Preserve `matched_rules`, `failed_reasons`, `review_required`, `risk_tags`, and `manual_review_items`.
- Preserve `excluded_units`, `overall_warning`, and `final_review_checklist`.
- Do not hide validation failures.
- Do not treat locally cached or historical unofficial data as final-plan evidence.
