# Gaokao Volunteer Advisor — Claude Code Plugin

## What this plugin is

A **Claude Code native plugin** (`gaokao-volunteer-advisor`) that provides deterministic, evidence-based assistance for Chinese college entrance exam (高考) volunteer planning. It never promises admission. All risk and fit judgments are computed by deterministic Python scripts, not by the LLM.

**Architecture: Dynamic Data Collection.** Data is collected on-demand during each planning session — not loaded from pre-built packages. When a skill needs admission plans, charter rules, historical rank data, or provincial policies, it searches official online sources in the moment. This ensures decisions are based on current-year information rather than stale pre-indexed data. Pre-built data packages (`gaokao-annual-data-builder`) are optional supplementary caches, not required inputs.

Originally a Codex plugin (`.codex-plugin/`), now fully converted to Claude Code native format with 21 slash commands, hook-based skill routing, and pre-approved permissions.

## Plugin manifest

| Field | Value |
|-------|-------|
| Plugin ID | `gaokao-volunteer-advisor` |
| Version | `1.0.0` |
| Type | `claude-code-plugin` |
| Config | `.claude/settings.json` |
| Manifest | `.claude/plugin.json` |
| Skill router | `.claude/skill_router.py` |

## Directory layout

```
gaokao-volunteer-advisor/
├── .claude/                           # Claude Code plugin config
│   ├── plugin.json                    # Plugin manifest
│   ├── settings.json                  # Hooks + permissions
│   └── skill_router.py               # UserPromptSubmit hook router
├── .codex-plugin/plugin.json          # (Legacy) Original Codex manifest
├── CLAUDE.md                          # This file — master plugin guide
├── decision_engine/                   # Deterministic Python scripts
│   ├── common.py                      # Shared utilities, rank_volatility()
│   ├── validate_candidate.py          # A/B/C field validation
│   ├── validate_source.py             # Source authority and freshness checks
│   ├── source_linker.py               # Data package cross-reference
│   ├── hard_filter.py                 # Binary hard rules (exclude/not_as_safety/manual_review)
│   ├── risk_ranker.py                 # S0–S6 admission + T0–T4 adjustment risk
│   ├── fit_scorer.py                  # 8-dimension fit scoring (0–10 each)
│   ├── major_exit_analyzer.py         # Rule-based major exit profiler (KB + gap detection)
│   ├── explanation_builder.py         # Structured explanation generator
│   ├── stakeholder_conflict.py        # Candidate-vs-influencer conflict detection (detect-and-present)
│   ├── plan_generator.py              # Multi-strategy volunteer plan builder
│   ├── report_writer.py               # Markdown report formatter
│   ├── final_reviewer.py              # Final quality gate
│   ├── demo_pipeline.py               # End-to-end smoke test pipeline
│   ├── data_builder.py                # Annual data package builder
│   ├── evaluation_runner.py           # Final-review failure-mutation runner
│   └── acceptance_runner.py           # Recommendation acceptance (multi-angle, declarative)
├── skills/                            # 20 skill reference docs
│   ├── gaokao-master-controller/
│   ├── gaokao-candidate-profiler/
│   ├── gaokao-province-rules/
│   ├── gaokao-source-governance/
│   ├── gaokao-admission-unit/
│   ├── gaokao-hard-filter/
│   ├── gaokao-risk-ranker/
│   ├── gaokao-fit-scorer/
│   ├── gaokao-holland-test/
│   ├── gaokao-major-exit/
│   ├── gaokao-major-confusion-guard/
│   ├── gaokao-career-path/
│   ├── gaokao-city-industry/
│   ├── gaokao-university-profile/
│   ├── gaokao-annual-data-builder/
│   ├── gaokao-plan-generator/
│   ├── gaokao-explanation-builder/
│   ├── gaokao-final-reviewer/
│   ├── gaokao-report-writer/
│   ├── gaokao-vocational-upgrade-path/
│   └── gaokao-stakeholder-alignment/
├── shared/
│   ├── schemas/                       # JSON Schema (Draft202012)
│   ├── config/                        # YAML rules + province adapters
│   ├── references/                    # Methodology docs for skills
│   └── report_templates/              # Markdown report templates
├── evaluations/
│   ├── sample_cases/                  # Test case JSON files
│   └── generated/                     # Script output snapshots
└── docs/                              # Stage-by-stage development records
```

