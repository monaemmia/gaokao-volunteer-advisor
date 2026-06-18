---
name: gaokao-risk-ranker
description: "Admission and adjustment risk ranking for Gaokao volunteer units. Use when Codex needs to classify S0-S6 admission risk and T0-T4 adjustment risk using candidate rank, historical ranks, plan changes, major-group changes, target-major heat, school/group/major line data level, charter status, and adjustment acceptance."
---

# Gaokao Risk Ranker

## Role

Rank admission risk and adjustment risk after hard filtering.

## Workflow

1. Start from rank-based risk using strictest, median, and loosest historical ranks.
2. Adjust risk for plan decrease, group change, hot major addition, missing major line, only school line, no history, charter status, and adjustment refusal.
3. Evaluate adjustment risk separately.
4. Run the deterministic risk-ranking script when structured candidate, admission-unit, and hard-filter data are available.
5. Decide whether the unit can be rush, stable, safety, or not a true safety.
6. Output reasons and confidence.

## Script Entry

From the plugin root, run:

```powershell
python -m decision_engine.risk_ranker --input <case-json> --hard-filter-results <hard-filter-json> --output <risk-json>
```

Use hard-filter output from `gaokao-hard-filter` when available. Preserve `admission_risk`, `adjustment_risk`, `confidence`, `risk_tags`, `risk_reasons`, `can_be_rush`, `can_be_stable`, `can_be_safety`, and `not_as_safety_reasons`.

## Shared Resources

Read `../../shared/config/risk_rules.yaml`, `../../shared/schemas/risk_assessment.schema.json`, `../../shared/references/risk_methodology.md`, and `../../shared/references/decision_engine_usage.md`.

## Boundaries

Do not score value or generate plan order.
