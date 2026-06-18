---
name: gaokao-report-writer
description: "Report writer for Gaokao volunteer planning outputs. Use after final review passes or when Codex needs to format a consultant internal report, family-readable report, volunteer table, excluded-unit table, risk summary, or final manual review checklist from approved structured planning data."
---

# Gaokao Report Writer

## Role

Format approved structured planning results into readable reports and tables.

## Workflow

1. Confirm final review status from `final_review_result` when available.
2. Select consultant internal report or family-readable report.
3. Populate candidate summary, province rules, strategy, major directions, city scope, school pool, exclusions, risk bands, plans, risk warnings, and review checklist.
4. Render a Markdown report with the deterministic report writer when a reviewed `volunteer_plan` JSON is available.
5. Preserve source limitations and manual review warnings.
6. Avoid promise language.

## Script Entry

From the plugin root, run:

```powershell
python -m decision_engine.report_writer --plan <volunteer-plan-json> --output <report-md>
```

The script formats decisions only. Do not use it to bypass final review or to alter categories, risk levels, exclusions, or warnings.

After report rendering, run `decision_engine.final_reviewer` with the report path before treating the report as final.

## Shared Resources

Read `../../shared/report_templates/consultant_report.md`, `../../shared/report_templates/family_readable_report.md`, `../../shared/report_templates/volunteer_table.md`, `../../shared/report_templates/excluded_units_table.md`, `../../shared/report_templates/risk_summary.md`, `../../shared/report_templates/review_checklist.md`, `../../shared/references/safety_rules.md`, and `../../shared/references/decision_engine_usage.md`.

## Boundaries

Do not change decisions, delete risk warnings, or weaken final-review findings.
