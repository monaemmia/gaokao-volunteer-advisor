# Fit Scorer Methodology

Fit scoring answers whether a surviving unit is worth choosing for this candidate. It operates only on units that have passed hard filtering and been risk-ranked; it never reopen excluded units.

## Design Goals

- Produce comparable, deterministic scores across units so plan_generator can rank them.
- Capture multi-dimensional trade-offs without collapsing them too early.
- Surface the dominant strategy a candidate is pursuing, rather than requiring the advisor to always specify it explicitly.

## Dimension Definitions

Eight dimensions are scored independently, each on a 0–10 scale. No dimension is optional; missing data falls back to the neutral value 5.0 rather than being skipped.

### 1. Admission Safety (admission_safety)

Converts the S-level from risk_ranker to a numeric score.

| S-level | Score | Meaning |
|---------|-------|---------|
| S0 | 0.0 | Forbidden — should have been excluded |
| S1 | 1.0 | Very high rejection risk |
| S2 | 4.0 | High risk (冲击志愿) |
| S3 | 6.0 | Moderate risk |
| S4 | 8.0 | Low risk (稳定志愿) |
| S5 | 9.0 | Safety volunteer (保底) |
| S6 | 5.0 | Over-conservative (can be penalised) |

### 2. Adjustment Safety (adjustment_safety)

Converts the T-level from risk_ranker to a numeric score.

| T-level | Score | Meaning |
|---------|-------|---------|
| T0 | 10.0 | Candidate retains major choice |
| T1 | 9.0 | Minor adjustment risk |
| T2 | 6.0 | Moderate adjustment risk |
| T3 | 2.0 | High adjustment risk |
| T4 | 0.0 | Candidate rejects all adjustment |

### 3. Major Exit Fit (major_exit_fit)

Starts at a neutral 5.0. Adjustments:
- +3.0 if the unit's major names match a career goal pattern (电网, 国企, 互联网, 医院, etc.)
- +1.0 if `must_undergraduate_employment` is true and the major is in the strong-employment keyword list
- −2.0 if `must_undergraduate_employment` is true and the major is in the weak-employment keyword list
- −2.0 if `can_support_postgraduate = false` and the major is in the high-postgraduate-dependency keyword list

### 4. Personal Preference (personal_preference)

Checks the unit's major names against `preferred_majors`, `acceptable_majors`, and `rejected_majors`:
- 9.0 if major appears in preferred list
- 7.0 if major appears in acceptable list
- 2.0 if major appears in rejected list
- 5.0 (neutral) if major not in any list or no major data

### 5. Family Fit (family_fit)

Starts at 7.0. Adjustments:
- +1.0 if unit cost ≤ 80% of annual budget
- −2.0 if unit cost > annual budget (soft budget)
- −4.0 if unit cost > annual budget (hard budget: `budget_type = "hard"`)
- −4.0 if `can_accept_private_college = false` and the unit is a private institution

### 6. School Platform (school_platform)

Maps the `university_level` or `university_tags` field to a score:

| Level | Score |
|-------|-------|
| 顶尖 | 10.0 |
| 985 | 9.0 |
| 211 | 8.0 |
| 双一流 | 7.5 |
| 省属强 | 6.0 |
| 普通公办 | 5.0 |
| 民办 | 2.0 |
| 专科 | 1.0 |
| Unknown | 5.0 |

### 7. School Major Strength (school_major_strength)

Starts at 5.0. Adjustments:
- +3.0 for 国家级一流本科专业 (indicated by `major_strength_level` or `university_tags`)
- +1.5 for 省级一流本科专业
- +1.0 if the preferred major is among the unit's majors
- +2.0 if the school's `school_industry_background` matches the major's industry keywords

Industry–major keyword pairs checked: 电力行业→电气/能源/自动化; 邮电通信→计算机/通信/电子信息; 财经→会计/财务/金融; 交通铁道→土木/交通运输/铁道.

### 8. City Industry Fit (city_industry_fit)

Starts at 5.0. Adjustments:
- +3.0 if `must_near_home = true` and the unit's province matches the candidate's province
- −2.0 if `must_near_home = true` and the unit's province does not match
- +1.0 if career goal contains 电网 (widespread job distribution)
- +0.5 if career goal contains 国企 (not strongly city-dependent)

## Strategy Detection

Before weighting, the engine infers the candidate's primary strategy by scanning `career_goals`, `tags`, `risk_preference`, and `family_constraints.must_undergraduate_employment` for signal keywords:

| Keywords | Strategy |
|----------|----------|
| 保守/求稳/稳妥/安全 | safety_first |
| 电网/国企/央企/本科就业/就业优先 | employment_first |
| 考研/读研/深造/提升平台 | school_platform |
| 专业优先/专业方向/专业发展 | major_first |
| 城市/留城/一线/新一线 | city_first |
| 考公/考编/公务员/事业单位 | public_sector |

If no signal is found, `employment_first` is the default.

## Strategy Weighting

Each strategy has a weight vector over the 8 dimensions defined in `shared/config/strategy_weights.yaml`. The weighted total is:

```
total_score = Σ (raw_score[dim] × weight[dim]) / Σ weight[dim]
```

`total_score` uses the `detected_strategy`. `per_strategy_scores` stores totals under all strategies, useful for what-if comparisons.

## Interpretation

- `total_score` ≥ 8.0: strong fit under the detected strategy
- `total_score` 6.0–7.9: acceptable, check negative factors
- `total_score` < 5.0: weak fit or significant constraint
- Units with T4 or hard family-fit failures will score low regardless of school platform

## Limitations

- The engine has no real-time major employment data; `major_exit_fit` uses keyword matching only.
- `school_major_strength` is accurate only when `major_strength_level` or `school_industry_background` is populated in the admission unit.
- Scores are relative within a case; do not compare scores across different cases.
- Fit scores are not a substitute for the `major_exit_analyzer` profiles, which provide deeper career exit analysis.
