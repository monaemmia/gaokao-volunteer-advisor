---
name: gaokao-final-reviewer
description: "Final quality gate for Gaokao volunteer plans. Use before any final report to audit a plan for data quality issues, hard-rule violations, missing evidence, adjustment-scope conflicts, volatility warnings, withdrawal guidance, and forbidden promise language. In the dynamic collection model, also checks that data was actually searched — not assumed from memory."
---

# Gaokao Final Reviewer

## Role

Act as the final quality gate. A plan that fails this review must not be presented as a final plan. In the dynamic collection model, this review also verifies that key data was obtained from actual online sources rather than from prior knowledge alone.

---

## Workflow

1. Check that province rules were searched from current-year official source (not assumed).
2. Check that each unit in the plan has: admission plan evidence, charter evidence or explicit "not found" note, and historical rank data.
3. Check hard-filter compliance — no excluded units in the plan.
4. Check risk levels — no S0 units; safety units meet S5 + T0–T2.
5. Check Stage 14 items: adjustment scope conflicts, 大小年 disclosures, withdrawal guidance.
6. Check data confidence — units with low/medium confidence must be flagged in the report.
7. Check report text for forbidden language.
8. Run the deterministic script when structured JSON outputs are available.

---

## Review Checklist (8 items)

| # | Check | Pass condition |
|---|-------|---------------|
| 1 | Province rules source | Searched from current-year official document (not memory) |
| 2 | Admission plan evidence | Each unit has current-year plan or "prior year, pending" flag |
| 3 | Charter evidence | Each unit has charter search result (found or "not found, manual review required") |
| 4 | Historical rank data | Each safety unit has ≥ 2 years rank data; confidence ≥ medium |
| 5 | Hard-filter compliance | No `exclude` or `not_final_plan` units in the volunteer order |
| 6 | S/T level safety | All safety units: S5 + T0–T2; no S0 anywhere in plan |
| 7 | Data disclosures | Volatile units, low-confidence units, data-gap units explicitly disclosed |
| 8 | No promise language | Report text contains no 录取承诺 language |

---

## Data Source Verification

In the dynamic collection model, verify:

| Data type | Evidence required |
|-----------|------------------|
| 省级志愿政策 | Source URL from provincial exam authority; current year |
| 招生计划 | Source URL (school or province); current year or flagged as prior year |
| 历史位次 | Specific year and rank values cited; source noted |
| 章程规则 | Charter year; specific clause referenced for adjustment rules |

If any of these was inferred from memory without a search, flag as `data_not_verified` and require re-search before final approval.

---

## Blocking vs. Advisory Issues

| Category | Meaning | Effect |
|----------|---------|--------|
| `blocking_issues` | Plan must not proceed without fixing | Block approval |
| `high_risk_issues` | Must be disclosed to family; plan may proceed with acknowledgment | Require family acknowledgment note |
| `data_gaps` | Missing data reducing confidence | Must appear in report with explicit note |
| `manual_review_items` | Require human check | Surface in the report and handoff list; do not silently drop |

---

## Common Blocking Issues

- Safety unit has confidence = low (only 1 year rank data)
- Safety unit's charter not found — adjustment rules unknown
- Any unit in volunteer order has `exclude` status
- Province rules sourced from memory, not verified online this session
- Adjustment scope contains absolutely rejected major, unresolved

---

## Script Entry (Optional)

```powershell
python -m decision_engine.final_reviewer \
  --plan <volunteer-plan.json> \
  --hard-filter-results <hard-filter.json> \
  --risk-results <risk.json> \
  --output <final-review.json>
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/config/final_review_rules.yaml` | Review rule definitions |
| `../../shared/schemas/final_review_result.schema.json` | Output schema |
| `../../shared/references/safety_rules.md` | Forbidden language patterns |
| `../../shared/references/data_sources.md` | What "searched from official source" means |

## Boundaries

- Do not rewrite the plan — only approve or reject with specific reasons.
- Do not pass a plan where required data was assumed from memory rather than searched.
- Do not silently ignore `manual_review_required` items from hard-filter; they must appear in the report and handoff list even when not blocking.
