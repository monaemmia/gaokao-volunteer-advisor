---
name: gaokao-fit-scorer
description: "Multidimensional fit scoring for Gaokao planning. Use when Codex needs to compare filtered and risk-ranked admission units by 8 dimensions: admission safety, adjustment safety, major exit fit, personal preference, family fit, school platform, school major strength, and city industry fit. Works with partial data — missing dimensions are scored conservatively and flagged."
---

# Gaokao Fit Scorer

## Role

Score whether each surviving unit is worth choosing for this candidate under different strategies. Works with whatever data has been collected — dimensions with missing input are scored conservatively and flagged in `dimension_notes` rather than blocking the workflow.

---

## Workflow

1. Receive: hard-filter results, risk results, collected admission unit data, candidate profile.
2. For each unit passing hard filter (`status ≠ exclude, not_final_plan`), score 8 dimensions.
3. Apply strategy weights to compute `total_score` under the detected strategy.
4. List `positive_factors` (≥ 7.5) and `negative_factors` (≤ 4.0).
5. Flag any dimension with insufficient input data.

---

## 8 Dimensions

| Dimension | What it measures | Key inputs |
|-----------|-----------------|-----------|
| `admission_safety` | How safe is the admission risk for this unit | S-level from risk_ranker; rank confidence |
| `adjustment_safety` | How acceptable is the adjustment risk | T-level; `adjustment_major_list` vs rejected majors |
| `major_exit_fit` | How well major exits align with candidate career goals | major_exit_analyzer output; career_goals; `employment_rate_official` |
| `personal_preference` | Overlap with preferred/acceptable/rejected majors | `preferred_majors`, `accepted_majors`, `rejected_majors` |
| `family_fit` | Budget, private college constraint, postgraduate support | `budget_per_year`, `family_constraints` |
| `school_platform` | School prestige level + postgraduate rate + vocational tier | Platform level (P1–P7); `postgraduate_rate`; `dual_high_classification`; `is_converted_independent_college`; `undergraduate_transfer_rate` |
| `school_major_strength` | Target major's strength at this specific school | Discipline evaluation; industry background match |
| `city_industry_fit` | City's industry density for this major/career | `must_near_home`; career goals vs city industry |

---

## Scoring Rules: major_exit_fit

In addition to career-goal alignment, apply official employment rate adjustment:

| `employment_rate_official` | Adjustment |
|---------------------------|-----------|
| ≥ 0.95 | +1.0 (cap at 10.0) |
| < 0.75 | −1.0 (floor at 0.0) |
| null / not present | No adjustment |

---

## Scoring Rules: school_platform

Applied in order after the base P1–P7 score:

| Rule | Condition | Effect |
|------|-----------|--------|
| 双高A类职院 | `dual_high_classification = "A"` | `score = max(score, 7.5)` |
| 双高B类职院 | `dual_high_classification = "B"` | `score = max(score, 6.5)` |
| 独立学院转设 | `is_converted_independent_college = true` | `score = max(0, score − 1.0)`；也触发 hard_filter `manual_review_required` |
| 专升本率加成（仅限 upgrade_intent 候选人）| `candidate.upgrade_intent = "junior_to_bachelor"` 且 `undergraduate_transfer_rate` 非空 | `≥ 0.40` → +2.0；`≥ 0.20` → +1.0（cap 10.0）|

> 双高职院的 school_platform 等同于省属重点本科（P5/P6 区间），在 `ordinary_balanced` 和 `employment_first` 策略下权重较低；在 `school_platform` 策略下具有竞争力。

---

## Handling Missing Data

| Missing input | Conservative default |
|--------------|---------------------|
| No S-level (no rank data) | `admission_safety` = 0 — unit should already be excluded |
| T-level unknown (no charter) | `adjustment_safety` = 3 — low; flag as "chapter needed" |
| No major_exit_analyzer result | `major_exit_fit` = 5 — neutral; flag as "KB gap or search needed" |
| `postgraduate_rate` unknown | No bonus/penalty to `school_platform` |
| City not identified | `city_industry_fit` = 5 — neutral |

Always state in `dimension_notes` why a dimension scored conservatively.

---

## Strategy Detection and Weights

Strategy is auto-detected from `career_goals`, `tags`, `risk_preference`, and `family_constraints`. **`ordinary_balanced` is the default fallback** when no strong signal matches any other strategy.

| Strategy | Key detection signal | High-weight dimensions |
|----------|---------------------|----------------------|
| `safety_first` | risk_preference=保守 or family low tolerance | admission_safety, adjustment_safety |
| `employment_first` | must_undergraduate_employment; 国企/电网 goals | major_exit_fit, personal_preference |
| `school_platform` | career_goals 含考研/升学/进取，或 risk_preference=激进 | school_platform, admission_safety |
| `major_first` | Strong major preference; specific major goals | personal_preference, major_exit_fit |
| `city_first` | must_near_home or explicit city preference | city_industry_fit, admission_safety |
| `public_sector` | 公务员/选调/教师编制 goals | personal_preference, school_platform |
| `ordinary_balanced` | **兜底策略**：无强信号，risk_preference 未声明"进取/激进" | major_exit_fit 30%、family_fit 25%、city_industry_fit 20%、personal_preference 15%、school_platform 10% |

`ordinary_balanced` 聚焦就业出口可行性、家庭可承受费用与城市机会，适合分数中低段、无明确专业/城市/职业偏好的普通家庭考生。

---

## Output Fields

Each scored unit contains:
- `unit_id`, `detected_strategy`
- `scores` — all 8 dimension scores (0–10)
- `total_score` — weighted total under detected strategy
- `per_strategy_scores` — totals under all 7 strategies（含 ordinary_balanced）
- `positive_factors` — dimensions ≥ 7.5
- `negative_factors` — dimensions ≤ 4.0
- `dimension_notes` — brief reasoning and data quality notes per dimension

---

## Script Entry (Optional)

```powershell
python -m decision_engine.fit_scorer --input <case.json> \
  --hard-filter-results <hard_filter.json> \
  --risk-results <risk.json> \
  --output <fit_scores.json>
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/config/strategy_weights.yaml` | Strategy dimension weights |
| `../../shared/schemas/fit_score.schema.json` | Output schema |
| `../../shared/references/fit_scorer_methodology.md` | Methodology detail |

## Boundaries

- Do not include hard-excluded units.
- Do not generate explanation text — use `gaokao-explanation-builder` for that.
- Scores are heuristic signals. Low-confidence scores (from missing data) must be surfaced to `gaokao-final-reviewer`.
