---
name: gaokao-explanation-builder
description: "Explanation builder for Gaokao recommendations and exclusions. Use when Codex needs to explain why a unit is recommended, excluded, placed in rush/stable/safety, risky for adjustment, or requires manual review. Converts structured decision outputs into family-readable text. Explicitly communicates data quality and gaps — never implies more certainty than the data supports."
---

# Gaokao Explanation Builder

## Role

Convert structured decision-engine outputs into clear, family-readable explanations for each recommendation and exclusion. Communicate data quality issues honestly — when conclusions are based on limited data, say so. Never imply certainty beyond what the evidence supports.

---

## Workflow

1. Load all available structured outputs: hard-filter, risk-ranker, fit-scorer, major-exit-analyzer, plan-generator.
2. For each usable unit, build a unit explanation covering: rank basis, risk level, fit highlights, concerns, and data limitations.
3. For each excluded unit, build an exclusion explanation with: which rule fired, what it means for the family, whether manual review can change the outcome.
4. Summarize strategy rationale in one paragraph.
5. Collect volatile unit notes (大小年 warnings) separately.
6. Write final notes from `fallback_guidance`.

---

## Per-Unit Explanation Structure

```
【学校名称 — 专业组名称】
类别：冲 / 稳 / 保 / 待复核

推荐原因：
  [Why this unit was selected for this slot]

录取风险：
  [S-level in plain language; rank gap; confidence level]
  [If volatile: "历史位次波动明显，存在大小年风险，不应仅凭单年数据判断"]
  [If low confidence: "仅有X年历史数据，录取概率估算误差较大"]

调剂风险：
  [T-level in plain language; adjustment scope implication]

专业亮点：
  [Top fit dimensions ≥ 7.5 in plain language]

注意事项：
  [Concerns from hard-filter, low-scoring dimensions, data gaps]

数据局限：
  [What data was missing or low-confidence; what the family should verify]
```

---

## Exclusion Explanation Structure

```
【学校名称 — 专业组名称】已排除

排除原因：
  [Which rule fired, in plain language]

对家庭的含义：
  [What this means practically — e.g., "若填入此志愿且被调剂至护理学，将面临退档风险"]

是否可通过人工复核救援：
  [是/否，说明条件]
```

---

## Communication Rules

| Situation | Required language |
|-----------|------------------|
| `is_volatile = true` | Explicitly warn: "此院校历史录取位次年际波动明显（大小年），不宜仅凭近一年数据判断" |
| `out_of_province_warning = true` | "省外院校在本省招生名额极少（X人），年际波动更大，需谨慎" |
| `adjustment_scope_contains_absolutely_rejected` | "若服从调剂，存在被调剂至[专业]的风险，该专业在考生绝对排斥列表中" |
| Confidence = low | "该估算基于仅X年历史数据，置信度较低，建议以更多年份数据核对后再决策" |
| KB gap | "该专业暂无知识库数据，出口分析基于人工搜索结果，建议由专业顾问进一步核实" |
| Data not found | "该校[X类数据]未能找到，相关判断存在不确定性" |

---

## Script Entry (Optional)

```powershell
python -m decision_engine.explanation_builder \
  --plan <volunteer-plan.json> \
  --hard-filter-results <hard-filter.json> \
  --risk-results <risk.json> \
  --fit-scores <fit-scores.json> \
  --major-exit-profiles <major-exit.json> \
  --output <explanation.json>
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/references/safety_rules.md` | Forbidden language patterns |
| `../../shared/references/explanation_templates.md` | Sentence templates |

## Boundaries

- Do not change risk levels, categories, or exclusion decisions.
- Do not add facts not present in structured inputs or confirmed by search.
- Do not imply certainty beyond what the data confidence level supports.
- Avoid admission promise language in all explanations.
