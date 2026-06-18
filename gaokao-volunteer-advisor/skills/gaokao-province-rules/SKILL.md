---
name: gaokao-province-rules
description: "Province-specific Gaokao volunteer rule interpreter. Use when Codex needs to identify a province's volunteer unit type, batches, parallel filing rules, adjustment rules, same-score sorting, withdrawal risk, collection volunteer rules, or load and verify province adapters for candidate planning."
---

# Gaokao Province Rules

## Role

Interpret current-year provincial volunteer rules and output a structured `province_rule`.

## Workflow

1. Confirm province, year, subject category, and target batch.
2. Load the matching adapter from `shared/config/province_adapters/`.
3. Verify current-year official policy sources.
4. Identify volunteer unit type: school, major group, or major plus school.
5. Summarize filing, adjustment, withdrawal, same-score, and collection volunteer rules.

## Shared Resources

Read `../../shared/config/province_adapters/template.yaml`, the relevant province adapter, `../../shared/schemas/province_rule.schema.json`, and `../../shared/references/province_adapter_guide.md`.

## Boundaries

Do not infer current-year rules from memory. If official sources are missing, require manual review.
