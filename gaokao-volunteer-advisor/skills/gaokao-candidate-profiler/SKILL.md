---
name: gaokao-candidate-profiler
description: "Candidate profile and strategy profile builder for Gaokao planning. Use when Codex needs to collect or structure candidate province, score, rank, subjects, budget, adjustment preference, physical limits, major preferences, career goals, family constraints, and risk style. This is always the first step — do not start data collection or decision-making without a complete A-layer profile."
---

# Gaokao Candidate Profiler

## Role

Convert user-provided information into a structured `candidate_profile`. This is the entry point for all planning workflows. The profile drives every subsequent data collection and decision step — unclear or missing A-layer fields will cause all downstream steps to fail or produce unreliable results.

---

## Workflow

**Note**: In the full planning workflow, this skill runs AFTER `gaokao-intake-diagnostic` and `gaokao-major-funnel`. When `direction_profile` is available from the funnel, major preferences and exclusions are already determined — do not re-ask them.

1. **先检查 direction_profile**：如果 `gaokao-major-funnel` 已输出 `direction_profile`，直接从中填充以下字段，不要重新询问：
   - `preferred_majors` ← `direction_profile.primary_directions + secondary_directions`
   - `rejected_majors` ← `direction_profile.soft_excluded`
   - `absolutely_rejected_majors` ← `direction_profile.hard_excluded`
   - 默认策略 ← `direction_profile.suggested_strategy`

2. **先解析后补问**：无论用户提供多少信息，先提取所有可解析的字段，然后只追问 A 层中仍然缺失的字段。不要询问用户已经说过的内容。

3. Once A-layer is complete, collect remaining B-layer fields not yet covered by direction_profile.

4. Capture C-layer refinements when offered — do not ask for them all at once.

5. 如果没有运行过 `gaokao-major-funnel`（单独调用此技能时）：
   - Before asking about `absolutely_rejected_majors` vs `rejected_majors`, explain the difference: 绝对排斥 = 即使被调剂也会退档；排斥 = 不希望但可接受。分类错误会导致 not_as_safety 或 exclude 误判。
   - Ask about major preferences using open-ended questions before presenting categories.

6. Validate profile with the deterministic script when structured data is available. The script now auto-infers `exam_model` and validates score-rank consistency — do not ask users for `exam_model` manually; instead report what the system inferred.

7. Emit explicit stop conditions and downstream risk notes for any missing fields.

---

## Field Priority Tiers

### A-Layer — Hard Stop (required before any data collection)

| Field | Why it blocks everything | How to collect |
|-------|-------------------------|---------------|
| `province` | All data searches are province-specific | "你在哪个省参加高考？" |
| `year` | Determines which year's data to search | "你参加的是哪一年的高考？" |
| `subject_category` | All major-group filtering depends on this | "你选的是物理类还是历史类？（或理工/文史）" |
| `score` | Reference point for rank estimation | "你的高考成绩是多少分？" |
| `rank` | Primary input for S-level calculation | "你在全省的位次排名是多少？" |
| `policy_bonus_points` | Bonus points shift effective rank significantly | "你有高考加分政策吗？有的话是多少分？没有填0。" |
| `effective_rank` | Actual rank used for admissions (post-bonus) | 若 policy_bonus_points > 0："加分后，你的实际投档位次是多少？"（可从省招考院官网查询） |
| `target_batch` | Scopes the admission unit search | "你想报本科批/一本批还是其他批次？" |
| `foreign_language_type` | Triggers hard exclusion for some units | "你高考外语考的是英语还是其他语种？" |

> **S 级计算优先使用 `effective_rank`**（加分后实际位次）；`policy_bonus_points = 0` 时 `effective_rank = rank`。

### B-Layer — Strategy Required (collect before generating plans)

| Field | What it enables |
|-------|----------------|
| `preferred_majors` | Major-first sorting; target school list construction |
| `absolutely_rejected_majors` | Hard-filter `not_as_safety` and adjustment scope checks |
| `rejected_majors` | Exclusion filter and adjustment risk assessment |
| `career_goals` | Career-path routing; employment-first strategy |
| `can_accept_adjustment` | T-level and `candidate_refused_adjustment` hard rule |
| `budget_per_year` + `budget_type` | Cost hard-filter thresholds |
| `family_constraints` | Safety-first requirement, private college, postgraduate support |

### C-Layer — Enrichment (collect when offered; do not demand)

