---
name: gaokao-admission-unit
description: "Current-year admission unit data collector and matcher for Gaokao planning. Use when Codex needs to search for a school's current-year admission plan, charter rules, and historical rank data for a candidate's province and batch. This is the primary data collection step — search online sources before structuring data into admission units."
---

# Gaokao Admission Unit

## Role

Search for and structure real admission unit data for each target school. This skill is the primary data collection point in the planning workflow. For every school under consideration, go online and find current-year admission plans, charter rules, and historical rank data before applying any decision framework.

---

## Workflow

### Step 1 — Determine Scope

From candidate profile:
- Province, year, batch, subject category
- Volunteer unit type (from `gaokao-province-rules`)
- Target school list (from master-controller Step 3, or from user input)

---

### Step 2 — For Each Target School, Search Three Types of Data

#### 2A — Current-Year Admission Plan

What to find: major group structure, plan count per group, tuition, campus, subject requirements.

Search strategy (in order):
1. School official recruitment website → 招生计划 / 招生简章 / 分省计划
2. Provincial exam authority website → 招生计划查询
3. 阳光高考 gaokao.chsi.com.cn → 数据查询 → 计划查询
4. Search: "[学校名称] [省份] [年份] 招生计划" OR "[学校名称] [年份] 分省计划"

Record: source URL, publication date, plan count for each group in the candidate's province.

> **If not yet released:** Note as "当年招生计划尚未公布，以[上一年]年计划为参考，最终以官方公布为准". Use prior-year plan for preliminary analysis only.

---

#### 2B — School Admission Charter

What to find: adjustment rules, subject requirements, physical exam restrictions, tuition, transfer-major policy, adjustment major scope.

Search strategy (in order):
1. School official recruitment website → 招生章程
2. Search: "[学校名称] [年份] 招生章程"
3. 阳光高考 → 院校库 → 该院校 → 招生章程
4. **Fallback**: If current-year charter not yet released, search "[学校名称] [上一年份] 招生章程" and flag explicitly as "上年章程，当年章程尚未发布"

Key sections to extract:

| What to extract | Charter section |
|----------------|----------------|
| 服从调剂范围 | 录取规则 / 专业录取 |
| 色觉要求 | 体检要求 |
| 单科成绩要求 | 录取规则 |
| 学费标准 | 收费标准 |
| 校区分配 | 校区说明 / 学校概况 |
| 转专业政策 | 转专业相关章节 |

> **If current-year charter not yet found, try prior year:** Set `charter_source = "[学校名称]_[上一年份]_招生章程"` and `charter_year = 上一年份`. This allows T-level estimation with a clear caveat, rather than a total block.

> **If no charter found at all (current or prior year):** Flag as `charter_missing`. The unit defaults to `not_as_safety` + `manual_review_required`.

**Source conflict detection**: If two sources give different values for the same field (e.g., different plan counts, different tuition):
- Set `source_conflict = true` on the unit
- Record both values in `conflicting_values` with their respective source URLs
- Do NOT pick one silently — flag for manual review

---

#### 2C — Historical Rank Data (3+ Years)

What to find: minimum admission rank (最低录取位次) for this school's major group in the candidate's province, for each of the past 3+ years.

Search strategy:
1. Provincial exam authority → 历年录取数据 / 录取查询
2. School official recruitment website → 历年录取 / 招生数据
3. 阳光高考 → 院校库 → 选该院校 → 历年录取 → 选省份
4. Search: "[学校名称] [省份] [年份] 录取最低位次" OR "[学校名称] 历年录取 [省份]"

Collect for each year found: year, minimum rank, plan count. Note which data level it is (major-group line / school line).

| Data availability | Confidence label |
|------------------|----------------|
| 3+ years, major-group level | High |
| 2 years | Medium |
| 1 year | Low |
| 0 years | None — unit excluded from final plan |

---

### Step 3 — Structure as Admission Unit

Fill `admission_unit` fields from collected data. Leave fields null when not found — do not invent values.

**Minimum required for any analysis:**
- `unit_id`, `university_name`, `province`, `batch`, `subject_group`
- `majors` (at minimum, major names from the plan)
- At least 1 year of `historical_admission`

