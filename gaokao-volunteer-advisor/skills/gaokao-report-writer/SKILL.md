---
name: gaokao-report-writer
description: "Report writer for Gaokao volunteer planning outputs. Use after final review passes to format results into consultant-facing or family-facing Markdown reports. Includes data source citations, confidence levels, fallback guidance, and the 7-item review checklist. Never generates a final report before final reviewer approves."
---

# Gaokao Report Writer

## Role

Format approved planning results into readable reports. Every report must include: data source citations for key claims, confidence level disclosures for low-certainty judgments, withdrawal guidance, and review checklist status. Never generate a final report if `final_review.passed = false`.

---

## Workflow

1. Confirm `final_review.passed = true`. If false — stop; output the blocking issues instead.
2. Select report type: consultant internal report or family-readable report.
3. Populate all sections from structured inputs (plan, explanation, risk, fit, review).
4. Include data source references for key facts (province rules, historical rank data).
5. Include confidence disclosures for any low-confidence conclusions.
6. Include `fallback_guidance` (征集志愿) section.
7. Include `final_review_checklist` status (pass/fail per item).
8. Verify: no promise language in generated text.

---

## Report Sections

| Section | Contents | Required |
|---------|---------|---------|
| 考生概况 | Province, score, rank, subject category, batch | Yes |
| 策略说明 | Detected strategy type and rationale | Yes |
| 志愿方案表 | All strategies; unit list with 冲/稳/保 labels, S/T levels | Yes |
| 排除单元说明 | Excluded units with reason; rescuable flag | Yes |
| 关键风险提示 | `overall_warning` from plan; data gap warnings | Yes |
| 专业出口参考 | Key major exit profiles for units in plan | When available |
| 征集志愿指引 | `fallback_guidance` block | Yes |
| 数据来源与置信度 | Per-unit data quality summary; source citations | Yes |
| 审核清单 | 7-item checklist with pass/fail status | Yes |

---

## Data Source Citation Format

For each key fact in the report, cite the source:

```
历史录取位次数据：[学校名称] [专业组]
  来源：[学校官网历年录取 / 省招考院官网]
  覆盖年份：[2023, 2024, 2025]
  数据层级：[专业组最低位次 / 校线]
  置信度：[高/中/低]
```

---

## Confidence Disclosure Format

When a conclusion is based on limited data:

```
⚠️ 低置信度提示：
[学校名称] [专业组] 的录取风险估算仅基于 [X] 年历史数据，
参考意义有限。建议在官方数据公布后重新核对。
```

---

## Forbidden Language Patterns

Do not write:
- "确保录取" / "保证录取" / "稳上" (unless S5 with high confidence, and even then only "概率较高")
- "一定能录取"
- "录取没有问题"
- Any text implying the advisor guarantees an outcome

Always use:
- "录取概率较高（S5）"
- "基于历史位次，录取可能性较大，但无法保证"
- "需结合当年招生情况最终确认"

---

## Script Entry (Optional)

```powershell
# Draft for internal checking / final-review scan
python -m decision_engine.report_writer --plan <volunteer-plan.json> --draft-mode --output <report-draft.md>

# Formal report after final review passes
python -m decision_engine.report_writer --plan <volunteer-plan.json> --final-review <final-review.json> --output <report.md>
```

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/report_templates/consultant_report.md` | Consultant template |
| `../../shared/report_templates/family_readable_report.md` | Family template |
| `../../shared/references/safety_rules.md` | Forbidden language patterns |

## Boundaries

- Do not generate a final report without `final_review.passed = true`.
- Do not omit data source citations or confidence disclosures.
- Do not remove or weaken any risk warnings from the plan output.
- Do not omit `fallback_guidance` from the report.
