---
name: gaokao-major-confusion-guard
description: "Similar-major confusion and misreporting guard for Gaokao planning. Use when Codex needs to distinguish confusing majors such as clinical medicine versus medical technology, computer versus software versus AI, electrical versus automation versus electronic information, law versus public administration, or teacher-training versus non-teacher majors. Also handles transfer-major policy checks and adjustment scope rejection conflicts."
---

# Gaokao Major Confusion Guard

## Role

Prevent wrong recommendations caused by:
1. **望名生义** — major name sounds appealing but the actual curriculum/career diverges from expectations
2. **调剂陷阱** — adjustment (服从调剂) scope contains majors the candidate explicitly rejects
3. **转专业误判** — candidate assumes transfer is easy; actual policy is restricted or closed

## Script Entry

```powershell
# Analyze exit profile for a single major (望名生义检查)
python -m decision_engine.major_exit_analyzer --major "人工智能" --output evaluations\generated\major_exit_ai.json

# Analyze all majors in a case, check real exit vs candidate expectations
python -m decision_engine.major_exit_analyzer \
  --input evaluations\sample_cases\case_ordinary_family_employment.json \
  --candidate evaluations\sample_cases\case_ordinary_family_employment.json \
  --output evaluations\generated\major_exit_profiles.json

# Run hard filter to surface adjustment scope rejection conflicts
python -m decision_engine.hard_filter \
  --input evaluations\sample_cases\case_ordinary_family_employment.json \
  --output evaluations\generated\hard_filter_results.json
```

## 望名生义 High-Risk Pairs

| Major Name (看起来像) | 实际内容 | 混淆风险 |
|----------------------|---------|---------|
| 人工智能 | 数学+编程密集，非"教机器说话" | 高 |
| 计算机科学与技术 | 理论+底层，非产品/设计 | 中 |
| 临床医学 | 5年+规培，本科就业弱 | 高 |
| 护理学 | 临床实操，非医学研究 | 高 |
| 法学 | 背诵写作密集，普通院校竞争激烈 | 中 |
| 矿业工程 | 野外/矿山现场，非室内研究 | 中 |
| 行政管理 | 考公加成，非管理学 | 低 |
| 环境科学 | 本科就业弱，读研依赖高 | 中 |

When `major_exit_analyzer` returns `evidence.rule_based: true` with a KB hit, use the `career_profile.career_notes` and `risk_profile.risk_notes` to explain the mismatch.
When the major is NOT in the KB, surface `evidence.gaps` and recommend human expert review.

## 调剂专业组可接受性检查

The `hard_filter` engine automatically checks `adjustment_major_list` (if populated in the admission unit) against candidate `absolutely_rejected_majors` and `rejected_majors`. Surface these findings:

| hard_filter rule | Meaning | Action |
|-----------------|---------|--------|
| `adjustment_scope_contains_absolutely_rejected` | 调剂范围含绝对排斥专业 | 不得保底；向家庭说明退档风险 |
| `adjustment_scope_contains_rejected` | 调剂范围含不愿意读专业 | 人工核对是否仍勾选服从调剂 |
| `candidate_refused_adjustment` | 考生拒绝调剂但单元有调剂 | 不得保底；说明退档风险 |

## 转专业政策字段

Check `admission_unit.transfer_major_policy` and `transfer_major_difficulty`:

| policy | difficulty | 解读 |
|--------|-----------|------|
| `open` | `easy` | 相对宽松，可纳入后悔药预案 |
| `open` | `medium` | 允许但需成绩，不可依赖 |
| `restricted` | any | 有名额/条件限制，转出成功率低 |
| `closed` | any | 不允许转专业，入学即定终身 |
| `unknown` | any | 需人工核对章程 |

When `transfer_major_policy` is `closed` or unknown, explicitly note that the candidate cannot rely on transfer as a fallback. This is especially important when `adjustment_major_list` contains rejected majors.

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/major_exit_profile.schema.json` | Exit profile output schema |
| `../../shared/config/tag_dictionary.yaml` | Tag definitions |
| `../../decision_engine/major_exit_analyzer.py` | Rule-based exit analysis script |
| `../../decision_engine/hard_filter.py` | Adjustment scope checks |

## Boundaries

- Do not replace full major-exit analysis (`gaokao-major-exit`); focus on confusion and risk flags.
- Do not override hard_filter exclusion decisions; surface them clearly to the final reviewer.
- `adjustment_major_list` is only available when the data package or charter has been parsed; if absent, flag as unknown.
