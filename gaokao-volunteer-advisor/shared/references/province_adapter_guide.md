# 省份适配器编写指南

省份适配器用于把不同省份的高考政策、批次、志愿单位和投档规则转换为插件可执行的结构。它是最终方案生成的前置约束，不是说明文档。

## 一、适配器状态

`adapter_status` 只能使用以下值：

- `template`：结构模板，不可用于真实候选人。
- `draft_unverified`：已建立省份文件，但字段尚未完成官方核验。
- `partial_verified`：部分批次或字段已核验，可用于资料准备和内部测试，不可直接输出最终方案。
- `verified`：当前年份、目标省份和目标批次均已完成官方资料绑定，可用于最终方案。
- `archived`：历史适配器，只能用于复盘或历史数据处理。

最终报告生成前，`gaokao-final-reviewer` 必须检查目标省份适配器是否为 `verified`。

## 二、必须绑定的官方资料

省份适配器至少需要以下资料：

- 当年省级招生政策或志愿填报办法。
- 当年招生计划或官方计划查询数据。
- 当年一分一段表或等价位次资料。
- 目标批次的志愿数量、志愿单位、投档方式、录取规则。
- 调剂、退档、体检、语种、单科成绩等关键限制的官方来源。

历史投档线、专业录取线和学校往年数据用于风险排序，但不能替代当年招生计划。

## 三、批次字段

每个 `batches` 条目描述一个可执行批次。核心字段如下：

- `batch_code`：插件内部稳定编码。
- `batch_name`：官方批次名称。
- `batch_type`：ordinary、special、art、sports、early、collection 等。
- `volunteer_unit_type`：院校、院校专业组、专业、专业类等。
- `parallel_volunteer`：是否平行志愿。
- `volunteer_count`：该批次志愿单位数量。
- `major_count_per_unit`：每个志愿单位内可填专业数量。
- `has_major_adjustment`：是否存在专业调剂。
- `filing_rule`：投档规则，必须绑定 `source_id`。
- `admission_rule`：录取规则，必须绑定 `source_id`。
- `collection_rule`：征集志愿规则，适用时绑定 `source_id`。

如果官方资料没有明确字段，应保留 `null` 或 `unverified`，不能用经验值补齐。

## 四、志愿单位粒度

`default_volunteer_unit.active_grain` 必须与招生计划表粒度一致。常见粒度包括：

- `institution`
- `institution_major_group`
- `major`
- `major_class`

若省份使用“院校专业组”，则招生计划、风险数据和候选方案都必须保留专业组字段。若省份使用“专业+院校”或其他模式，也必须在 adapter 中明确。

## 五、规则进入下游的条件

规则字段进入下游前必须满足：

1. 字段不为 `unverified`。
2. 有对应 `source_id`。
3. `source_id` 对应资料的 `authority_level` 为 A1，或为明确适用的 A0。
4. 资料状态为 `current`。
5. 无同级冲突记录。

不满足条件时，相关技能只能输出“需补充资料”，不能生成最终建议。

## 六、云南样例的使用方式

`shared/config/province_adapters/yunnan.yaml` 当前是结构样例，状态为 `draft_unverified`。它的作用是说明云南适配器应填写哪些字段，不表示已经完成云南省 2026 年政策确认。

在正式使用云南省方案前，需要：

1. 采集云南省当年官方政策、招生计划、一分一段表和目标批次规则。
2. 为每份资料生成 SourceDocument。
3. 将 `source_id` 写入云南适配器对应字段。
4. 将批次、志愿单位、调剂、退档等字段从“待核对”改为官方口径。
5. 通过最终审查后，将 `adapter_status` 改为 `verified`。

## 七、禁止事项

- 不得用其他省份规则填充当前省份。
- 不得用往年规则自动推断当年规则。
- 不得把第三方平台整理的批次数量直接写入适配器。
- 不得在未核验时输出完整最终志愿方案。
- 不得把“未知”字段静默忽略；未知字段必须进入审查清单。
