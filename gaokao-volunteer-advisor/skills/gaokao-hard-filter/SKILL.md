---
name: gaokao-hard-filter
description: "Hard eligibility filtering for Gaokao admission units. Use when Codex needs to exclude or restrict units based on subject mismatch, physical exam conflicts, single-subject requirements, foreign language type, budget, campus, major-group rejection, adjustment scope conflicts, or candidate adjustment refusal. When required data (charter, plan) was not found during collection, applies conservative defaults rather than blocking."
---

# Gaokao Hard Filter

## Role

Apply deterministic binary rules to each admission unit after data collection. Rules are pass/fail — no partial credit. When a required data field is missing (e.g., charter not found), apply the **conservative default** rather than treating it as a pass.

---

## Conservative Defaults for Missing Data

| Missing data | Conservative default |
|-------------|---------------------|
| Charter not found | `not_as_safety` + `manual_review_required` (cannot verify adjustment rules) |
| `selected_subject_requirement` unknown | `manual_review_required` |
| Physical exam restrictions unknown | `manual_review_required` |
| `adjustment_major_list` unknown | T-level unknown; unit cannot be confirmed as safety |
| Tuition not found | `manual_review_required` if budget constraint exists |

---

## Workflow

1. For each unit, check data collected by `gaokao-admission-unit`.
2. Apply rules in category order (data completeness → subject → physical → cost → major group → adjustment).
3. Assign the highest-severity status triggered.
4. Record all matched rules and their explanations.

---

## Status Levels

| Status | Meaning | Downstream effect |
|--------|---------|------------------|
| `pass` | No rules triggered | Eligible for all downstream steps |
| `not_as_safety` | Cannot be used as 保底 | Must exclude from safety slot |
| `manual_review_required` | Human must verify before proceeding | Cannot approve final plan until resolved |
| `not_final_plan` | Cannot enter final volunteer order | Remove from usable pool |
| `exclude` | Hard exclusion | Remove entirely; carry to `excluded_units` |

---

## Rule Categories

### 数据完整性
| Rule | Status |
|------|--------|
| Official admission plan not found (current year) | `not_final_plan` |
| Charter not found after search | `not_as_safety` + `manual_review_required` |
| Source conflict detected | `manual_review_required` |

### 选科要求
| Rule | Status |
|------|--------|
| `selected_subject_requirement` unknown | `manual_review_required` |
| Candidate subjects do not satisfy requirement | `exclude` |

### 体检与单科
| Rule | Status |
|------|--------|
| Color blindness restriction (candidate affected) | `manual_review_required` |
| Single subject minimum score not met | `exclude` |
| Foreign language type mismatch | `exclude` |
| Oral test required, status not confirmed | `manual_review_required` |

### 费用与校区
| Rule | Status |
|------|--------|
| Tuition exceeds hard budget | `exclude` |
| Tuition exceeds soft budget | `manual_review_required` |
| Rejected campus confirmed | `exclude` |

### 专业组可接受性
| Rule | Status |
|------|--------|
| `absolutely_rejected_majors` overlaps any unit major | `not_as_safety` — 不得作为保底 |
| All unit majors are in `rejected_majors` (每一项都不被接受) | `exclude` — 全部专业都不接受，排除 |
| `absolutely_rejected_majors` overlap with all unit majors (硬排斥覆盖全部) | `exclude` — 绝对排斥专业覆盖全部单元专业，排除 |

> **逻辑说明**: `rejected_majors`（软排斥）只有在该单元所有专业都被软排斥时才触发 `exclude`；单个软排斥专业不触发硬过滤（留给风险排序处理）。`absolutely_rejected_majors`（硬排斥）只要出现就触发 `not_as_safety`；若所有专业都是硬排斥则升级为 `exclude`。这与 Python 脚本 `hard_filter.py` 中的逻辑一致。

### 调剂范围（Stage 14）
| Rule | Status |
|------|--------|
| `adjustment_major_list` contains absolutely rejected major | `not_as_safety` + `manual_review_required` |
| `adjustment_major_list` contains rejected major | `manual_review_required` |
| Candidate refused adjustment AND unit has adjustment | `not_as_safety` |

---

## Script Entry (Optional)

```powershell
python -m decision_engine.hard_filter --input <case.json> --output <hard-filter.json>
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/config/hard_filter_rules.yaml` | Rule definitions and thresholds |
| `../../shared/schemas/hard_filter_result.schema.json` | Output schema |

## Boundaries

- Do not rescue a hard-failed unit because its school or major seems attractive.
- `not_as_safety` does not remove the unit from non-safety slots.
- All `manual_review_required` items must be resolved before plan approval.
- Missing data → conservative default, never silent pass.