## Available slash commands (21)

All commands are routed through `.claude/skill_router.py` via `UserPromptSubmit` hooks defined in `.claude/settings.json`. Each command loads the corresponding `skills/<name>/SKILL.md` and executes its procedures.

### Full workflow

| Command | Purpose |
|---------|---------|
| `/gaokao-master-controller` | Run the full 12-step workflow: candidate profiling → province rules → source governance → admission-unit matching → hard filtering → risk ranking → fit scoring → major-exit analysis → plan generation → explanation building → final review → report writing |

### Data building & governance

| Command | Purpose |
|---------|---------|
| `/gaokao-candidate-profiler` | Build structured candidate profile and strategy profile from user input |
| `/gaokao-province-rules` | Interpret province-specific volunteer filing rules |
| `/gaokao-source-governance` | Classify source authority levels (A0–A2) and validate data freshness |
| `/gaokao-annual-data-builder` | Build annual data package for a (year, province, subject, batch) scope |

### Matching & filtering

| Command | Purpose |
|---------|---------|
| `/gaokao-admission-unit` | Match candidate to real admission units, major groups, plan counts |
| `/gaokao-hard-filter` | Apply hard eligibility filters (subject/physical/budget/campus/major-group) |

### Assessment & scoring

| Command | Purpose |
|---------|---------|
| `/gaokao-risk-ranker` | Compute S0–S6 admission risk and T0–T4 adjustment risk for each unit |
| `/gaokao-fit-scorer` | Score 8 fit dimensions (0–10) with strategy-weighted totals |
| `/gaokao-holland-test` | Administer 60-item Holland RIASEC career interest test; compute 3-letter code; map to major directions |
| `/gaokao-major-exit` | Analyze major exit paths, career outcomes, postgraduate dependency |
| `/gaokao-major-confusion-guard` | Flag similar-major name confusion and adjustment traps |
| `/gaokao-career-path` | Reverse-plan from career goals (公务员/教师/医生/电网/互联网...) to majors |
| `/gaokao-city-industry` | Assess city industry fit, employer density, internship resources |
| `/gaokao-university-profile` | Profile university P1–P7 platform level, strong disciplines, transfer policy |

### Generation & review

| Command | Purpose |
|---------|---------|
| `/gaokao-plan-generator` | Build multi-strategy volunteer plans (safety-first, employment-first, school-platform, major-first, city-first, public-sector, ordinary-balanced) |
| `/gaokao-explanation-builder` | Generate human-readable explanation text for each recommendation/exclusion |
| `/gaokao-final-reviewer` | Final quality gate — audit all evidence, rules, and safety checks |
| `/gaokao-report-writer` | Format approved results into consultant-facing and family-facing Markdown reports |
| `/gaokao-vocational-upgrade-path` | 专升本路径规划：搜索省级专升本政策、评估专科选校（升本率×专业对口度）、排序本科目标院校；仅当 candidate.upgrade_intent=junior_to_bachelor 时触发 |
| `/gaokao-stakeholder-alignment` | 家庭意见对齐：采集父母/亲戚/老师的带归属意见，检测考生与影响人在专业/城市/风险/优先级上的分歧，划共识区并生成协商引导；只检测与并列呈现，不改写录取风险或排序 |

## Running the demo pipeline

```powershell
# From the plugin root (gaokao-volunteer-advisor/)
python -m decision_engine.demo_pipeline \
  --case evaluations/sample_cases/case_ordinary_family_employment.json \
  --output evaluations/generated/case_ordinary_regression_latest.json
```

Exit code 0 = candidate valid + no schema errors. `final_review_passed` being `false` is expected when unresolved manual_review items exist (this is correct behavior, not a bug).

