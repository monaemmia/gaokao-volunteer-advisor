---
name: gaokao-source-governance
description: "Source recording and evidence quality management for Gaokao planning. Use when Codex needs to record what data was found, where it came from, and whether it is authoritative enough to support hard admission rules or final plan decisions. In the dynamic collection model, this skill documents sources found during real-time search rather than pre-validating a static data package."
---

# Gaokao Source Governance

## Role

Record and classify the sources found during data collection. Determine whether each source is authoritative enough to support hard decisions (招生规则、录取方案). Flag sources that are too weak for hard use.

In the dynamic collection model: source governance happens **alongside** data collection, not as a separate pre-step. Each time a piece of data is found, record its source and assess its authority level.

---

## Workflow

### Step 1 — For Each Piece of Data Found, Record a Source Entry

```
来源记录:
  数据类型: [省级政策 / 招生计划 / 历史位次 / 章程 / 专业信息]
  来源URL: [实际找到的网址]
  发布机构: [省招考院 / 学校官网 / 阳光高考 / 第三方]
  发布时间: [年份 or 具体日期]
  权威等级: [A0 / A1 / B1 / B2 / C]
  允许用途: [硬约束 / 位次估算 / 参考 / 不可用于最终方案]
```

### Step 2 — Classify Authority Level

| Level | Description | Allowed uses |
|-------|-------------|-------------|
| A0 | 国家级官方当年文件（教育部、国家招办） | All uses including hard rules |
| A1 | 省级官方当年文件 or 当年高校官方章程 | All uses including hard rules |
| B1 | 官方历年数据（往年位次、历年计划） | Risk estimation, historical analysis |
| B2 | 官方描述性文件（学校官网专业介绍等） | Context only, not hard rules |
| C | 第三方平台汇总（阳光高考数据、掌上高考等） | Reference and cross-check only |

**Hard rules require A0 or A1.** B1/B2/C sources cannot be the sole basis for exclude/not_as_safety decisions.

### Step 3 — Flag Weak or Missing Sources

| Situation | Action |
|-----------|--------|
| Hard rule based on B2 or C source | Flag `manual_review_required` |
| Key data found only on third-party platform | Note as C-level; seek official confirmation |
| No source found for a required data type | Mark field as missing; apply conservative default |
| Source URL returns 404 or is inaccessible | Try alternate search; note "source inaccessible" |
| Source is from a different year than the plan year | Mark as B1 (historical); flag for current-year verification |

### Step 4 — Cross-Check When Multiple Sources Exist

If the same data is found from multiple sources and they conflict (e.g., two different plan counts):
- Use the higher-authority source
- Flag the conflict explicitly
- Set `source_conflict: true` on the affected unit

---

## Source Record Format

```json
{
  "source_id": "src_[type]_[province]_[year]_[school_or_scope]",
  "source_type": "province_policy | admission_plan | admission_charter | major_admission_line | major_info",
  "source_title": "...",
  "publisher": "...",
  "publisher_level": "national | provincial | university | third_party",
  "publish_date": "YYYY-MM or YYYY",
  "year": 2026,
  "authority_level": "A0 | A1 | B1 | B2 | C",
  "source_status": "current | verified_historical | prior_year_fallback | third_party",
  "allowed_uses": ["hard_constraints", "final_plan", "low_risk", "reference_only"],
  "source_url": "https://...",
  "retrieval_date": "2026-06-19",
  "confidence_level": "high | medium | low"
}
```

## Per-Unit Source Summary (写入 admission_unit.source_records)

每个招生单元在 `gaokao-admission-unit` Step 4 完成后，应在 JSON 中写入 `source_records` 字段，用于报告层引用：

```json
"source_records": {
  "admission_plan": {
    "url": "https://...",
    "year": 2026,
    "authority_level": "A1",
    "note": "学校官网当年分省计划"
  },
  "charter": {
    "url": "https://...",
    "year": 2025,
    "authority_level": "A1",
    "note": "上年章程，当年尚未发布",
    "status": "prior_year_fallback"
  },
  "historical_ranks": [
    {"year": 2024, "url": "https://...", "authority_level": "A1"},
    {"year": 2023, "url": "https://...", "authority_level": "B1"},
    {"year": 2022, "url": "https://...", "authority_level": "B1"}
  ]
}
```

`gaokao-explanation-builder` 和 `gaokao-report-writer` 从此字段提取引用内容。若 `source_records` 缺失，报告层只能标注"来源未记录"。

---

## Script Entry (Optional)

For structured source validation when JSON input is available:

```powershell
python -m decision_engine.validate_source --input <case.json> --output <validation.json>
```

---

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/config/source_priority.yaml` | Authority levels and allowed-use rules |
| `../../shared/schemas/source_document.schema.json` | Source record schema |
| `../../shared/references/data_sources.md` | Where to find data and how to assess quality |

## Boundaries

- Do not generate source records for data that was not actually found.
- Do not upgrade a C-level source to A-level based on the source's self-description.
- Source governance is not a blocker for starting analysis — record as you go, flag gaps at the end.
