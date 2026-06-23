---
name: gaokao-major-exit
description: "Major exit and career fit analysis for Gaokao planning. Use when Codex needs to evaluate what a major actually studies, where graduates go, undergraduate employability, postgraduate dependency, school and city dependency, and fit for a specific candidate. Uses a built-in KB for common majors; searches school-specific employment reports and official sources for KB gaps or more precise data."
---

# Gaokao Major Exit

## Role

Analyze majors by study content, career exits, candidate fit, and hidden risks. Start from the built-in knowledge base for fast deterministic analysis; supplement with real-time search for majors not in the KB or when school-specific data is needed.

---

## Workflow

### Step 1 — Check Built-In KB

Run the major exit analyzer script (or apply KB rules directly):

```powershell
python -m decision_engine.major_exit_analyzer --major "电气工程及其自动化" --candidate <case.json>
```

If the major is in the KB, the script returns a full `MajorExitProfile` with `evidence.rule_based: true`.

**KB coverage — 35 条目（deterministic analysis available）:**

本科：
- 电气工程及其自动化 / 电气类
- 自动化
- 计算机科学与技术 / 软件工程 / 人工智能
- 能源与动力工程 / 能源动力类
- 土木工程 / 工程管理
- 矿业工程 / 采矿工程
- 临床医学
- 护理学
- 材料科学与工程 / 材料类
- 法学
- 会计学 / 财务管理 / 工商管理 / 经济学 / 金融学等财经类
- 旅游管理 / 酒店管理 / 会展经济与管理
- 建筑学 / 城乡规划 / 风景园林
- 行政管理 / 公共事业管理

专科（含 vocational_pathway_info）：
- 医学技术类（检验/影像/口腔/眼视光）
- 药学类
- 康复治疗技术
- 电力系统自动化技术 / 电气自动化技术
- 数控技术 / 机械制造类
- 学前教育
- 计算机应用技术 / 大数据技术 / 软件技术
- 旅游与酒店专科
- 建筑设计 / 建筑工程技术专科
- 文秘 / 行政管理专科
- 艺术设计专科
- 农业技术专科（现代农业 / 园艺 / 畜牧兽医）

KB 条目总计：**35 条**，其中 12 条含 `vocational_pathway_info`（专升本路径信息）。

---

### Step 2 — Search for School-Specific Data (When Needed)

KB entries give general patterns. For school-specific analysis (e.g., "this particular school's CS department"), supplement with:

1. **Employment quality report**: Search "[学校名称] [年份] 就业质量报告" — usually published on school employment office website
2. **Postgraduate rate**: Search "[学校名称] [专业] 保研率" or check school research graduate school's 推免公示
3. **Major strength ranking**: Search "[专业] 第五轮学科评估 [学校名称]" for discipline rating

---

### Step 2.5 — 专科考生：读取 vocational_pathway_info

当 `candidate.target_batch` 含"专科"或 `candidate.upgrade_intent = "junior_to_bachelor"` 时，KB 条目中的 `vocational_pathway_info` 字段提供专升本路径数据：

| 字段 | 含义 |
|------|------|
| `is_vocational_major` | 是否为专科专业 |
| `transfer_rate_estimate` | 该专业方向的专升本升学率估算（0–1） |
| `transfer_difficulty` | 升本难度：easy / medium / hard / unclear |
| `top_bachelor_targets` | 常见升本目标本科专业列表 |
| `transfer_pathway_notes` | 额外注意事项（如特殊考试科目、政策限制） |

`vocational_pathway_info` 作为 `MajorExitProfile.vocational_pathway_info` 字段输出，供 `gaokao-vocational-upgrade-path` 技能读取。当字段缺失时，输出 `evidence.gaps: ["vocational_pathway_info missing"]`。

---

### Step 3 — Handle KB Gaps

When a major is NOT in the KB, the script returns `evidence.gaps` listing what's missing.

For KB-gap majors, search online:

| What to find | Where to search |
|-------------|----------------|
| 专业培养方向 | 阳光高考专业库；学校官网该专业介绍 |
| 主要就业去向 | 学校就业质量报告；搜索"[专业名称] 就业方向 [学校名称]" |
| 考研/读研比例 | 学校就业质量报告 |
| 典型职位 | BOSS直聘/智联招聘搜索专业相关职位 |

State explicitly what was searched, what was found, and what remains unknown.

---

### Step 4 — Compute Candidate Fit

When candidate profile is available, assess:

| Factor | What to check |
|--------|--------------|
| Career goal alignment | Do graduate exit tags match candidate's career goals? |
| Employment dependency | `must_undergraduate_employment` vs `undergraduate_employability` |
| Postgraduate dependency | `can_support_postgraduate` vs `postgraduate_dependency` level |
| Rejection flags | Does major name or category appear in `absolutely_rejected_majors`? |

Score 0–10. Score below 4.0 is a significant mismatch — surface to `gaokao-explanation-builder`.

---

## Key Patterns to Always Check

These are common pitfalls regardless of major:

| Risk Pattern | What to verify |
|-------------|----------------|
| 望名生义 | Does the actual curriculum match what the name implies? (e.g., 人工智能 = heavy math/CS, not "teaching AI to speak") |
| 读研依赖 | Is the candidate's target career realistic with only a bachelor's degree? |
| 本科就业弱 | Does `must_undergraduate_employment` conflict with a low-employability major? |
| 大类分流 | Is this a 大类招生 group where actual major is assigned after 1–2 years? |

---

## Output Fields

| Field | Description |
|-------|-------------|
| `major_name` | Normalized major name |
| `discipline_gate` | 理工 / 文史 / 艺体 / 综合 |
| `study_profile` | Ability tags, learning notes, lab/internship requirements |
| `career_profile` | Exit tags, representative exits, undergraduate employability |
| `dependency_profile` | Postgraduate/school/city/family dependency levels |
| `fit_profile` | Candidate fit score (0–10) and notes |
| `risk_profile` | Risk tags, adjustment regret risk, risk notes |
| `evidence` | `rule_based`, `gaps`, sources found during search |

---

## Data Sources

See `../../shared/references/data_sources.md` — section 5 (专业信息).

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/major_exit_profile.schema.json` | Output schema |
| `../../decision_engine/major_exit_analyzer.py` | Deterministic KB analysis script |
| `../../shared/references/major_exit_methodology.md` | Methodology narrative |

## Boundaries

- Do not decide final volunteer order or admission risk.
- When a major is not in KB and search returns nothing reliable, explicitly state the gap — do not fabricate an exit profile.
- `candidate_fit_score` is a heuristic signal, not a guarantee.
