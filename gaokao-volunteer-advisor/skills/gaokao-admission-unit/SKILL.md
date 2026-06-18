---
name: gaokao-admission-unit
description: "Current-year admission unit matcher for Gaokao planning. Use when Codex needs to convert candidate province, batch, subject category, school candidates, and major directions into real admission units, major groups,专业+院校 entries, plan counts, tuition, campuses, adjustment scopes, and source-linked DecisionUnits."
---

# Gaokao Admission Unit

## Role

Map abstract school and major intentions to current-year real admission units.

## Workflow

1. Confirm province, year, batch, subject category, and province volunteer unit type.
2. Match candidate school and major directions against current-year admission plans.
3. Build `DecisionUnit` records.
4. Include group code, all group majors, plan count, tuition, campus, subject requirements, adjustment scope, and source IDs.
5. Mark units that lack plan source, charter source, or major group details.

## Shared Resources

Read `../../shared/schemas/admission_unit.schema.json`, `../../shared/references/decision_unit.md`, and the relevant `../../shared/config/province_adapters/{province}.yaml`.

## Boundaries

Do not hard-filter or risk-rank units; pass structured units to the next skills.
