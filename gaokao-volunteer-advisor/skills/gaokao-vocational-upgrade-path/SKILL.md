---
name: gaokao-vocational-upgrade-path
description: "专升本路径规划技能。当候选人 upgrade_intent=junior_to_bachelor 时使用。搜索目标省份专升本招生计划，按专业对口度和历史录取难度对专科选校及升本目标院校排序，生成 upgrade_path_plan 输出块。"
---

# Gaokao Vocational Upgrade Path

## Role

为有明确专升本意向的专科考生（`upgrade_intent = "junior_to_bachelor"`）规划两阶段路径：

1. **专科选校阶段**：在专科批中优先选择升本率高、专业对口的职业院校
2. **升本目标阶段**：搜索目标本科专业和院校，评估录取难度和名额

本技能在 `gaokao-plan-generator` 之后运行，用于补充 `upgrade_path_preview` 块的在线核实和延伸建议。

---

## Workflow

### Step 1 — 确认前提条件

- 确认 `candidate.upgrade_intent = "junior_to_bachelor"`
- 获取 `candidate.preferred_majors`（升本目标方向）
- 确认 `candidate.province`（专升本政策因省而异）
- 核实 `plan.upgrade_path_preview` 是否已由 `plan_generator` 生成

### Step 2 — 搜索专升本招生政策

搜索以下信息源（当年版本，非上年）：

| 数据类型 | 搜索目标 |
|---------|---------|
| 省级专升本招生政策 | `[省份] + "专升本" + "招生计划" + [年份]` → 省招考院官网 |
| 专科院校升本率 | `[候选院校名] + "专升本升学率"` → 学校官网就业质量报告 |
| 目标本科专业名额 | `[目标本科院校] + [专业] + "专升本" + "招生人数"` → 招考院平台 |

**关键注意事项**：
- 专升本招生政策和名额每年可能调整，必须搜索当年版本
- 省内专升本（仅限在本省报考）与跨省专升本（部分省份允许）规则不同
- 独立招生的专升本考试科目因省因校不同，需核实目标院校具体要求

### Step 3 — 专科选校评估（升本视角）

对候选专科单元，按以下维度评分并排序：

| 维度 | 权重 | 评估方式 |
|-----|------|---------|
| 专升本升学率（`undergraduate_transfer_rate`） | 40% | 学校就业报告或单元字段 |
| 目标专业对口度 | 30% | 候选专科专业 → 目标本科专业的直接对口关系 |
| 目标本科院校匹配度 | 20% | 该专科专业的常见升本目标院校是否含候选人目标 |
| 双高计划等级（`dual_high_classification`） | 10% | A类 > B类 > 普通公办 > 民办 |

### Step 4 — 升本目标院校排序

根据候选人目标专业方向，搜索并排序：

| 维度 | 权重 |
|-----|------|
| 招生名额（当年计划数） | 35% |
| 录取竞争度（历史录取比）| 30% |
| 专业实力（教育部学科评估）| 20% |
| 地理位置与候选人省份的政策关系 | 15% |

### Step 5 — 生成 upgrade_path_plan 输出

将结果写入 workflow_state 的 `upgrade_path_plan` 字段：

```json
{
  "upgrade_path_plan": {
    "stage_1_vocational": {
      "top_schools": [
        {
          "university_name": "...",
          "vocational_major": "...",
          "undergraduate_transfer_rate": 0.35,
          "dual_high_classification": "B",
          "reason": "升本率高且专业对口..."
        }
      ],
      "data_confidence": "medium",
      "data_sources": ["..."]
    },
    "stage_2_bachelor_targets": {
      "top_targets": [
        {
          "university_name": "...",
          "major": "...",
          "estimated_plan_count": 20,
          "transfer_difficulty": "medium",
          "notes": "..."
        }
      ],
      "exam_subjects": ["..."],
      "enrollment_timeline": "通常在大三下学期（3月）报名"
    },
    "pathway_summary": "...",
    "caveats": [
      "以上数据基于[年份]招生计划，次年可能调整",
      "专升本录取名额受当年生源和政策影响较大",
      "建议在大二下学期再次确认目标院校当年招生计划"
    ]
  }
}
```

---

## 关键约束

1. **不得承诺升本成功率**：只提供历史升学率数据和录取难度评估，不做保证
2. **必须区分省内专升本和跨省升本**：政策差异大，不得混用
3. **名额数据有效期仅为当年**：历史名额仅供参考，实际以当年公告为准
4. **升本规划不影响专科选校的 S 级判断**：升本路径是额外增益，不替代 hard_filter 和 risk_ranker 的主判断

---

## 触发条件

| 条件 | 说明 |
|-----|------|
| `candidate.upgrade_intent = "junior_to_bachelor"` | 必须满足，否则跳过本技能 |
| `plan.upgrade_path_preview ≠ null` | plan_generator 已识别出候选专科单元 |
| 候选人目标专业方向已知 | `preferred_majors` 已填写 |

---

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/volunteer_plan.schema.json` | `upgrade_path_preview` 字段定义 |
| `../../shared/config/vocational_excellence.yaml` | 双高计划院校参考表 |
| `../../shared/schemas/admission_unit.schema.json` | `undergraduate_transfer_rate` / `transfer_to_bachelor_targets` 字段 |
