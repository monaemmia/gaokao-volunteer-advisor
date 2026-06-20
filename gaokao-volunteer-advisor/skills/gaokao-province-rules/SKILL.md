---
name: gaokao-province-rules
description: "Province-specific Gaokao volunteer rule interpreter. Use when Codex needs to identify a province's volunteer unit type, batch structure, parallel filing rules, adjustment rules, same-score sorting, withdrawal conditions, supplementary volunteer (征集志愿) rules, or collection volunteer windows. Always search for current-year official policy — do not rely on memory or prior-year rules."
---

# Gaokao Province Rules

## Role

Search for and interpret current-year provincial volunteer filing rules. This is a prerequisite for admission-unit matching — the volunteer unit type determines how all subsequent data is structured and searched.

---

## Workflow

### Step 1 — Identify Search Target

From candidate profile: province, year, subject category, target batch.

### Step 2 — Search Current-Year Provincial Policy

Go to the provincial exam authority official website and find the current-year recruitment rules document.

**Primary search strategy:**
1. Navigate to the provincial exam authority website (see table below)
2. Look for: 政策文件 / 招生工作规定 / 志愿填报办法
3. Find the document titled "[省份][年份]年普通高等学校招生工作规定" or similar

**Web search fallback:**
- Search: "[省份] [年份] 普通高等学校招生工作规定"
- Search: "[省份] [年份] 高考志愿填报办法 官方"

**If current-year document not yet published:**
- Use prior-year document as reference
- Flag every rule with "【待[年份]年最新政策确认】"
- Do not present prior-year rules as current facts

---

### Step 3 — Extract Key Rules

From the official document, extract:

#### 志愿单元类型（必须确认）

| Type | Description | Examples (verified against province_exam_model.yaml) |
|------|-------------|---------|
| 院校专业组 | Major group bundle per school | 广东、江苏、福建、湖北、湖南、河北、甘肃、广西、贵州、安徽、云南、四川、陕西、黑龙江、吉林、北京、天津、海南 |
| 专业+院校志愿 | Each major+school is a separate slot | 浙江、山东、辽宁、重庆 |
| 院校志愿 | One slot per school; adjustment within all school majors | 内蒙古、西藏、新疆、青海、宁夏（传统文理省份） |

This determines the structure of ALL admission units collected in `gaokao-admission-unit`.

#### 其他关键规则

| Rule | What to extract |
|------|----------------|
| 每批次志愿数量 | Maximum slots per batch (e.g., 平行志愿45个) |
| 平行志愿投档规则 | How parallel filing works; one-chance-per-batch |
| 同分处理方式 | Tie-break order (语文→数学→外语→选科 or rank number) |
| 退档条件 | When a candidate gets withdrawn (不服从调剂且分不够) |
| 征集志愿安排 | Timing (发榜后X天), eligibility (被退档或未投档者), channels |
| 高校投档比例 | Province's standard (e.g., 1:1 parallel filing) |

---

### Step 4 — Note Year-Over-Year Changes

If prior-year rules are available for comparison, flag any changes (e.g., slot count change, unit type change, new batch introduced). Changes are common and must not be assumed stable.

---

### Step 5 — Output Structured `province_rule`

```json
{
  "province": "...",
  "year": 2026,
  "source_url": "...",
  "source_confirmed": true,
  "volunteer_unit_type": "major_group | major_plus_school | school",
  "batches": [
    {
      "batch_code": "bk",
      "batch_name": "本科批",
      "batch_type": "本科",
      "volunteer_unit_type": "major_group",
      "max_slots": 45
    }
  ],
  "parallel_volunteer": true,
  "same_score_tiebreak": "语文→数学→外语→选科依次比较",
  "withdrawal_conditions": "不服从专业调剂且分数不足录取最低要求",
  "collection_volunteer": {
    "available": true,
    "timing_note": "本科批放榜后约5天内，具体时间以省考试院公告为准",
    "channel_note": "省教育考试院官网及官方志愿填报系统",
    "eligibility": "本批次被退档或从未被投档的考生"
  }
}
```

---

## Provincial Exam Authority Quick Reference

| Province | Authority Website (search if changed) |
|----------|--------------------------------------|
| 云南 | ynksy.cn |
| 广东 | eea.gd.gov.cn |
| 四川 | sceea.cn |
| 浙江 | zjzs.net |
| 湖南 | hneeb.cn |
| 湖北 | hbea.edu.cn |
| 江苏 | jseea.cn |
| 山东 | sdksy.cn |
| 河南 | heao.com.cn |
| 北京 | bjeea.cn |
| 陕西 | sneea.cn |
| 重庆 | cqksy.cn |

> Website URLs change. Always verify by searching "[省份]招生考试院官网" before relying on the above.

---

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/references/data_sources.md` | Section 1 — provincial policy search strategies |
| `../../shared/schemas/province_rule.schema.json` | Output schema |
| `../../shared/references/province_adapter_guide.md` | Adapter construction guide |

---

## Boundaries

- Do not infer current-year rules from memory or training data alone — always search.
- If official document is not yet published for the target year, state this explicitly and flag all rules as unconfirmed.
- Province rules are a hard prerequisite for `gaokao-admission-unit` — do not match units without knowing the volunteer unit type.
- Do not confuse province rules (how to file volunteers) with individual school charter rules (how each school handles admissions internally).