## 推荐结果验收测试（multi-angle acceptance）

`demo_pipeline` 只校验 schema；`evaluation_runner` 只对单一基准案例做 final-review 变异。**推荐结果是否符合要求**由 `acceptance_runner` 跨全部样例验收：

```powershell
python -m decision_engine.acceptance_runner            # 摘要：案例×检查 pass/fail
python -m decision_engine.acceptance_runner --verbose  # 打印每一项检查
```

预期声明在 `evaluations/acceptance_expectations.json`（键=样例文件名）。每个有方案的案例**强制安全不变量**（最终顺序无 S0、hard 状态 not_as_safety 不入保底位）；按案声明 `detected_strategy / final_review_passed / must_have_safety / rule_fired / excluded_units / min_platform / upgrade_path_present / consensus_status / stakeholder_invariant`。其中 `stakeholder_invariant` 剥离影响人意见重跑并断言 S/T/分层不变（守护考生为中心红线）。当前：18 案例 / 83 检查全绿。

## Individual script usage

All scripts accept `--input <case.json>` and `--output <result.json>`. Scripts validate their output against the corresponding JSON Schema and return non-zero exit code on schema error.

```powershell
# Validate candidate profile
python -m decision_engine.validate_candidate --input <case.json> --output <result.json>

# Validate sources
python -m decision_engine.validate_source --input <case.json> --output <result.json>

# Run hard filter
python -m decision_engine.hard_filter --input <case.json> --output <result.json>

# Rank risks
python -m decision_engine.risk_ranker --input <case.json> --output <result.json>

# Score fit
python -m decision_engine.fit_scorer --input <case.json> --output <result.json>

# Analyze major exits
python -m decision_engine.major_exit_analyzer --input <case.json> --output <result.json>

# Generate volunteer plan
python -m decision_engine.plan_generator --input <case.json> --output <result.json>

# Draft report for final-review scan
python -m decision_engine.report_writer --plan <volunteer-plan.json> --draft-mode --output <draft-report.md>

# Final review
python -m decision_engine.final_reviewer --plan <volunteer-plan.json> --report <draft-report.md> --output <result.json>

# Formal report (requires passed final review)
python -m decision_engine.report_writer --plan <volunteer-plan.json> --final-review <final-review.json> --output <final-report.md>
```

Full CLI reference: `shared/references/decision_engine_usage.md`

## Data Collection Architecture

### Core Principle

Skills search for data during the task, not before. Pre-built data packages are optional caches.

| Data type | Skill that searches | Primary sources |
|-----------|---------------------|----------------|
| 省级志愿政策 | `gaokao-province-rules` | Provincial exam authority official website (current year) |
| 招生计划 (name/count/major group) | `gaokao-admission-unit` | School official website → province enrollment platform |
| 历史录取位次 | `gaokao-admission-unit`, `gaokao-risk-ranker` | 省招考院官网, school official historical data |
| 章程（调剂规则）| `gaokao-admission-unit` | School official charter (当年或上年版) |
| 专业出口信息 | `gaokao-major-exit` | MoE employment report → school employment network |
| 保研率、转专业政策 | `gaokao-university-profile` | School official annual data → third-party rankings |
| 城市产业密度 | `gaokao-city-industry` | BOSS直聘/智联 → official industry statistics |

### Data Quality and Confidence

| Level | Meaning | Eligible for |
|-------|---------|--------------|
| High | Current-year official source, direct citation | All uses including 保底 |
| Medium | Official source, 1–3 years old | All uses; flag in report |
| Low | Third-party or unverified | Advisory only; flag prominently |
| Missing | Not found after search | Cannot use for hard constraints; conservative default applies |

### Conservative Defaults for Missing Data

| Missing data | Default behavior |
|-------------|-----------------|
| Charter not found | `not_as_safety` + `manual_review_required` |
| No rank history (0 years) | Unit excluded from final plan; listed as "待补充数据" |
| Only 1 year rank data | Confidence = low; cannot be 保底 |
| Province rules not verified this session | `data_not_verified` flag; final reviewer blocks approval |

