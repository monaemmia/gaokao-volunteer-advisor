# 资料治理规则

本插件的所有候选方案必须能追溯到资料来源。资料治理的目标不是堆积网页，而是把资料转成可审计、可复核、可被不同 skill 调用的决策输入。

## 一、资料分级

使用 `shared/config/source_priority.yaml` 中的 A0、A1、B1、B2、C 五级资料。

- A0：国家级权威政策、专业目录、教育部相关公开资料。用于国家政策约束和专业目录归一。
- A1：省级考试院、招生主管部门、高校当年招生章程和当年招生计划。用于硬性约束、最终方案和省份适配。
- B1：官方历史录取、投档、位次、一分一段等数据。用于风险排序和低风险边界估计。
- B2：高校官网、就业质量报告、培养方案、城市统计、行业规划等官方或可验证结构化资料。用于学校、专业、城市、职业解释。
- C：第三方平台、媒体、论坛、社交内容。只能作为采集线索，不得直接支撑最终推荐。

## 二、强制使用边界

`hard_filter`、`province_rules`、`admission_unit`、`plan_generator` 在生成最终方案时必须遵守以下边界：

- 当前年招生计划、批次、志愿单位、调剂、退档和体检限制，只能由 A1 或明确适用的 A0 支撑。
- 风险排序可以使用 B1 历史数据，但必须标注年份、数据粒度和是否为投档线、专业线或最低录取线。
- 院校和专业解释可以使用 B2，但不得把宣传性文字当作强结论。
- C 级资料只能写入 `collection_lead` 或 `verification_notes`，不能进入候选方案的 `evidence` 主链。

## 三、冲突处理

当资料出现冲突时，按以下顺序处理：

1. 当前年 A1 资料优先于历史资料和第三方资料。
2. 国家专业目录、政策定义等事项由 A0 优先。
3. 省份执行规则以当年省级 A1 文件为准。
4. 同级资料冲突时，标记为 `conflicted`，阻断相关字段进入最终方案。
5. 无法确认是否过期的资料，不能用于硬性约束。

冲突记录至少包括：冲突来源、冲突字段、冲突摘要、阻断的下游用途。

## 四、SourceDocument 最小字段

每份资料至少要形成一个符合 `shared/schemas/source_document.schema.json` 的记录，包含：

- `source_id`
- `source_type`
- `source_title`
- `authority_level`
- `source_status`

用于最终报告或候选方案时，还应补充：

- `publisher`
- `publish_date` 或 `year`
- `source_url` 或 `raw_file_path`
- `allowed_uses`
- `citation_text`
- `checksum`，当有本地原始文件时必填

## 五、资料存储

推荐目录结构：

```text
data/
  raw/
    province/
    university/
    national/
  parsed/
    text/
    tables/
  indexes/
  sources/
```

原始资料、解析文本和结构化表格应分开保存。解析文本不能替代原始资料。所有被用于决策的表格都应能回溯到 `source_id`。

## 六、Skill 使用要求

- `gaokao-source-governance` 负责采集、分级、记录和冲突标注。
- `gaokao-annual-data-builder` 只能从已验证资料生成年度数据包。
- `gaokao-province-rules` 只能从 A1/A0 资料写入省份适配器。
- `gaokao-hard-filter` 必须拒绝没有官方资料支撑的硬性限制。
- `gaokao-risk-ranker` 必须区分历史风险推断和当年计划可报性。
- `gaokao-explanation-builder` 必须把关键结论关联到 `source_id` 或候选项 evidence。

## 七、输出禁区

以下表述不得出现在最终推荐中，除非有明确官方资料和模型计算支撑：

- “一定能录取”
- “保证不退档”
- “该专业就业一定好”
- “该城市一定适合”
- “第三方平台显示可以报，所以推荐”

最终输出应使用可审计表达：资料来源、适用年份、推断依据、风险等级和不确定性。
