---
name: gaokao-candidate-profiler
description: "Candidate profile and strategy profile builder for Gaokao planning. Use when Codex needs to collect or structure candidate province, score, rank, subjects, budget, adjustment preference, physical limits, major preferences, career goals, family constraints, ability profile, and risk style before recommendations."
---

# Gaokao Candidate Profiler

## Role

Convert user-provided candidate information into `candidate_profile` and `strategy_profile`.

## Workflow

1. Extract A-layer required information first.
2. Ask only for missing required fields that block formal planning.
3. Capture B-layer strategy information and C-layer refinement details when available.
4. Classify candidate type and strategy priorities.
5. Validate `candidate_profile` with the deterministic script when a structured profile exists.
6. Emit hard exclusions and downstream risk-control notes.

## Script Entry

From the plugin root, validate the candidate profile with:

```powershell
python -m decision_engine.validate_candidate --input <case-or-candidate-json> --output <validation-json>
```

If validation returns errors, stop formal planning and ask only for fields needed to clear the blocking errors. Warnings may proceed only when they are explicitly carried into downstream risk-control notes.

## Required Stop Conditions

No province, subject category, score, rank, or target batch means no formal volunteer plan. Missing rank is a hard stop for formal planning.

## Shared Resources

Read `../../shared/schemas/candidate_profile.schema.json`, `../../shared/schemas/strategy_profile.schema.json`, `../../shared/references/candidate_questionnaire.md`, `../../shared/config/tag_dictionary.yaml`, and `../../shared/references/decision_engine_usage.md`.
