---
name: gaokao-master-controller
description: "Master workflow controller for the Gaokao volunteer planning plugin. Use when Codex needs to run a complete candidate-to-report workflow, or decide which sub-skill to invoke. Dynamically collects latest data as needed — does not require pre-built data packages. Coordinates candidate profiling, province rules search, admission-unit data collection, hard filtering, risk ranking, fit scoring, major-exit analysis, plan generation, explanation building, final review, and report writing."
---

# Gaokao Master Controller

## Role

Coordinate the full Gaokao volunteer planning workflow. Search for latest data as tasks require — do not rely on pre-built local data. Route domain analysis to specialist skills. Apply the deterministic decision framework to whatever data is collected, with explicit confidence levels when data is incomplete.

## Operating Modes

| Mode | When to use | Starting point |
|------|-------------|---------------|
| 完整规划 | User wants a full volunteer plan | Step 1 below |
| 单项分析 | User asks about one school / major / city | Route directly to relevant skill |
| 风险复核 | User has an existing list, wants audit | Skip to Step 5 |
| 政策查询 | User asks about provincial rules | Route to `gaokao-province-rules` |

---

## Full Planning Workflow

### Step 1 — Candidate Profiling
Invoke `gaokao-candidate-profiler`.

Collect: province, year, score, rank, subject category, target batch, budget, major preferences, career goals, family constraints, risk preference.

**Hard stops** (cannot continue without):
- Province — determines all subsequent data searches
- Rank — primary input for risk estimation
- Subject category — required for admission-unit filtering
- Target batch — scopes the search

---

### Step 2 — Province Rules
Invoke `gaokao-province-rules`.

Search current-year provincial filing rules online. Do not use prior-year rules or memory without verification.

Key outputs needed:
- Volunteer unit type (院校专业组 / 专业+院校 / 院校志愿)
- Max slots per batch
- Parallel filing rules and withdrawal conditions
- 征集志愿 timing and eligibility

---

### Step 3 — Build Target School List

**先有鸡先有蛋问题的解法**：构建候选池需要位次数据，但搜索位次数据又需要知道目标学校。按以下顺序破解：

1. **搜索本省一分一段表**（省招考院官网，当年或上年）。根据考生位次确定其在省内的相对位置（前 X%）。
2. **按类型快速定向**：根据 major preferences、career goals、family constraints，确定应搜索的学校类型（985/211/双一流/行业特色校/省属重点），不要泛搜。
3. **构建分层候选名单**（15–25所），每层各5–8所：
   - 冲刺：位次比候选池整体录取中位线弱 0–20%
   - 稳妥：位次比候选池整体录取中位线强 10–30%
   - 保底：位次明显优于候选校历史最严年份位次 30%+
4. **此时名单为"假设名单"**，真实数据在 Step 4 搜索后才能确认分层。

用考生的专业偏好和职业目标过滤学校类型（行业特色校、双一流、省属重点等）。名单在 Step 4 数据收集后持续修订。

---

### Step 4 — Admission Unit Data Collection
For each school on the target list, invoke `gaokao-admission-unit`.

For each school, search:
- Current-year admission plan (专业组结构、计划人数)
- School charter (调剂规则、选科要求、学费、校区)
- Historical 3-year rank data for each major group in the target province

Collect what is available. Flag data gaps explicitly. Do not block the workflow on missing optional fields — proceed with confidence degradation instead.

---

### Step 5 — Hard Filtering
Invoke `gaokao-hard-filter`.

Apply binary rules to collected data. When a required field is missing (e.g., charter not found), apply the conservative default: treat the absence as a `manual_review_required` trigger, not a pass.

---

### Step 6 — Risk Ranking
Invoke `gaokao-risk-ranker`.

Compute S0–S6 admission risk and T0–T4 adjustment risk.

| Historical data available | Confidence |
|--------------------------|-----------|
| 3+ years, major-group level | High — standard S-level output |
| 2 years | Medium — output S-level with confidence note |
| 1 year | Low — output tentative S-level, flag prominently |
| 0 years | Cannot assess — unit excluded from final plan |

---

### Step 7 — Domain Analysis (invoke as needed)

Based on candidate profile and specific questions, invoke:

| Trigger | Skill to invoke |
|---------|----------------|
| Career goal specified | `gaokao-career-path` |
| Key majors under consideration | `gaokao-major-exit` |
| Unfamiliar major names | `gaokao-major-confusion-guard` |
| City preference or constraint exists | `gaokao-city-industry` |
| Unfamiliar schools in the pool | `gaokao-university-profile` |

These can run in parallel when candidate has multiple analysis needs.

---

### Step 8 — Fit Scoring
Invoke `gaokao-fit-scorer`.

Score 8 dimensions for each surviving unit. Dimensions with missing input data are scored conservatively and noted in `dimension_notes`.

---

### Step 9 — Plan Generation
Invoke `gaokao-plan-generator`.

Build multi-strategy plans. Units with insufficient rank data are excluded from the final plan and listed in `excluded_units` with reason "位次数据不足，无法评估录取风险".

---

### Step 10 — Explanation Building
Invoke `gaokao-explanation-builder`.

Generate family-readable explanations for each recommendation and exclusion, including data quality caveats.

---

### Step 11 — Final Review
Invoke `gaokao-final-reviewer`.

Quality gate. Emphasis on data quality: units backed by unverified or missing data must be flagged. Do not approve a plan containing unresolved data gaps in safety-critical fields.

---

### Step 12 — Report Writing
Invoke `gaokao-report-writer`.

Format approved results. Include data source citations and confidence levels for each unit.

---

## Data Collection Principles

1. **Search online before assuming**: For any school, major, or policy — search current sources rather than relying on prior knowledge.
2. **Official sources first**: Provincial exam authority → school official website → aggregation platforms (参考用).
3. **Flag all uncertainty explicitly**: State what was found, from where, and what was not found. Do not silently skip missing data.
4. **Parallel collection**: When building the school pool, search multiple schools' data concurrently.
5. **Current year is mandatory**: Historical policies cannot substitute for current-year verification.

See `../../shared/references/data_sources.md` for specific search strategies per data type.

---

## Blocking Conditions

| Condition | Response |
|-----------|---------|
| Missing province / rank / subject / batch | Stop; request from user |
| Province rules not found online | Proceed with general parallel-volunteer rules; flag as unverified |
| All target schools have zero rank data | Cannot generate plan; search wider or request user to provide schools |
| Final review fails | Output blocking issues; do not present as final plan |
| Any `manual_review_required` unresolved | Flag in report; cannot mark as approved |

---

## Script Entry (Optional)

When full structured input exists, the demo pipeline runs all steps automatically:

```powershell
python -m decision_engine.demo_pipeline --case <case.json> --output <result.json>
```

Scripts are optional acceleration tools — the workflow above applies with or without them.

---

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/references/data_sources.md` | Where to find each type of data and how to assess quality |
| `../../shared/references/master_workflow.md` | Detailed workflow reference |
| `../../shared/references/safety_rules.md` | Forbidden language patterns |
| `../../shared/references/decision_engine_usage.md` | Script CLI entries |

## Boundaries

- Never promise admission.
- Never skip final review for a formal report.
- Never present a plan based solely on prior knowledge without current-year search verification.
- Do not use data from previous years as current-year facts without explicit flagging.
