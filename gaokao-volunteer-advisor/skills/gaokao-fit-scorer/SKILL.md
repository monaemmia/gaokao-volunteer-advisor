---
name: gaokao-fit-scorer
description: "Multidimensional fit scoring for Gaokao planning. Use when Codex needs to compare filtered and risk-ranked admission units by major exit fit, school platform, school major strength, city industry fit, career path fit, family fit, personal preference, and strategy-specific weights."
---

# Gaokao Fit Scorer

## Role

Score whether each surviving unit is worth choosing for this candidate under different strategies.
Returns per-dimension raw scores (0–10), strategy-weighted totals, positive/negative factors, and dimension notes.

## Script Entry

```powershell
# Score all admission units in a case
python -m decision_engine.fit_scorer --input <case.json> --output <fit_scores.json>

# With pre-computed filter/risk results (faster)
python -m decision_engine.fit_scorer \
  --input <case.json> \
  --hard-filter-results <hard_filter.json> \
  --risk-results <risk.json> \
  --output <fit_scores.json>
```

## Dimensions Scored (0–10 each)

| Dimension | Signal Source |
|-----------|--------------|
| `admission_safety` | risk_result.admission_risk (S-level) |
| `adjustment_safety` | risk_result.adjustment_risk (T-level) |
| `major_exit_fit` | candidate career_goals × unit major names; family employment constraints |
| `personal_preference` | preferred / acceptable / rejected majors overlap |
| `family_fit` | tuition vs budget; private college constraint; postgraduate dependency |
| `school_platform` | university_level / university_tags |
| `school_major_strength` | major_strength_level; school_industry_background match |
| `city_industry_fit` | must_near_home constraint; career goals × city/province |

## Strategy Detection

Strategy is inferred from `career_goals`, `tags`, `risk_preference`, and `family_constraints.must_undergraduate_employment`.
The `detected_strategy` drives `total_score`; `per_strategy_scores` lists totals under all strategies.

Supported strategies (from strategy_weights.yaml):
`safety_first` | `employment_first` | `school_platform` | `major_first` | `city_first` | `public_sector`

## Output Fields

Each result in `results[]` contains:
- `unit_id`, `detected_strategy`, `strategy_type`
- `scores` — per-dimension raw scores
- `total_score` — weighted total under detected strategy
- `per_strategy_scores` — totals under all strategies
- `positive_factors` — dimensions scoring ≥ 7.5
- `negative_factors` — dimensions scoring ≤ 4.0
- `dimension_notes` — brief reasoning per dimension

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/config/strategy_weights.yaml` | Strategy names and dimension weights |
| `../../shared/config/tag_dictionary.yaml` | Tag definitions and scoring effects |
| `../../shared/schemas/fit_score.schema.json` | FitScore output schema |
| `../../shared/references/fit_scorer_methodology.md` | Methodology narrative |
| `../../decision_engine/fit_scorer.py` | Deterministic scoring script |

## Boundaries

- Do not include excluded units or units forbidden from final plans.
- Do not generate recommendation text. Use `gaokao-explanation-builder` for that.
- Scores are heuristic signals, not guaranteed outcomes. Surface low-confidence scores to the final reviewer.
