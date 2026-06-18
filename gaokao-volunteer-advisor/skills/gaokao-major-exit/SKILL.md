---
name: gaokao-major-exit
description: "Major exit and fit analysis for Gaokao planning. Use when Codex needs to evaluate what a major studies, where it leads, undergraduate employability, postgraduate dependency, school and city dependency, public-sector fit, family-resource fit, suitable students, unsuitable conditions, and major direction pools."
---

# Gaokao Major Exit

## Role

Analyze majors by study content, career exits, dependencies, candidate fit, and risk.
Returns structured `MajorExitProfile` records validated against the shared schema.
All judgments are rule-based; no LLM generation (`evidence.rule_based: true`).

## Script Entry

```powershell
# Analyze a single major by name (no candidate context)
python -m decision_engine.major_exit_analyzer --major "矿业工程"

# Analyze with candidate context (computes fit_profile.candidate_fit_score)
python -m decision_engine.major_exit_analyzer --major "矿业工程" --candidate evaluations\sample_cases\case_package_xref_test.json --output evaluations\generated\major_exit_mining.json

# Analyze all majors referenced in a case file
python -m decision_engine.major_exit_analyzer --input evaluations\sample_cases\case_package_xref_test.json --output evaluations\generated\major_exit_profiles.json

# Analyze all majors in a case with candidate fit scoring
python -m decision_engine.major_exit_analyzer --input evaluations\sample_cases\case_package_xref_test.json --candidate evaluations\sample_cases\case_package_xref_test.json --output evaluations\generated\major_exit_profiles.json
```

## Output Fields

Each `MajorExitProfile` contains:

| Field | Description |
|-------|-------------|
| `major_name` | Normalized major name |
| `discipline_gate` | 理工 / 文史 / 艺体 / 综合 |
| `study_profile` | `ability_tags`, `learning_notes`, `lab_required`, `internship_required` |
| `career_profile` | `exit_tags`, `representative_exits`, `undergraduate_employability` (strong/medium/weak/unclear), `career_notes` |
| `dependency_profile` | `postgraduate_dependency`, `school_dependency`, `city_dependency`, `family_resource_dependency` |
| `fit_profile` | `recommended_for`, `not_recommended_for`, `candidate_fit_score` (0–10, only if candidate provided) |
| `risk_profile` | `risk_tags`, `adjustment_regret_risk` (high/medium/low), `risk_notes` |
| `decision_notes` | `recommended_conditions`, `not_recommended_conditions`, `alternatives` |
| `evidence` | `rule_based: true`, `gaps` (list of data gaps when major not in KB) |

## Knowledge Base Coverage

Built-in KB entries (deterministic analysis):
- 电气工程及其自动化 / 电气类
- 自动化
- 计算机类 / 软件工程 / 人工智能
- 能源与动力工程
- 土木工程
- 矿业工程 / 采矿工程
- 临床医学
- 法学

When a major is NOT in the KB, the script returns a skeleton profile with `evidence.gaps` listing the missing data. These profiles are low-confidence and must be reviewed manually before use.

## Candidate Fit Score Logic

When `candidate_profile` is provided, `fit_profile.candidate_fit_score` (0–10) is computed from:
1. **Career goal match** (+3) — major keywords match `career_goals` keywords
2. **Family employment constraint** (+1.5) — `undergraduate_employability = strong` when `must_undergraduate_employment` is true
3. **Rejected major penalty** (−5) — major name appears in `absolutely_rejected_majors`
4. **Avoided major penalty** (−2) — major name appears in `avoided_schools_or_majors`
5. **Postgraduate dependency vs budget** (−1.5) — high postgraduate_dependency when `cannot_afford_postgraduate` is true

Score is clamped to [0, 10].

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/major_exit_profile.schema.json` | MajorExitProfile output schema |
| `../../shared/references/major_exit_methodology.md` | Methodology narrative |
| `../../shared/config/tag_dictionary.yaml` | Tag definitions used in exit_tags and ability_tags |
| `../../decision_engine/major_exit_analyzer.py` | Deterministic analysis script |

## Boundaries

- Do not decide final volunteer order or admission risk.
- Do not generate career advice text not backed by the KB entry.
- When a major is not in the KB, surface `evidence.gaps` to the final reviewer before using the profile in plan generation.
- `candidate_fit_score` is a heuristic signal, not a guarantee.
