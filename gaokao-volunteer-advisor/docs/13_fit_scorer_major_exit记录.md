# 第十三阶段：多维适配评分与专业出口分析

## 完成内容

### 新增脚本

| 文件 | 职责 |
|------|------|
| `decision_engine/fit_scorer.py` | 8维度适配评分引擎；strategy自动检测；策略加权合分 |
| `decision_engine/major_exit_analyzer.py` | 规则化专业出口画像；8个内置专业类别KB；考生适配分 |

### 新增/升级 Schema

| 文件 | 变更 |
|------|------|
| `shared/schemas/fit_score.schema.json` | 新增 `per_strategy_scores`, `detected_strategy`, `dimension_notes` |
| `shared/schemas/major_exit_profile.schema.json` | 升级 study_profile/career_profile/dependency_profile/fit_profile/risk_profile/evidence 子结构 |

### 更新 `__init__.py`

`fit_scorer` 和 `major_exit_analyzer` 已加入 `__all__`。

### demo_pipeline 集成

`run_demo()` 新增两个步骤：
- `fit_scores = score_units(candidate, admission_units, hard_filter_results, risk_results)`
- `major_exit_profiles = analyze_units(admission_units, candidate=candidate)`

结果字典新增 `fit_scores`、`major_exit_profiles` 字段。
`summary` 新增 `scored_unit_count`、`major_exit_kb_gap_count`。

### SKILL.md 更新

| 文件 | 新增内容 |
|------|---------|
| `skills/gaokao-fit-scorer/SKILL.md` | 脚本入口；8维度表；策略检测说明；输出字段说明 |
| `skills/gaokao-major-exit/SKILL.md` | 脚本入口；输出字段表；KB覆盖列表；考生适配分逻辑；边界 |

### 参考文档更新

| 文件 | 变更 |
|------|------|
| `shared/references/decision_engine_usage.md` | 新增 Fit Scorer 和 Major Exit Analyzer 两节；Output Handling 补充保留字段 |
| `shared/references/fit_scorer_methodology.md` | 从1行扩展为完整方法论（8维度定义；策略检测映射；加权公式；解读指南；局限） |
| `shared/references/major_exit_methodology.md` | 从3行扩展为完整方法论（7子结构定义；适配分逻辑表；KB范围表；去重逻辑；局限） |

## 验证结果

运行环境：Python 3.x，jsonschema Draft202012Validator

### fit_scorer 输出（case_package_xref_test.json，5个志愿单元）

| 单元 | 专业 | total_score | detected_strategy |
|------|------|------------|-------------------|
| 昆明理工大学-矿业工程类 | 矿业工程 | 7.52 | employment_first |
| 昆明理工大学-土木工程 | 土木工程 | 6.85 | employment_first |
| 云南大学-电气工程 | 电气工程及其自动化 | 7.18 | employment_first |
| 昆明医科大学-临床医学 | 临床医学 | 5.30 | employment_first |
| 云南护理职业学院-护理学 | 护理学 | 4.53 | employment_first |

护理（已排斥+S0）得分最低；电气/矿业/土木高于6分。无 schema 错误。

### major_exit_analyzer 输出（8个唯一专业）

- KB命中：6个（矿业工程、土木工程、电气工程及其自动化、临床医学、能源与动力工程、计算机类）
- KB缺口：2个（材料科学与工程、护理学）
- 矿业工程：`candidate_fit_score = 8.0`（家庭矿业背景 + 电网/国企目标 + 本科就业强）

### demo_pipeline 回归（case_ordinary_family_employment.json）

```
final_review_passed: true
scored_unit_count: 5（含护理学排斥单元）
major_exit_kb_gap_count: 0（该案例无KB缺口）
```

## 未解决的 KB 缺口（供后续阶段填补）

- 材料科学与工程
- 护理学
- 采矿工程（已由矿业工程条目覆盖，但独立词条尚无）

## 阶段边界

- 本阶段**不生成**推荐文字（由 gaokao-explanation-builder 负责）
- 适配分是启发式信号，不覆盖 hard_filter 排除结果
- KB 缺口必须在最终审核（final_reviewer）中体现，不可静默略过
