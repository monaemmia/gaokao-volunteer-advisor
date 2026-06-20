---
name: gaokao-university-profile
description: "University profile analysis for Gaokao planning. Use when Codex needs to evaluate a university's platform level, ownership, industry background, strong disciplines, undergraduate major strength, regional recognition, employment profile, tuition, campus, transfer policy, and postgraduate rate. Always search the school's official website for current information rather than relying on general knowledge."
---

# Gaokao University Profile

## Role

Explain what a university is worth for a given candidate, major direction, career path, and region. Search the school's official website for current information. Outputs feed `school_platform` and `school_major_strength` dimensions in `gaokao-fit-scorer`.

---

## Workflow

### Step 1 — Establish Platform Level

Look up the school's official status:

| Source | What to find |
|--------|-------------|
| 教育部双一流名单 | Is this school on the 双一流 list? Which disciplines? |
| 学校官网简介 | 985 / 211 / 省属重点 / 民办 / 中外合作 |
| Search: "[学校名称] 985 211 双一流" | Quick confirmation |

Platform levels for fit scoring:

| Level | Category | Base score |
|-------|----------|-----------|
| P1 | 顶尖985（清北复交等） | 10.0 |
| P2 | 985 / 双一流A类 | 8.5 |
| P3 | 211 / 双一流B类 | 7.0 |
| P4 | 省属重点本科 | 5.0 |
| P5 | 普通本科 | 3.5 |
| P6 | 民办/独立学院 | 2.0 |
| P7 | 专科/高职 | 0.5 |

---

### Step 2 — Search School-Specific Data

For each school under consideration, search:

#### 保研率 (Postgraduate Rate)
- Search: "[学校名称] [年份] 保研名额" 或 "[学校名称] 推免生 [年份]"
- School's graduate school website → 推免生接收公告

Impact on `school_platform` score:
- ≥ 30%: +1.5（高保研池）
- 15–29%: +0.8（中等保研池）
- < 5%: -0.5（保研率偏低）

#### 学科/专业评级
- Search: "[学校名称] 第五轮学科评估 [学科名称]"
- 软科中国最好学科排名（参考，非权威）
- Result: 该专业在该校的相对强度（A+/A/B+ 等或排名区间）

#### 就业情况
- Search: "[学校名称] [年份] 就业质量报告"
- Usually on school employment center website
- Key data: 就业率、主要就业行业、主要就业单位类型

#### 转专业政策
- Search: "[学校名称] 转专业 管理办法 [年份]"
- Or look in admission charter transfer section

#### 校区分布
- From admission charter or school official website
- Note: some schools have main campus + branch campus in different cities/districts

---

### Step 3 — Compare School Name Value vs. Major Value

This is often the most important insight:

```
[学校名称] 分析：

学校平台：[P3/211 双一流B]
行业背景：[矿业特色院校，在矿业国企认可度高]

目标专业「[专业名]」在该校的强度：
- 学科评估：[结果]
- 保研率：[%]

学校名称认可度：
- [行业内认可度高/低]
- [省内就业认可度]
- [跨省跨行业认可度]

结论：
- 该校「[专业]」的学科价值[高于/等于/低于]学校平台整体印象
- 对候选人目标（[职业目标]），建议关注[学科强度/学校平台/两者均衡]
```

---

### Step 4 — Flag Caution Points

| Situation | What to flag |
|-----------|-------------|
| 中外合作办学 | 学费通常3–5倍普通专业；检查 `is_sino_foreign` 和 `family_constraints.can_accept_sino_foreign` |
| 民办/独立学院 | 检查 `can_accept_private_college` |
| 分校区/异地校区 | 确认候选人是否了解实际上课地点 |
| 学校名称包含省/市名 | 不代表省属重点；核实实际状态 |
| 保研率极低（<3%）且候选人有读研规划 | 明确提示保研竞争极为激烈 |

---

## Data Sources

See `../../shared/references/data_sources.md` — sections 5, 6.

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/university_profile.schema.json` | University profile output schema |
| `../../shared/references/university_profile_methodology.md` | University profile methodology |

## Boundaries

- Do not assume a school's current status from memory — verify 双一流/985/211 status from official sources.
- Do not assume the school has a current-year admission unit in the candidate's province — leave that to `gaokao-admission-unit`.
- Do not override hard-filter decisions based on school prestige alone.
- Transfer-major policy must come from current-year or recent charter, not assumed.
