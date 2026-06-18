# Skill 脚本入口接入记录

## 本次完成内容

1. 新增 `shared/references/decision_engine_usage.md`：
   - 记录 candidate validation、source validation、hard filter、risk ranker 和 demo pipeline 的命令入口。
   - 说明输入、输出和下游处理原则。

2. 更新关键 Skill：
   - `gaokao-master-controller`
   - `gaokao-source-governance`
   - `gaokao-candidate-profiler`
   - `gaokao-hard-filter`
   - `gaokao-risk-ranker`
   - `gaokao-final-reviewer`

3. 接入原则：
   - 有结构化输入时优先运行确定性脚本。
   - 脚本输出不是最终解释文本，而是下游技能的结构化证据。
   - 校验失败、硬过滤失败、非保底限制和人工复核项必须传递到终审。

## 当前边界

- 本阶段未修改 marketplace，未安装插件。
- 未把脚本入口接入所有 18 个 skill；只接入当前最关键的主控、资料、考生、硬过滤、风险和终审。
- 计划生成、解释生成和报告写作还需要在下一阶段读取这些结构化输出。

## 下一步

第六阶段应扩展 plan/report 链路：

1. 让 `gaokao-plan-generator` 明确读取 `hard_filter_results.json` 和 `risk_results.json`。
2. 让 `gaokao-explanation-builder` 使用 `risk_reasons`、`matched_rules` 和 `source_ids` 生成可追溯解释。
3. 让 `gaokao-report-writer` 输出候选表、排除表、风险摘要和资料依据。
4. 增加一个最小 `volunteer_plan` 生成脚本或样例输出。
