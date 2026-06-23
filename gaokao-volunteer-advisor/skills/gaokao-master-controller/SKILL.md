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

### Step 0 — Data Integrity Validation
Run `validate_candidate` (Python script) on any candidate data already provided.

Key checks (added in Phase 1 restructure):
- **Province + year → exam model auto-inference**: system infers exam_model from `province_exam_model.yaml`. If user-reported model conflicts with inference, block and ask user to verify.
- **Score-rank consistency**: if verified checkpoint data exists for this province/year/subject_category, validate the score-rank pair. Deviation > 30% from expected → ERROR, must resolve before continuing.
- **Batch name normalization**: old batch names (本科一批/二批) are auto-mapped to current names (本科批) for merged-batch provinces.
- **Reform first year flag**: if this is the province's first year of new gaokao, add `new_reform_year` warning to all downstream risk assessments.

If any ERROR (not just warnings) from Step 0 → stop and resolve with user before proceeding.

---

### Step 0.5 — Intake Diagnostic (Methodology Routing)
Invoke `gaokao-intake-diagnostic`.

Determine which methodology path (A–E) fits this candidate:
- **A**: 就业导向（张雪峰八连问）— must employ after undergrad
- **B**: 兴趣探索（霍兰德标准化RIASEC测试，60题题库+计分引擎）— strong personal interest exists
- **C**: 行业赛道 — family has industry foresight
- **D**: 三维交集 — no strong signals, balanced default
- **E**: 家庭资源匹配 — family has industry contacts

**Short-circuit**: if the candidate has already provided clear signals (named career goal, named industry resource, etc.), skip the diagnostic questions and route directly.

Output: `diagnostic_result`

---

### Step 0.8 — Major Direction Funnel
Invoke `gaokao-major-funnel`.

Run the path-specific question sequence from `diagnostic_result`. Ask one question at a time. Stop when enough direction signals are collected.

Output: `direction_profile` containing:
- `primary_directions`: top 2-3 major directions to target
- `secondary_directions`: acceptable alternatives
- `soft_excluded` / `hard_excluded`: majors to avoid
- `suggested_strategy`: feeds into plan-generator strategy selection

Pass `direction_profile` to Step 1.

---

### Step 1 — Candidate Profiling (Gap Fill Only)
Invoke `gaokao-candidate-profiler`.

At this point, major preferences, exclusions, and strategy are already determined by Steps 0.5–0.8. The profiler only needs to collect remaining **A-layer and B-layer fields** that are still missing:
- Required if missing: score, rank, province, year, subject_category, target_batch
- Collect if missing: budget, family_constraints, can_accept_adjustment, physical_exam_limits
- Do NOT re-ask about major preferences — they come from direction_profile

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
| `candidate.upgrade_intent = "junior_to_bachelor"` | `gaokao-vocational-upgrade-path`（在 Step 9 plan_generator 完成后调用，补充 upgrade_path_preview 的 top_transfer_schools 字段） |
| RIASEC 兴趣不明确，Step 0.5 输出路径 B | `gaokao-holland-test`（60 题测评，输出 3 字母 RIASEC 码，映射到专业方向，传入 direction_profile） |
| 父母/亲戚/老师意见与考生不一致，或 `candidate.stakeholder_views` 非空 | `gaokao-stakeholder-alignment`（采集多干系人意见，检测分歧，划共识区；只检测与并列呈现，不改写风险或排序） |

These can run in parallel when candidate has multiple analysis needs.

---

### Step 8 — Fit Scoring
Invoke `gaokao-fit-scorer`.

Score 8 dimensions for each surviving unit. Dimensions with missing input data are scored conservatively and noted in `dimension_notes`.

---

### Step 9 — Plan Generation
Invoke `gaokao-plan-generator`.

Build multi-strategy plans. Units with insufficient rank data are excluded from the final plan and listed in `excluded_units` with reason "位次数据不足，无法评估录取风险".

**7 种策略**均自动生成方案（safety_first / employment_first / school_platform / major_first / city_first / public_sector / **ordinary_balanced**）。`ordinary_balanced` 是兜底默认策略，当候选人无强烈偏好信号时自动选中。

**upgrade_path_preview**：当 `candidate.upgrade_intent = "junior_to_bachelor"` 时，plan_generator 自动生成此字段，包含升本率最高的专科单元信息和路径说明。生成后须调用 `gaokao-vocational-upgrade-path`（见 Step 7）补充 `top_transfer_schools` 在线数据。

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
| `../../shared/config/province_exam_model.yaml` | Province exam model + reform year config |
| `../../shared/config/rank_checkpoints.yaml` | Score-rank consistency checkpoints |
| `../../shared/schemas/workflow_state.schema.json` | Workflow state tracking schema |
| `../../shared/schemas/strategy_profile.schema.json` | Strategy profile schema |

## Boundaries

- Never promise admission.
- Never skip final review for a formal report.
- Never present a plan based solely on prior knowledge without current-year search verification.
- Do not use data from previous years as current-year facts without explicit flagging.