### When Pre-built Data Packages Are Useful

`gaokao-annual-data-builder` is **optional** — use it when:
- Working offline or in a restricted network environment
- Planning for many candidates with the same (province, year, batch, subject) scope
- Caching verified data to avoid re-searching every session

Pre-built packages do not replace online verification. The final reviewer checks that province rules were confirmed from an official source in the current session, even if a package exists.

## Key concepts

### S-levels (Admission Risk)
S0=禁止 S1=极高风险 S2=冲刺 S3=偏冲 S4=稳妥 S5=保底 S6=过度保守

### T-levels (Adjustment Risk)
T0=无调剂 T1=低风险 T2=中等 T3=高风险 T4=不可接受

### Source authority levels
A0 = Official government/provincial exam authority, usable for hard constraints
A1 = Official university admission office, usable for hard constraints
A2 = Third-party / media / forum, advisory only

### 8 Fit Dimensions (fit_scorer)
1. `admission_safety` — rank gap vs S-level
2. `adjustment_safety` — T-level compatibility
3. `major_exit_fit` — major exit profile vs candidate goals; `employment_rate_official ≥ 0.95` → +1.0; `< 0.75` → -1.0
4. `personal_preference` — preferred/accepted/rejected major alignment
5. `family_fit` — budget, adjustment acceptance, private college, postgraduate support
6. `school_platform` — P1–P7 level + postgraduate rate bonus; dual_high_A → max(score, 7.5); dual_high_B → max(score, 6.5); `is_converted_independent_college` → -1.0; `upgrade_intent=junior_to_bachelor` + `undergraduate_transfer_rate ≥ 0.40` → +2.0, ≥ 0.20 → +1.0
7. `school_major_strength` — target major strength at this school
8. `city_industry_fit` — city employer density for major cluster

### Strategy types (fit_scorer / plan_generator)

`_detect_strategy()` 按**优先级分层**判定（显式目标 > 结构化意图 > 风险偏好 > 就业约束 > 兜底）。关键修正：**保守的 risk_preference 不再压过显式目标**（如"公务员"），点名一线城市会被识别为城市导向。

| Strategy | Key weight | Tier-1 显式关键词（career_goals/tags，按序匹配，先到先得） |
|----------|-----------|-------------------|
| `public_sector` | public-sector tags | 考公/考编/公务员/事业单位/选调/教师编 |
| `school_platform` | platform score | 考研/读研/深造/提升平台 |
| `city_first` | city_industry_fit | 城市/留城/一线/新一线 + 点名一线城市（北京/上海/广州/深圳/杭州/成都…） |
| `employment_first` | employment tags | 电网/国企/央企/就业优先/本科就业 |
| `major_first` | personal_preference | 专业优先/专业方向/专业发展 |
| `safety_first` | S-level safety | 求稳/稳妥 |
| `ordinary_balanced` | major_exit 30% + family 25% + city 20% + preference 15% + platform 10% | （Tier-1 无命中时的兜底之一） |

Tier-2+ 兜底顺序：`upgrade_intent=junior_to_bachelor`→major_first；`risk_preference` 含保守→safety_first / 含进取激进→school_platform；`must_undergraduate_employment`→employment_first；其余→**ordinary_balanced**。strategy 仅决定 headline `total_score` 与解释，不影响"7 个方案各自按 per_strategy_scores 排序"，故 final_review 不受影响。

### 专升本路径（upgrade_path_preview）
- 触发条件：`candidate.upgrade_intent = "junior_to_bachelor"`
- `plan_generator` 自动选取 `undergraduate_transfer_rate` 最高的专科单元，生成 `upgrade_path_preview` 块
- `top_transfer_schools` 由 `/gaokao-vocational-upgrade-path` 在线补充
- 双高B类职院：`school_platform ≥ 6.5`；`transfer_rate ≥ 0.40` 再 +2.0（对 upgrade_intent 候选人）

