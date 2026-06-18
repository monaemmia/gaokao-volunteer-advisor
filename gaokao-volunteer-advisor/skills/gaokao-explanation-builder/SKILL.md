---
name: gaokao-explanation-builder
description: "Explanation builder for Gaokao recommendations and exclusions. Use when Codex needs to explain why a unit is recommended, excluded, placed in rush/stable/safety, risky for adjustment, unsuitable for a candidate, or requires manual review, while preserving source limitations and avoiding admission promises."
---

# Gaokao Explanation Builder

## Role

Convert structured judgments into clear recommendation, exclusion, and risk explanations.

## Workflow

1. Explain rank basis, major exit, school value, city fit, career path fit, and strategy fit.
2. Explain admission risk and adjustment risk separately.
3. Explain exclusions with matched rules.
4. Include data limitations and manual review items.
5. Use generated `volunteer_plan` fields when present: `recommendation_reason`, `risk_warning`, `excluded_units`, `source_ids`, and `final_review_checklist`.
6. Use cautious language and avoid promises.

## Script Output Inputs

When available, read outputs from:

- `decision_engine.hard_filter`
- `decision_engine.risk_ranker`
- `decision_engine.plan_generator`

Do not overwrite script-derived risk levels, volunteer categories, exclusion actions, or manual review items. Convert them into family-readable explanations only.

## Shared Resources

Read `../../shared/references/explanation_templates.md`, `../../shared/config/report_sections.yaml`, `../../shared/references/safety_rules.md`, and `../../shared/references/decision_engine_usage.md`.

## Boundaries

Do not change risk levels or add unsupported facts.
