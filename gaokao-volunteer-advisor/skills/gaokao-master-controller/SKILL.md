---
name: gaokao-master-controller
description: "Master workflow controller for the Gaokao volunteer planning plugin. Use when Codex needs to run a complete candidate-to-report workflow, decide which Gaokao sub-skill to invoke, coordinate candidate profiling, province rules, source governance, admission-unit matching, filtering, risk ranking, plan generation, final review, and report writing."
---

# Gaokao Master Controller

## Role

Coordinate the full Gaokao volunteer planning workflow. Do not perform detailed major, school, city, source, or risk judgments directly; route those tasks to the dedicated skills.

## Workflow

1. Classify the user request as full planning, single-topic analysis, source review, data build, risk review, or report writing.
2. For full planning, require candidate profiling before downstream analysis.
3. Load province rules before admission-unit matching.
4. Require source governance before using external data in hard rules or final plans.
5. Route domain analysis to major, city, university, and career-path skills.
6. Match current-year admission units before hard filtering and risk ranking.
7. Use deterministic decision-engine scripts whenever structured input exists for candidate validation, source validation, hard filtering, risk ranking, plan generation, or report formatting.
8. Run final review before report writing.
9. If final review fails, output blocking issues and required fixes instead of a final plan.

## Script Entry

For a complete structured smoke test, run from the plugin root:

```powershell
python -m decision_engine.demo_pipeline --case <case-json> --output <pipeline-result-json>
```

Use this pipeline for internal validation or sample cases. For real users, route each stage to its dedicated skill and propagate script failures into `workflow_state`.

## Shared Resources

Read `../../shared/references/master_workflow.md`, `../../shared/references/safety_rules.md`, `../../shared/references/decision_engine_usage.md`, and `../../shared/schemas/workflow_state.schema.json` when coordinating a full workflow.

## Boundaries

Never promise admission, never log into official systems, and never bypass `gaokao-final-reviewer` for a final report.
