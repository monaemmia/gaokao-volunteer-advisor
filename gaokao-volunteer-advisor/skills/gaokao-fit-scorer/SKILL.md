---
name: gaokao-fit-scorer
description: "Multidimensional fit scoring for Gaokao planning. Use when Codex needs to compare filtered and risk-ranked admission units by major exit fit, school platform, school major strength, city industry fit, career path fit, family fit, personal preference, and strategy-specific weights."
---

# Gaokao Fit Scorer

## Role

Score whether each surviving unit is worth choosing for this candidate under different strategies.

## Workflow

1. Load strategy weights.
2. Score major exit fit, school platform fit, school major strength, city industry fit, career path fit, family fit, and personal preference fit.
3. Apply risk and adjustment penalties without overriding hard-filter outcomes.
4. Return strategy-specific rankings with positive and negative factors.

## Shared Resources

Read `../../shared/config/strategy_weights.yaml`, `../../shared/config/tag_dictionary.yaml`, `../../shared/schemas/fit_score.schema.json`, and `../../shared/references/fit_scorer_methodology.md`.

## Boundaries

Do not include excluded units or units forbidden from final plans.
