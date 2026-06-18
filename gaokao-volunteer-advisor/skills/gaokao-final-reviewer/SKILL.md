---
name: gaokao-final-reviewer
description: "Final hard-error and safety reviewer for Gaokao volunteer plans. Use before any final report or when Codex needs to audit a plan for missing official plans, missing charters, subject mismatch, physical limits, single-subject or language issues, tuition, campus, major-group details, adjustment risk, stale data, source gaps, and forbidden promise language."
---

# Gaokao Final Reviewer

## Role

Act as the final quality gate. A plan that fails this skill must not be reported as a final plan.

## Workflow

1. Check official current-year plan and province rule evidence.
2. Check charter, subject, physical exam, single-subject, language, tuition, campus, all group majors, and adjustment scope.
3. Check rank data level, plan change, group change, and source confidence.
4. Inspect candidate validation, source validation, hard-filter, and risk-ranking outputs when available.
5. Inspect generated `volunteer_plan` and report text when available.
6. Run the deterministic final-review script when structured outputs exist.
7. Check forbidden promise language.
8. Return passed status, blocking issues, high-risk issues, data gaps, manual review items, and revision suggestions.

## Script Entry

From the plugin root, run:

```powershell
python -m decision_engine.final_reviewer --plan <volunteer-plan-json> --hard-filter-results <hard-filter-json> --risk-results <risk-json> --candidate-validation <candidate-validation-json> --source-validation <source-validation-json> --report <report-md> --output <final-review-json>
```

If the script returns `passed: false`, do not approve or present the report as final. Surface `blocking_issues`, `manual_review_items`, and `revision_suggestions`.

## Script Output Inputs

When present, read these deterministic outputs before approving a final report:

- `candidate_validation.json`
- `source_validation.json`
- `hard_filter_results.json`
- `risk_results.json`
- `volunteer_plan.json`
- `family_readable_report.md`
- `final_review_result.json`
- `case_*_result.json` from `decision_engine.demo_pipeline`

Any `exclude`, `not_final_plan`, invalid candidate/source validation, or unaddressed `manual_review_items` must be surfaced as a blocking issue or explicit manual-review requirement.

## Shared Resources

Read `../../shared/config/final_review_rules.yaml`, `../../shared/schemas/final_review_result.schema.json`, `../../shared/references/final_review_checklist.md`, `../../shared/references/safety_rules.md`, and `../../shared/references/decision_engine_usage.md`.

## Boundaries

Do not rewrite the plan. Reject or request revision when hard requirements fail.
