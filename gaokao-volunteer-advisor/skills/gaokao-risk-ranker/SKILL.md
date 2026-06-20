---
name: gaokao-risk-ranker
description: "Admission and adjustment risk ranking for Gaokao volunteer units. Use when Codex needs to classify S0-S6 admission risk and T0-T4 adjustment risk. Searches for historical rank data when not already provided. Applies volatility detection (大小年), out-of-province small-quota detection, and explicit confidence levels based on data quality."
---

# Gaokao Risk Ranker

## Role

Compute admission risk (S0–S6) and adjustment risk (T0–T4) for each admission unit. When historical rank data has not been pre-collected, search for it before computing risk levels. Output explicit confidence levels based on the quality and quantity of data found.

---

## Workflow

### Step 1 — Check Data Availability

For each unit, check if historical rank data was already collected by `gaokao-admission-unit`. If not:

**Search historical rank data:**
1. Provincial exam authority → 历年录取数据
2. School official recruitment website → 历年录取
3. 阳光高考 → 院校库 → 历年录取 → 选省份
4. Search: "[学校名称] [省份] 历年录取最低位次 [专业组名称]"

Collect at least 3 years of minimum admission rank (最低录取位次). Note which years were found and the data level (专业组线 / 院校线).

---

### Step 2 — Compute Admission Risk (S-Level)

Base level from rank comparison (candidate rank vs. historical min_rank):

| Candidate rank position relative to historical strictest | Base S-level |
|----------------------------------------------------------|-------------|
| Rank much worse than historical min (>20% gap) | S1 — 极高风险 |
| Rank slightly worse than historical min (5–20%) | S2 — 冲刺 |
| Rank roughly at historical min (within 5%) | S3 — 偏冲 |
| Rank better than historical min (5–20% ahead) | S4 — 稳妥 |
| Rank clearly better (20–40% ahead) | S5 — 保底 |
| Rank far ahead (>40%) | S6 — 过度保守 |

Note: "rank" is a numerical position where a **smaller number = better rank**.

---

### Step 3 — Apply Adjustments

**Downgrade (increase risk) triggers:**
- Plan count decreased year-over-year → downgrade 1 step
- Major group changed from prior year → downgrade 1 step + flag
- Hot major (AI、医学等) added to group → downgrade 1 step
- 大小年检测: `rank_volatility()` CV > 0.15 OR rank range > 20% of strictest rank → downgrade 1 step + add `volatile_warning`
- Out-of-province school AND plan_count ≤ 5 → downgrade 1 step + add `out_of_province_notes`
- Only school-level historical data (no major-group level) → downgrade 1 step

**Upgrade (decrease risk) trigger:**
- Plan count increased significantly (>20%) → upgrade 1 step (with note)

---

### Step 4 — Compute Adjustment Risk (T-Level)

| Condition | T-level |
|-----------|---------|
| No adjustment in this group | T0 — 无调剂 |
| Has adjustment; all adjustable majors are acceptable | T1 — 低风险 |
| Has adjustment; adjustable majors include some rejected | T2 — 中等 |
| Has adjustment; adjustable majors include absolutely rejected | T3 — 高风险 |
| Candidate refused adjustment AND unit has adjustment | T4 — 不可接受 |

Source for adjustable major scope: charter `adjustment_major_list` if available; otherwise mark T-level as "unknown — charter needed".

---

### Step 5 — Assign Confidence and Can-Be Flags

| Historical data | Confidence | `can_be_safety` eligible |
|----------------|-----------|------------------------|
| 3+ years, major-group level | High | Yes (if S5) |
| 2 years | Medium | Yes, with note |
| 1 year | Low | No — cannot use as safety |
| 0 years | None | Unit excluded from final plan |

`can_be_rush` = S1–S3 (admission risk acceptable for a stretch attempt)
`can_be_stable` = S3–S4
`can_be_safety` = S5 + adjustment risk T0–T2 + confidence medium or higher

---

## S-Level Reference

| Level | Label | Interpretation |
|-------|-------|---------------|
| S0 | 禁止 | Hard exclusion applies; do not enter plan |
| S1 | 极高风险 | High probability of not being admitted |
| S2 | 冲刺 | Admission probability ~30–50% |
| S3 | 偏冲 | Admission probability ~50–70% |
| S4 | 稳妥 | Admission probability ~70–85% |
| S5 | 保底 | Admission probability 85%+ |
| S6 | 过度保守 | Score significantly above admission threshold; wasted potential |

## T-Level Reference

| Level | Label | Interpretation |
|-------|-------|---------------|
| T0 | 无调剂 | Admitted directly to preferred major |
| T1 | 低调剂风险 | Adjustment scope fully acceptable |
| T2 | 中等 | Adjustment scope includes some unwanted majors |
| T3 | 高调剂风险 | Adjustment scope includes absolutely rejected majors |
| T4 | 不可接受 | Candidate refused all adjustment; unit has adjustment → dropout risk |

---

## Data Sources

See `../../shared/references/data_sources.md` — section 3 (历史录取位次).

## Script Entry (Optional)

```powershell
python -m decision_engine.risk_ranker --input <case.json> --hard-filter-results <hard-filter.json> --output <risk.json>
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/config/risk_rules.yaml` | Risk rules and thresholds |
| `../../shared/schemas/risk_assessment.schema.json` | Output schema |
| `../../shared/references/data_sources.md` | Where to find historical rank data |

## Boundaries

- Do not score value or generate plan order.
- When rank data is missing, do not guess S-level — mark as excluded.
- Do not override S-levels that have been downgraded by volatility or out-of-province logic.
- Confidence level must be carried forward to `gaokao-plan-generator` and `gaokao-final-reviewer`.
