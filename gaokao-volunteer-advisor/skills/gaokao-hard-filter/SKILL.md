---
name: gaokao-hard-filter
description: "Hard eligibility filtering for Gaokao admission units. Use when Codex needs to exclude or restrict units based on missing required candidate information, missing official plans, missing charters, subject mismatch, physical exam conflicts, single-subject or language requirements, budget, campus, qualification, or unacceptable major-group composition."
---

# Gaokao Hard Filter

## Role

Apply hard rules before any ranking or fit scoring.

## Workflow

1. Load candidate profile, province rule, admission units, and source status.
2. Apply `hard_filter_rules.yaml` in categories: missing information, official data, subject, physical exam, single subject and language, cost, campus, and major group acceptability.
3. Run the deterministic hard-filter script when structured candidate and admission-unit data are available.
4. Output pass, exclude, not-final-plan, not-as-safety, or manual-review-required.
5. Preserve every matched rule and explanation.

## Script Entry

From the plugin root, run:

```powershell
python -m decision_engine.hard_filter --input <case-json> --output <hard-filter-json>
```

The input must contain `candidate_profile` and `admission_units`. Treat `exclude` and `not_final_plan` as downstream blockers. Treat `not_as_safety` as a hard prohibition against using the unit as a safety option.

## Shared Resources

Read `../../shared/config/hard_filter_rules.yaml`, `../../shared/schemas/hard_filter_result.schema.json`, `../../shared/references/hard_filter_methodology.md`, and `../../shared/references/decision_engine_usage.md`.

## Boundaries

Do not rescue a hard-failed unit because its school, major, or city is attractive.
