---
name: gaokao-plan-generator
description: "Multi-strategy Gaokao volunteer plan generator. Use when Codex needs to assemble safety-first, employment-first, school-platform, major-first, city-first, or public-sector volunteer plans from filtered, risk-ranked, and fit-scored admission units. Explicitly handles units with data gaps — excludes them from final plan and explains why."
---

# Gaokao Plan Generator

## Role

Generate multiple volunteer plans from validated candidate, risk, and fit data. Handle data gaps explicitly: units without sufficient rank data or with unresolved hard-filter flags are excluded from final plans and documented — not silently dropped.

---

## Workflow

1. Load hard-filter results, risk results, and fit scores.
2. Separate units into: usable pool, not-as-safety pool, excluded pool, data-gap pool.
3. For each strategy, sort and slot units into 冲/稳/保 categories.
4. Validate that each plan has all three categories and at least one true safety unit.
5. Append `fallback_guidance` (征集志愿 instructions).
6. Append 7-item `final_review_checklist`.

---

## Unit Pools

| Pool | Condition | Treatment |
|------|-----------|----------|
| Usable | `hard_status ∈ {pass, not_as_safety}` + rank data available | Can enter plan in 冲/稳/保 slots |
| Not-as-safety | `hard_status = not_as_safety` | Can be 冲/稳, must be excluded from 保 slot |
| Data-gap | No rank data, or rank confidence = none | Excluded from final plan; listed as "待补充数据" |
| Excluded | `hard_status ∈ {exclude, not_final_plan}` | Excluded entirely; listed with reason |

---

## 冲稳保 Slot Assignment

| Category | S-level range | Conditions |
|----------|--------------|-----------|
| 冲 (Rush) | S1–S3 | `can_be_rush = true` |
| 稳 (Stable) | S3–S4 | `can_be_stable = true` |
| 保 (Safety) | S5 | `can_be_safety = true`; not in not-as-safety pool; confidence ≥ medium |

A unit can occupy 稳 and 保 slots in different strategy plans.

---

## Strategy Types

| Strategy | Key sorting priority | Suitable for |
|----------|---------------------|-------------|
| `safety_first` | 保 → 稳 → 冲 | 风险偏好保守；家庭容错低 |
| `employment_first` | Employment tags first | 本科就业优先；国企/电网 |
| `school_platform` | S-level first; school name second | 愿意适度冲刺换学校平台 |
| `major_first` | personal_preference score | 专业明确；不愿被调剂 |
| `city_first` | city_industry_fit score | 有明确城市偏好或家庭约束 |
| `public_sector` | Public sector career tags | 目标公务员/教师/医疗 |

---

## Plan Warnings

Generate `overall_warning` when:
- Any of 冲/稳/保 categories is absent from the plan
- No unit qualifies as true safety (S5 + T0–T2 + confidence ≥ medium)
- All safety candidates are `not_as_safety` (e.g., candidate refused adjustment everywhere)
- Volatile units (大小年) form the majority of one category

---

## fallback_guidance (征集志愿指引)

Every plan includes:

| Field | Content |
|-------|---------|
| `current_batch` | Target batch name |
| `mechanism` | 平行志愿退档机制说明 |
| `at_risk_volunteer_count` | Count of pure rush units |
| `has_real_safety` | Whether a genuine safety exists |
| `volatile_unit_count` | Count of 大小年-flagged units |
| `summary` | One-sentence risk posture summary |
| `supplementary_checklist` | 4-item post-withdrawal action list |

---

## final_review_checklist (7 items)

1. 所有招生单元绑定当年官方招生计划（或明确标注为"以上一年计划为参考"）。
2. 所有保底项同时满足录取风险（S5+）和调剂风险（T0–T2）要求。
3. 专业组内不存在考生绝对排斥专业，或已标记 `not_as_safety`。
4. 服从调剂范围未含绝对排斥专业，或退档风险已向家庭说明。
5. 历史位次波动较大（`is_volatile = true`）的单元未被描述为稳定确定。
6. 征集志愿指引（`fallback_guidance`）已包含在输出中。
7. 报告文本无录取承诺语言。

---

## Script Entry (Optional)

```powershell
python -m decision_engine.plan_generator --input <case.json> \
  --hard-filter-results <hard-filter.json> \
  --risk-results <risk.json> \
  --output <volunteer-plan.json>
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/config/plan_generation_rules.yaml` | Slot rules and thresholds |
| `../../shared/schemas/volunteer_plan.schema.json` | Output schema |

## Boundaries

- Do not invent admission units — only use units from the collected pool.
- Do not include data-gap units in final plan — list them explicitly as excluded.
- `fallback_guidance` is informational only; it does not alter volunteer rankings.