### 独立学院转设（is_converted_independent_college）
`hard_filter` 触发 `manual_review_required` + `school_platform` -1.0

### 家庭意见对齐（stakeholder_alignment）
- 触发条件：`candidate.stakeholder_views` 提供≥1 位非考生影响人（父母/亲戚/老师）
- `decision_engine/stakeholder_conflict.py` 确定性比对考生 vs 各影响人，按维度（major/city/risk/priority）输出分歧，并为每个志愿打 `consensus_status`（consensus/candidate_leaning/parent_leaning/contested/neutral）
- **机制 = 只检测+并列呈现，考生为中心**：绝不用影响人意见改写 S 级、T 级、fit 评分或冲稳保排序；`influence_weight` 仅用于排序需优先协商的分歧，不进任何评分
- **事实/观点分离**：预算、就近等事实留 `family_constraints`；观点进 `stakeholder_views`
- 严重度：high=触及红线/直接对立/风险相差两级；medium=方向分歧无红线/高话语权影响人优先级不同；low=轻微差异
- 输出落在 `volunteer_plan.stakeholder_alignment`、`explanation_result.stakeholder_alignment_explanation`、报告「家庭分歧与协商」段；无影响人意见时全部为 None（不影响既有流程）

### School platform levels
P1=顶尖985 P2=中坚985 P3=末流985/顶尖211 P4=中坚211 P5=末流211/省属重点 P6=普通公办本科 P7=民办/高职; 双高A≈P5; 双高B≈P6+

### major_exit_analyzer KB
35 条目（原 29 + 6 新增财经/旅游/建筑/文秘/艺术/农业），12 条含 `vocational_pathway_info`（含 `transfer_rate_estimate`、`transfer_difficulty`、`top_bachelor_targets`）。

### Stage 14 blind-spot features
- **大小年检测**: `rank_volatility()` CV > 0.15 triggers `is_volatile=true` + S-level downgrade
- **保研率**: `postgraduate_rate` field affects `school_platform` score (±0.5–1.5)
- **转专业政策**: `transfer_major_policy` + `transfer_major_difficulty` fields on admission unit
- **调剂范围检查**: `adjustment_major_list` vs `absolutely_rejected_majors` in hard_filter
- **征集志愿**: `fallback_guidance` block in every volunteer plan
- **省外小名额**: `school_province ≠ candidate.province` AND `plan_count ≤ 5` → S-level downgrade

## Schema files

All schemas are JSON Schema Draft202012. Validation uses `jsonschema.Draft202012Validator`. Key schemas:

| Schema | Key file |
|--------|----------|
| Candidate profile | `shared/schemas/candidate_profile.schema.json` |
| Admission unit | `shared/schemas/admission_unit.schema.json` |
| Hard filter result | `shared/schemas/hard_filter_result.schema.json` |
| Risk assessment | `shared/schemas/risk_assessment.schema.json` |
| Fit score | `shared/schemas/fit_score.schema.json` |
| Major exit profile | `shared/schemas/major_exit_profile.schema.json` |
| Volunteer plan | `shared/schemas/volunteer_plan.schema.json` |
| Final review result | `shared/schemas/final_review_result.schema.json` |
| Source document | `shared/schemas/source_document.schema.json` |
| Stakeholder conflict | `shared/schemas/stakeholder_conflict.schema.json` |
| Province rule | `shared/schemas/province_rule.schema.json` |
| Data package manifest | `shared/schemas/data_package_manifest.schema.json` |
| Explanation result | `shared/schemas/explanation_result.schema.json` |
| Career path | `shared/schemas/career_path.schema.json` |
| City profile | `shared/schemas/city_profile.schema.json` |
| University profile | `shared/schemas/university_profile.schema.json` |
| Strategy profile | `shared/schemas/strategy_profile.schema.json` |
| Workflow state | `shared/schemas/workflow_state.schema.json` |

## Safety rules (never violate)

