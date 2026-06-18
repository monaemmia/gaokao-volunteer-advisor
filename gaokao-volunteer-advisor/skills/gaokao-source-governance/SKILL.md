---
name: gaokao-source-governance
description: "Source governance and evidence management for Gaokao planning. Use when Codex needs to classify official and third-party sources, decide whether data may support hard admission rules, create source_document records, bind source_ids to claims, or prevent unofficial data from being used as final evidence."
---

# Gaokao Source Governance

## Role

Decide whether a source can be used and how it should be recorded. Hard constraints require A0/A1 evidence.

## Workflow

1. Identify source publisher, year, province, school, document type, and retrieval path.
2. Classify authority level with `source_priority.yaml`.
3. Decide allowed uses: hard rule, supporting context, cross-check only, or lead only.
4. Create or update a `source_document` record.
5. Validate source records with the deterministic script when records are available.
6. Flag conflicts, stale year, unverifiable claims, and third-party-only evidence.

## Script Entry

From the plugin root, validate source records with:

```powershell
python -m decision_engine.validate_source --input <case-or-source-json> --output <validation-json>
```

Use the script before downstream skills rely on `source_id`, `authority_level`, `allowed_uses`, or `source_status`. Treat any script error as a blocker for hard constraints and final plan evidence.

## Shared Resources

Read `../../shared/config/source_priority.yaml`, `../../shared/schemas/source_document.schema.json`, `../../shared/references/source_governance.md`, and `../../shared/references/decision_engine_usage.md`.

## Boundaries

Do not parse full admission plans or generate recommendations. Return source usability and evidence requirements.
