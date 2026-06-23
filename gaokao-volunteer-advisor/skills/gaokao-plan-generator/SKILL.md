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
| `ordinary_balanced` | fit total (major_exit 30% + family 25% + city 20% + preference 15% + platform 10%) | **默认兜底策略**：无强烈信号的普通家庭考生；聚焦就业出口、可承受费用、城市机会 |

### ordinary_balanced 策略说明

`ordinary_balanced` 是第7种策略，也是无强烈偏好信号时的**自动兜底策略**（取代原来的 `safety_first` 默认值）。

触发条件（`fit_scorer._detect_strategy()` 自动检测）：
- 无"保守/稳妥"、"电网/国企/本科就业"、"考研/深造"、"专业优先"、"城市/留城"、"考公/考编"等信号
- 风险偏好未明确声明"进取/冲/激进"

适用信号：
- 分数处于省内中低段（无明确目标平台需求）
- 家庭预算有限或中等
- career_goals 为空或仅含"稳定"、"就业"等泛化词汇

评分权重（`strategy_weights.yaml`）：

```yaml
ordinary_balanced:
  major_exit_fit: 0.30   # 出口清晰、专科就业/升本率高
  family_fit: 0.25       # 费用在预算内
  city_industry_fit: 0.20 # 城市机会与专业集群匹配
  personal_preference: 0.15
  school_platform: 0.10
```

### 专升本路径块（upgrade_path_preview）

当 `candidate.upgrade_intent = "junior_to_bachelor"` 时，`plan_generator` 自动生成 `upgrade_path_preview`：

```json
{
  "stage": "vocational_selection",
  "target_bachelor_majors": [...],
  "estimated_transfer_rate": 0.35,
  "top_transfer_schools": [],   // 由 /gaokao-vocational-upgrade-path 在线补充
  "pathway_notes": "建议优先选报升本率较高的专科单元..."
}
```

- `top_transfer_schools` 在本步骤为空，需由 `/gaokao-vocational-upgrade-path` 技能搜索补充
- 双高A类职院在 `school_platform` 维度等同于普通公办本科层级（score ≥ 7.5），双高B类≥6.5
- `undergraduate_transfer_rate ≥ 0.40` 时 school_platform 额外 +2.0（仅对 upgrade_intent 候选人）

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