1. Never promise or imply guaranteed admission.
2. Never bypass `gaokao-final-reviewer` before writing a final report.
3. Never use `not_final_plan` or `exclude` units in the final volunteer order.
4. Never use a unit as 保底 when `not_as_safety` is raised.
5. All `manual_review_required` items must be resolved before plan approval.
6. Every source used in hard rules must have authority level A0 or A1.
7. Never assert province rules or charter content from memory — always search official sources in-session.
8. Never include a unit with confidence = none in the final plan without explicit "待补充数据" disclosure.

## Full planning workflow (12 steps)

Steps must execute in order. Steps 2–4 include online search — skills actively collect data; they do not assume pre-built packages exist.

| Step | Skill | What gets searched online | Deterministic script |
|------|-------|--------------------------|---------------------|
| 1. Candidate profiling | `/gaokao-candidate-profiler` | — | `validate_candidate` |
| 2. Province rules | `/gaokao-province-rules` | **Search current-year province policy** from provincial exam authority | — |
| 3. Source governance | `/gaokao-source-governance` | Document sources collected so far | `validate_source` |
| 4. Admission-unit matching | `/gaokao-admission-unit` | **Search admission plans, charters, historical rank data** per unit | — |
| 5. Hard filtering | `/gaokao-hard-filter` | Re-search charter if missing; apply conservative default if not found | `hard_filter` |
| 6. Risk ranking | `/gaokao-risk-ranker` | Check data availability; search if gaps exist; assign confidence | `risk_ranker` |
| 7. Fit scoring | `/gaokao-fit-scorer` | Use data from Steps 4–8; conservative defaults for missing dims | `fit_scorer` |
| 8. Major-exit analysis | `/gaokao-major-exit` | **Search school-specific employment data, postgraduate rate** if KB gap | `major_exit_analyzer` |
| 9. Plan generation | `/gaokao-plan-generator` | — | `plan_generator` |
| 10. Explanation building | `/gaokao-explanation-builder` | — | `explanation_builder` |
| 11. Final review | `/gaokao-final-reviewer` | **Verify province rules sourced this session**; flag memory-only claims | `final_reviewer` |
| 12. Report writing | `/gaokao-report-writer` | — | `report_writer` |

## Blockers

| Condition | Effect |
|-----------|--------|
| Candidate validation failed | Stop; request missing A-layer fields |
| Province rules not searched this session (assumed from memory) | `data_not_verified`; final reviewer blocks |
| Final review `passed = false` | Output blocking issues; do not write final report |
| `manual_review_required` items present | Surface in `manual_review_items`; non-blocking — plan may still pass |
| Safety unit confidence = none or low (< 2 years data) | Cannot use as 保底 |

## Routing by request type

| Request type | Starting step |
|-------------|--------------|
| Full planning | Step 1 |
| Single-topic analysis (major / city / school) | Step 4 — collect data for specified units; skip unrelated skills |
| Province rules check | Step 2 — search official source first |
| Data cache build (offline use) | `gaokao-annual-data-builder` only; does not replace Steps 2–4 |
| Risk review of known units | Step 5 — verify rank data first if not already collected |
| Report update | Step 11–12 |

## Known expected behaviors

