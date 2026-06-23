# Gaokao Volunteer Advisor

`gaokao-volunteer-advisor` is a Claude Code plugin and deterministic Python engine for Chinese Gaokao volunteer planning.

This public version is intentionally **data-light**:
- no bundled sample cases
- no built-in local admission dataset
- no prebuilt annual data-package dependency
- live official-source search is the primary workflow

## What It Does

- candidate profiling
- province rule interpretation
- source governance
- admission-unit filtering
- risk ranking
- multidimensional fit scoring
- major-exit analysis
- volunteer plan generation
- final review and report writing

## Repository Layout

```text
.claude/           Claude Code plugin config and skill router
decision_engine/   Deterministic Python engine
shared/            Schemas, configs, templates, references
skills/            Skill-level workflow definitions
```

## Important Positioning

This repository does **not** promise admission and does **not** ship authoritative local admissions data. Final recommendations should be based on current-session verification of official sources.

## Quick Start

Use the slash-command workflow in Claude Code, or run the engine directly with your own structured inputs:

```powershell
python -m decision_engine.validate_candidate --input candidate.json --output candidate_validation.json
python -m decision_engine.validate_source --input case.json --output source_validation.json
python -m decision_engine.hard_filter --input case.json --output hard_filter.json
python -m decision_engine.risk_ranker --input case.json --hard-filter-results hard_filter.json --output risk.json
python -m decision_engine.fit_scorer --input case.json --hard-filter-results hard_filter.json --risk-results risk.json --output fit.json
python -m decision_engine.plan_generator --input case.json --hard-filter-results hard_filter.json --risk-results risk.json --output plan.json
python -m decision_engine.final_reviewer --plan plan.json --hard-filter-results hard_filter.json --risk-results risk.json --candidate-validation candidate_validation.json --source-validation source_validation.json --output final_review.json
python -m decision_engine.report_writer --plan plan.json --final-review final_review.json --risk-results risk.json --source-documents case.json --output report.md
```

## Notes

- You must provide your own structured `case.json` input.
- The public repo treats local cached data as optional at most, never as a required dependency.
- If current-year official constraints are not verified, the final reviewer should block final-plan release.
