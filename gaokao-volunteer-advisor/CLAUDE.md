# Gaokao Volunteer Advisor

## Scope

This repository is a Claude Code native plugin plus a deterministic Python decision engine for Gaokao volunteer planning.

It is designed for:
- live collection of official rules and admission information during the session
- deterministic filtering, risk ranking, fit scoring, and report generation
- candidate-centered recommendations with explicit no-promise constraints

It is **not** designed to ship bundled admission datasets, sample case libraries, or prebuilt local data packages.

## Current Architecture

- `skills/` defines the workflow and live-search behavior.
- `.claude/skill_router.py` routes slash commands to the corresponding skill.
- `decision_engine/` contains deterministic downstream computation.
- `shared/` contains schemas, rules, and templates.

The public version assumes that current-year policy, plan, charter, and historical reference data are searched and verified during the active planning session. If you want to run the engine directly, you must provide the structured input payload yourself.

## Public Repo Policy

- No bundled `evaluations/` sample set
- No prebuilt annual local data package workflow
- No hardcoded local filesystem paths
- No admission promise language

## Supported Slash Commands

- `/gaokao-master-controller`
- `/gaokao-intake-diagnostic`
- `/gaokao-major-funnel`
- `/gaokao-candidate-profiler`
- `/gaokao-province-rules`
- `/gaokao-source-governance`
- `/gaokao-admission-unit`
- `/gaokao-hard-filter`
- `/gaokao-risk-ranker`
- `/gaokao-fit-scorer`
- `/gaokao-major-exit`
- `/gaokao-major-confusion-guard`
- `/gaokao-career-path`
- `/gaokao-city-industry`
- `/gaokao-university-profile`
- `/gaokao-plan-generator`
- `/gaokao-explanation-builder`
- `/gaokao-final-reviewer`
- `/gaokao-report-writer`
- `/gaokao-holland-test`
- `/gaokao-vocational-upgrade-path`
- `/gaokao-stakeholder-alignment`

## Minimal CLI Usage

All CLI examples below assume that you already have a structured JSON input file from your live-search workflow.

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

## Inputs

The engine expects structured inputs such as:
- `candidate_profile`
- `admission_units`
- `source_documents`

Those records should come from live collection and verification, not from stale bundled local snapshots.

## Safety Position

- Never promise admission.
- Never treat third-party data as final-plan evidence without official confirmation.
- Never release a final recommendation before current-year official constraints are verified.