- `case_ordinary_family_employment.json`: `final_review_passed = true` with `manual_review_count = 5` — manual_review items are surfaced but do NOT block approval (only `blocking_issues` block). The `ynu_material_2026_sample` charter-missing and adjustment-range warnings surface as `manual_review_items`, not blockers.
- `case_package_xref_test.json`: `final_review_passed = false` — `src_charter_ynu_2025_MISSING` is an unresolved source ID by design to test the cross-validation path.
- `case_yunnan_400_female.json`: profiler-only case (no admission units, no source documents). `candidate_valid = true`, `sources_valid = true`. `final_review_passed = false` with 6 blocking (all plans missing 保底) — expected, since no units have been matched yet.
- `case_ordinary_450_female.json`: 云南450分历史类，`final_review_passed = true`, `plan_count = 7`（含 ordinary_balanced）。`kmdx_converted_2026_ordinary` 触发 `manual_review_required`（独立学院转设）；`yntc_acc_2026_ordinary` school_platform = 6.5（双高B）。
- `case_upgrade_intent_350_male.json`: 贵州350分专科批，`upgrade_intent=junior_to_bachelor`，`final_review_passed = true`，`upgrade_path_preview ≠ null`（指向 gzeic，transfer_rate=0.38）；`gzeic` school_platform = 7.5（双高B 6.5 + 升本率38% +1.0）。
- `case_stakeholder_conflict_yunnan.json`: 云南480分历史类，含父亲(高话语权,保守,会计/公办/省内)与母亲(均衡,师范)两位影响人。`final_review_passed = true`；`stakeholder_alignment` 检测到 4 项分歧（高3/中1）；consensus_status：ynnu_chinese=consensus、dali_history=candidate_leaning、kmpub_admin=parent_leaning、scu_journalism+ynufe_accounting=contested。无影响人意见的其余 case 中 `stakeholder_alignment = null`。

## Behavioral rules (codified in decision_engine)

### passed logic (`final_reviewer.py`)
`passed = not blocking` — `manual_review_items` are surfaced for human follow-up but do **not** block plan approval. Only `blocking_issues` (S0 in final order, missing 保底, schema error, source validation failure, forbidden promise, hard filter violation) set `passed = false`.

### 大小年 detection (`risk_ranker.py`)
A monotonic rank trend (consistently improving or worsening over years) is **not** flagged as 大小年 volatile, even if the year-over-year range is large. Only non-monotonic (up-then-down or down-then-up) series trigger `is_volatile = true` and S-level downgrade. Monotonic trends with large range emit a directional trend note instead.

### not_as_safety semantics (`hard_filter.py`, `plan_generator.py`)
Units with `not_as_safety` status (e.g., absolutely rejected major, charter missing) participate in plans as 冲/稳 but must **never** appear as 保底. They are **not** added to `excluded_units` — they are usable, just not for 保底.

### STATUS_PRIORITY (`hard_filter.py`)
```
pass=0 < manual_review_required=1 < not_as_safety=2 < not_final_plan=3 < exclude=4
```
When multiple rules fire on the same unit, the highest-priority (highest number) status wins. `not_as_safety` overrides `manual_review_required` so that an absolutely-rejected-major unit is never misclassified as merely needing review.

### stakeholder_alignment invariant (`stakeholder_conflict.py`, `plan_generator.py`)
影响人意见**只用于检测与并列呈现**，绝不参与任何评分或排序。`build_stakeholder_alignment()` 仅在每个志愿上**附加** `consensus_status` 字段，不改动 `admission_risk`、`adjustment_risk`、`category` 或顺序。考生 `absolutely_rejected_majors` 仍是硬约束（由 hard_filter 处理），影响人偏好不得突破。无 `stakeholder_views` 时 `stakeholder_alignment = None`，行为与改动前完全一致。

### 体检限制 token 匹配 (`hard_filter.py`)
色盲/色弱规则同时匹配中英文 token（`色盲`/`color_blindness`、`色弱`/`color_weakness`），无论 profiler 以何种形式记录 `physical_exam_limits` 都能触发。曾因只匹配中文 `色盲` 而漏判英文 token 的色盲考生（acceptance_runner 已覆盖回归）。

### major_exit_analyzer KB (`major_exit_analyzer.py`)
Built-in KB has **35 entries** (29 original + 6 added: 财经类、旅游与酒店、建筑/城乡规划、文秘/行政管理、艺术设计专科、农业技术专科). Covers 本科 majors and the following 专科 clusters: 医学技术类、药学类、康复治疗、电力电气类、机械制造类、学前教育、计算机应用/大数据/软件技术. 12 entries include `vocational_pathway_info` (transfer_rate_estimate, transfer_difficulty, top_bachelor_targets). KB gaps trigger `evidence.gaps` flag so the skill knows to search school-specific data online.
