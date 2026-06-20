# Gaokao Volunteer Advisor — Claude Code Plugin

## What this plugin is

A **Claude Code native plugin** (`gaokao-volunteer-advisor`) that provides deterministic, evidence-based assistance for Chinese college entrance exam (高考) volunteer planning. It never promises admission. All risk and fit judgments are computed by deterministic Python scripts, not by the LLM.

**Architecture: Dynamic Data Collection.** Data is collected on-demand during each planning session — not loaded from pre-built packages. When a skill needs admission plans, charter rules, historical rank data, or provincial policies, it searches official online sources in the moment. This ensures decisions are based on current-year information rather than stale pre-indexed data. Pre-built data packages (`gaokao-annual-data-builder`) are optional supplementary caches, not required inputs.

Originally a Codex plugin (`.codex-plugin/`), now fully converted to Claude Code native format with 18 slash commands, hook-based skill routing, and pre-approved permissions.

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
│   ├── plan_generator.py              # Multi-strategy volunteer plan builder
│   ├── report_writer.py               # Markdown report formatter
│   ├── final_reviewer.py              # Final quality gate
│   ├── demo_pipeline.py               # End-to-end smoke test pipeline
│   ├── data_builder.py                # Annual data package builder
│   └── evaluation_runner.py           # Regression evaluation runner
├── skills/                            # 18 skill reference docs
│   ├── gaokao-master-controller/
│   ├── gaokao-candidate-profiler/
│   ├── gaokao-province-rules/
│   ├── gaokao-source-governance/
│   ├── gaokao-admission-unit/
│   ├── gaokao-hard-filter/
│   ├── gaokao-risk-ranker/
│   ├── gaokao-fit-scorer/
│   ├── gaokao-major-exit/
│   ├── gaokao-major-confusion-guard/
│   ├── gaokao-career-path/
│   ├── gaokao-city-industry/
│   ├── gaokao-university-profile/
│   ├── gaokao-annual-data-builder/
│   ├── gaokao-plan-generator/
│   ├── gaokao-explanation-builder/
│   ├── gaokao-final-reviewer/
│   └── gaokao-report-writer/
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

## Available slash commands (18)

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
| `/gaokao-major-exit` | Analyze major exit paths, career outcomes, postgraduate dependency |
| `/gaokao-major-confusion-guard` | Flag similar-major name confusion and adjustment traps |
| `/gaokao-career-path` | Reverse-plan from career goals (公务员/教师/医生/电网/互联网...) to majors |
| `/gaokao-city-industry` | Assess city industry fit, employer density, internship resources |
| `/gaokao-university-profile` | Profile university P1–P7 platform level, strong disciplines, transfer policy |

### Generation & review

| Command | Purpose |
|---------|---------|
| `/gaokao-plan-generator` | Build multi-strategy volunteer plans (safety-first, employment-first, school-platform, major-first, city-first, public-sector) |
| `/gaokao-explanation-builder` | Generate human-readable explanation text for each recommendation/exclusion |
| `/gaokao-final-reviewer` | Final quality gate — audit all evidence, rules, and safety checks |
| `/gaokao-report-writer` | Format approved results into consultant-facing and family-facing Markdown reports |

## Running the demo pipeline

```powershell
# From the plugin root (gaokao-volunteer-advisor/)
python -m decision_engine.demo_pipeline \
  --case evaluations/sample_cases/case_ordinary_family_employment.json \
  --output evaluations/generated/case_ordinary_regression_latest.json
```

Exit code 0 = candidate valid + no schema errors. `final_review_passed` being `false` is expected when unresolved manual_review items exist (this is correct behavior, not a bug).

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

# Final review
python -m decision_engine.final_reviewer --input <case.json> --output <result.json>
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
3. `major_exit_fit` — major exit profile vs candidate goals
4. `personal_preference` — preferred/accepted/rejected major alignment
5. `family_fit` — budget, adjustment acceptance, private college, postgraduate support
6. `school_platform` — P1–P7 level + postgraduate rate bonus
7. `school_major_strength` — target major strength at this school
8. `city_industry_fit` — city employer density for major cluster

### School platform levels
P1=顶尖985 P2=中坚985 P3=末流985/顶尖211 P4=中坚211 P5=末流211/省属重点 P6=普通公办本科 P7=民办/高职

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

### major_exit_analyzer KB (`major_exit_analyzer.py`)
Built-in KB covers 本科 majors and the following 专科 clusters: 医学技术类（检验/影像/口腔/眼视光）、药学类、康复治疗、电力电气类、机械制造类、学前教育、计算机应用/大数据/软件技术。KB gaps trigger `evidence.gaps` flag so the skill knows to search school-specific data online.