**Required for final plan inclusion:**
- `plan_count` (current year, or prior year flagged as preliminary)
- Charter evidence (or explicit "charter searched, not found" note)
- 2+ years `historical_admission`

---

### Step 4 — Report Data Quality Per Unit and Write source_records

For each unit, explicitly state:

```
[学校名称] [专业组]:
- 招生计划: [找到/未找到] — 来源: [URL], 发布时间: [日期], 权威等级: [A1/B1/C]
- 章程: [找到/未找到/上年fallback] — 来源: [URL], 版本: [年份]
- 历史位次: [X年数据] — [年份:位次来源, ...]
- 整体数据质量: [高/中/低/缺失]
```

并将来源信息写入 admission_unit JSON 的 `source_records` 字段（格式见 `gaokao-source-governance` Per-Unit Source Summary）。`source_records` 是报告层引用的唯一结构化来源，缺失时报告只能标注"来源未记录"。

---

## Stage 14 Fields to Populate When Found

| Field | Where to find | Impact |
|-------|--------------|--------|
| `school_province` | School's location | Out-of-province small-quota detection |
| `postgraduate_rate` | School research/graduate school website, or annual report | `school_platform` fit score |
| `transfer_major_policy` | Charter transfer section | `gaokao-university-profile`, fit scoring |
| `adjustment_major_list` | Charter adjustment scope | `gaokao-hard-filter` rejection check |
| `employment_rate_official` | School annual 就业质量报告 (published on school official website, typically under 信息公开 or 招生就业). Search: "[学校名称] [最近年份] 毕业生就业质量年度报告". Extract: 毕业去向落实率 (overall and by college/discipline). Enter as decimal (0~1). | `major_exit_fit` fit score: ≥ 0.95 → +1.0; < 0.75 → -1.0 |
| `dual_high_classification` | MOE official 双高计划 list. Search: "中国特色高水平高职学校和专业建设计划建设单位名单". Two batches: 2019 (first round, 56 High-level schools + 141 High-level discipline groups) and 2023 (second round, announced 2024). Set `dual_high_classification` to "A" (A档) or "B" (B档). Also populate `dual_high_year` (2019 or 2023). Note: 国家示范/骨干高职 ARE NOT automatically 双高 — check the official list. | `school_platform` fit score: A → max(7.5); B → max(6.5) |
| `is_converted_independent_college` | MOE 独立学院转设公示. Search: "教育部关于同意[原独立学院名]转设为[现校名]的函" OR "[学校名称] 独立学院转设". Key indicator: school name recently changed (e.g., former XXX学院 → XXX学院, or added "学院" suffix), or the school charter explicitly states it was converted from an independent college. Set `true` only with official MOE document evidence. | `hard_filter`: triggers `manual_review_required`; `school_platform`: -1.0 |

---

## Volunteer Unit Type Mapping

| Province type | Unit structure | `unit_id` format |
|--------------|----------------|-----------------|
| 院校专业组 | School + major group bundle | province_year_batch_schoolcode_groupcode |
| 专业+院校志愿 | Each major+school is a separate unit | province_year_batch_schoolcode_majorcode |
| 院校志愿 | One unit per school | province_year_batch_schoolcode |

---

## Data Sources

See `../../shared/references/data_sources.md` — sections 2, 3, 4.

---

## Script Entry (Optional)

When structured candidate and province-rule data is already available, candidate validation can be run:

```powershell
python -m decision_engine.validate_candidate --input <case.json> --output <result.json>
```

**Note**: There is no standalone admission-unit Python script. Admission-unit data is collected online by this skill (Steps 1–3), then validated when downstream scripts (`hard_filter`, `risk_ranker`, `fit_scorer`, `plan_generator`) consume the `admission_units` list from the case file.

---

## Boundaries

- Do not invent admission data. If not found after searching, mark as missing.
- Do not assume the prior year's plan applies to the current year without flagging.
- `adjustment_major_list` must come from actual charter text, not inferred from major group composition.
- Do not hard-filter or risk-rank here — pass structured units to `gaokao-hard-filter`.