| Field | What it improves |
|-------|----------------|
| `risk_preference` | Calibrates rush/stable/safety proportions |
| `preferred_cities` | City-industry dimension in fit scoring |
| `physical_exam_limits` | Physical exam hard-filter rules |
| `single_subject_scores` | Single-subject floor checks |
| `oral_test_status` | Oral test hard-filter |
| `selected_subjects` | Subject combination validation for 新高考 provinces |
| `upgrade_intent` | 触发专升本路径规划和 upgrade_path_preview 生成 |
| `can_accept_junior_college` | 是否接受专科批录取（混批规划场景） |
| `stakeholder_views` | 触发家庭分歧检测（`/gaokao-stakeholder-alignment`）与 consensus_status 标注 |
| `decision_dynamics` | 记录谁实际拍板、考生自主度，校准协商基调 |

> **家庭意见采集（条件触发）**：当考生或家长提及父母/亲戚/老师对志愿有不同看法、或决策并非考生独自做主时，**先采集考生本人偏好，再逐位采集影响人意见**，写入 `stakeholder_views`（每位含 `label`、`influence_weight`、`preferred_majors`/`rejected_majors`、`preferred_cities`/`rejected_cities`、`priority`、`risk_attitude`、`nonnegotiables`、`rationale`）。同时采集 `decision_dynamics`（`primary_decider`、`candidate_autonomy_level`）。
>
> **关键区分**：预算、就近等**事实型约束**仍写入 `family_constraints`；`stakeholder_views` 只记录**观点**，避免重复。采集后触发 `/gaokao-stakeholder-alignment` 做分歧检测——该技能只检测与并列呈现，绝不替任何一方改写录取风险或排序。

> **专科/升本意向问题（条件触发）**：当 `target_batch` 含"专科"、分数明显低于省级本科线、或考生主动提及专升本时，追问以下两项：
> 1. "你是否明确希望通过专科→专升本方式最终获得本科学历？（是/否/不确定）"
> 2. "如果是，有目标本科专业方向吗？（填入 preferred_majors）"
>
> 将答案写入 `upgrade_intent`（"junior_to_bachelor" / "none" / null）。`upgrade_intent = "junior_to_bachelor"` 时，后续触发 `/gaokao-vocational-upgrade-path` 技能。

> **新高考省份特殊规则**：若考生所在省实行 3+1+2 或 3+3 科目选择模式（如广东、湖南、湖北、重庆、辽宁、河北、江苏、福建、浙江、上海等），`selected_subjects` 必须在 B 层完成收集，否则无法完成选科过滤。遇到这些省份，立即提升 `selected_subjects` 优先级并主动询问。

---

## Candidate Type Classification

Based on collected B-layer data, classify:

| Type | Key signals | Default strategy |
|------|------------|-----------------|
| 就业优先型 | `must_undergraduate_employment`, career goals include 国企/电网/公务员 | `employment_first` |
| 升学规划型 | `can_support_postgraduate`, career goals include 科研/研究生 | `school_platform` |
| 专业明确型 | Strong `preferred_majors`, high personal preference weight | `major_first` |
| 城市导向型 | `preferred_cities` specified, near-home constraint | `city_first` |
| 保守稳健型 | `risk_preference` = 保守, `family_constraints.can_accept_private_college = false` | `safety_first` |

---

## Downstream Risk Notes

Emit these when relevant:

- If `absolutely_rejected_majors` is populated → remind user to check adjustment scope of any school group they consider
- If `can_accept_adjustment = false` → all units with adjustment require `not_as_safety` flag
- If `can_support_postgraduate = false` AND target majors have high postgraduate dependency → flag career path mismatch
- If `budget_type = hard` → any unit over budget is an automatic exclude

---

## Required Stop Conditions

| Missing field | Effect |
|---------------|--------|
| Province | Cannot search any data — hard stop |
| Rank | Cannot compute S-level — hard stop for formal plan |
| Subject category | Cannot filter admission units — hard stop |
| Target batch | Cannot scope data search — hard stop |

---

## Script Entry (Optional)

```powershell
python -m decision_engine.validate_candidate --input <case.json> --output <validation.json>
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/candidate_profile.schema.json` | Profile schema |
| `../../shared/references/candidate_questionnaire.md` | Question guide and field mapping |
| `../../shared/config/tag_dictionary.yaml` | Tag definitions |
