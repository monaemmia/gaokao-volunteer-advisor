---
name: gaokao-plan-generator
description: "Multi-strategy Gaokao volunteer plan generator. Use when Codex needs to assemble safety-first, employment-first, school-platform, major-first, city-first, postgraduate, public-sector, or industry-path volunteer plans from filtered, risk-ranked, and fit-scored admission units with rush/stable/safety gradients."
---

# Gaokao Plan Generator

## Role

Generate multiple volunteer plans from validated candidate, province, risk, and fit data.

## Workflow

1. Load plan generation constraints.
2. Load hard-filter and risk-ranking outputs before assigning rush, stable, or safety categories.
3. Run the deterministic plan generator when structured inputs are available.
4. Generate required plans: safety-first, employment-first, and school-platform.
5. Add optional plans when the candidate strategy calls for them.
6. Ensure every plan has rush, stable, and safety layers.
7. Ensure each plan has at least one true safety unit.
8. Attach risk notes and manual review items to every unit.

## Script Entry

From the plugin root, run:

```powershell
python -m decision_engine.plan_generator --input <case-json> --hard-filter-results <hard-filter-json> --risk-results <risk-json> --output <volunteer-plan-json>
```

Do not include units with `exclude` or `not_final_plan` in final order. Carry `not_as_safety`, missing layers, and missing true safety into `overall_warning` or `excluded_units`.

## Shared Resources

Read `../../shared/config/plan_generation_rules.yaml`, `../../shared/config/strategy_weights.yaml`, `../../shared/schemas/volunteer_plan.schema.json`, `../../shared/references/plan_generation_methodology.md`, and `../../shared/references/decision_engine_usage.md`.

## Boundaries

Do not invent admission units. Do not use units lacking official plan sources in final order.
