# 高考志愿填报插件多 Skill 规划

整理目标：把 `对话记录` 中已经形成的完整系统，按 Codex 插件和 Skill Creator 的规范拆成一套多 Skill 插件。该规划不是 MVP 缩减版，而是完整插件蓝图。后续开发可以分阶段，但目录、职责、接口、共享资源和调用链先一次定型。

## 1. 设计原则

本插件采用“一个主控 Skill + 多个阶段 Skill + 共享资源库”的架构。

核心原则：

- 不把所有流程塞进一个巨型 Skill。
- 不把每个省份、每个专业、每个学校都做成独立 Skill。
- Skill 负责工作流、判断边界和工具调用；数据、规则、标签、模板放在共享资源中。
- 每个 Skill 的 `SKILL.md` 保持轻量，详细知识放入 `references/`，机器可读规则放入 `shared/config/`，结构约束放入 `shared/schemas/`。
- 一个 Skill 只解决一个明确任务，不跨边界替其他 Skill 做判断。
- 主控 Skill 负责流程编排，不承载具体专业、学校、城市、风险知识。
- 所有涉及录取规则、硬性资格和招生计划的结论必须经过来源治理和最终复核。

这套架构参考 Skill Creator 的 progressive disclosure 原则：先让 Codex 通过 skill metadata 触发正确 Skill，再由该 Skill 按需读取对应 references/config，而不是一次加载全量知识。

## 2. 插件名称与定位

插件目录名：

```text
gaokao-volunteer-advisor
```

中文名称：

```text
高考志愿填报辅助决策插件
```

插件定位：

基于官方招生数据、专业出口库、学校画像库、城市产业库、职业路径库和录取风险库，为高考志愿咨询场景提供资料整理、规则校验、候选生成、风险分层、多方案生成、报告输出和最终复核能力。

插件边界：

- 只做辅助决策，不替代考生最终填报。
- 不登录省考试院系统。
- 不索要身份证号、准考证号、账号密码、验证码。
- 不承诺录取。
- 不使用“必上”“稳录”“保录”“包录取”“绝对安全”等表达。
- 不把第三方预测数据作为官方依据。

## 3. 完整 Skill 列表

本插件规划 18 个 Skill。

```text
skills/
├── gaokao-master-controller/
├── gaokao-source-governance/
├── gaokao-annual-data-builder/
├── gaokao-province-rules/
├── gaokao-candidate-profiler/
├── gaokao-major-exit/
├── gaokao-major-confusion-guard/
├── gaokao-university-profile/
├── gaokao-city-industry/
├── gaokao-career-path/
├── gaokao-admission-unit/
├── gaokao-hard-filter/
├── gaokao-risk-ranker/
├── gaokao-fit-scorer/
├── gaokao-plan-generator/
├── gaokao-explanation-builder/
├── gaokao-final-reviewer/
└── gaokao-report-writer/
```

其中：

- `gaokao-master-controller` 是主控。
- `gaokao-source-governance` 和 `gaokao-final-reviewer` 是全局安全闸门。
- `gaokao-annual-data-builder` 负责年度资料建设。
- 中间 12 个 Skill 负责画像、专业、学校、城市、职业、招生单元、风险、评分和方案。
- `gaokao-report-writer` 负责最终报告表达。

## 4. Skill 职责设计

### 4.1 gaokao-master-controller

定位：完整流程主控 Skill。

触发场景：

- 用户要求生成完整高考志愿方案。
- 用户要求“从考生信息到最终报告”全流程处理。
- 用户说“开始志愿填报分析”“生成志愿方案”“按完整流程推进”。
- 用户给出一名考生情况，要求系统判断怎么报。

输入：

- 用户原始需求。
- 已有考生信息。
- 已有资料路径或数据库状态。
- 用户指定的目标：完整方案、单项分析、资料建设、风险复核等。

输出：

- 当前任务类型。
- 需要调用的 Skill 顺序。
- 当前缺失信息清单。
- 阶段状态摘要。
- 最终交给 `gaokao-report-writer` 的报告输入包。

职责边界：

- 只做流程编排和阶段调度。
- 不直接判断专业好坏。
- 不直接判断学校价值。
- 不直接给风险等级。
- 不绕过 `gaokao-final-reviewer` 输出最终方案。

必须读取的共享资源：

- `shared/references/master_workflow.md`
- `shared/references/safety_rules.md`
- `shared/schemas/workflow_state.schema.json`

### 4.2 gaokao-source-governance

定位：资料来源治理和证据管理 Skill。

触发场景：

- 需要判断一个资料来源能否用于结论。
- 需要建立 `source_documents`。
- 需要区分 A0/A1/B1/B2/C 来源。
- 需要处理官方资料、第三方资料、新闻报道、就业质量报告、招聘目录。
- 需要为结论绑定 `source_id`。

输入：

- 资料文件路径、URL、网页文本或用户给出的来源说明。
- 数据用途：硬性规则、专业出口、城市产业、学校画像、职业趋势、辅助参考。

输出：

- 来源等级。
- 是否可用于硬性判断。
- 是否需要交叉验证。
- `source_document` 记录。
- 待核查事项。

职责边界：

- 负责“资料能不能用”和“怎么记录证据”。
- 不负责解析全部招生计划。
- 不负责生成志愿方案。

必须读取的共享资源：

- `shared/config/source_priority.yaml`
- `shared/schemas/source_document.schema.json`
- `shared/references/source_governance.md`

### 4.3 gaokao-annual-data-builder

定位：年度资料建设 Skill。

触发场景：

- 需要整理某年高考志愿基础资料。
- 需要建设年度招生动态库。
- 需要导入招生计划、招生章程、一分一段表、历年投档线、专业录取线。
- 需要把 PDF、网页、Excel、CSV 转为结构化文件。

输入：

- 年份。
- 省份。
- 资料目录。
- 原始资料文件。
- 目标数据表或 schema。

输出：

- 年度资料清单。
- 原始文件保存路径。
- 结构化数据文件。
- 解析失败清单。
- 需要人工核查的字段。

职责边界：

- 负责建库和资料结构化。
- 不负责个案志愿方案。
- 不将未经治理的资料直接交给方案生成。

必须读取的共享资源：

- `shared/references/annual_data_build_guide.md`
- `shared/schemas/source_document.schema.json`
- `shared/schemas/admission_unit.schema.json`
- `shared/schemas/province_rule.schema.json`
- `shared/config/source_priority.yaml`

### 4.4 gaokao-province-rules

定位：省份志愿规则识别 Skill。

触发场景：

- 需要解释某省高考志愿规则。
- 需要判断志愿单位是院校、院校专业组还是专业+院校。
- 需要处理平行志愿、批次、投档规则、调剂规则、同分排序、征集志愿。
- 完整方案需要加载本省规则。

输入：

- 年份。
- 省份。
- 考生科类/选科。
- 目标批次。
- 省份规则资料或适配器。

输出：

- `province_rule`。
- 本省志愿规则摘要。
- 志愿单位类型。
- 调剂规则和退档风险说明。
- 需要人工核对的省份规则事项。

职责边界：

- 只解释省份规则和志愿结构。
- 不判断具体学校是否值得报。
- 不根据位次生成方案。

必须读取的共享资源：

- `shared/config/province_adapters/template.yaml`
- `shared/config/province_adapters/{province}.yaml`
- `shared/schemas/province_rule.schema.json`
- `shared/references/province_adapter_guide.md`

设计注意：

- 省份适配器是共享配置，不是一省一个 Skill。
- 每个省份适配器必须记录官方来源。
- 没有当年省份规则时，不能生成正式方案。

### 4.5 gaokao-candidate-profiler

定位：考生画像和策略画像 Skill。

触发场景：

- 用户提供分数、位次、选科、预算、偏好。
- 需要采集考生问卷。
- 需要判断考生类型。
- 完整流程开始时需要建立个案画像。

输入：

- 用户自然语言描述。
- 问卷回答。
- 已有 `candidate_profile` 草稿。

输出：

- `candidate_profile`。
- `strategy_profile`。
- 缺失必填项清单。
- 考生类型标签。
- 硬排除条件。

职责边界：

- 负责考生信息结构化。
- 不负责最终专业推荐。
- 不负责录取风险分层。
- 缺少位次时必须停止正式方案生成。

必须读取的共享资源：

- `shared/schemas/candidate_profile.schema.json`
- `shared/schemas/strategy_profile.schema.json`
- `shared/references/candidate_questionnaire.md`
- `shared/config/tag_dictionary.yaml`

画像层级：

- A 层必填：省份、年份、科类/选科、分数、位次、目标批次、批次线、是否调剂、预算、体检限制、单科成绩。
- B 层重要：家庭资源、地域偏好、专业偏好、职业目标、风险偏好。
- C 层细化：学习能力、性格偏好、工作环境排斥项。

### 4.6 gaokao-major-exit

定位：专业出口分析 Skill。

触发场景：

- 用户问某专业或专业类怎么样。
- 需要生成专业方向池。
- 需要判断专业是否适合某考生。
- 需要分析本科就业、读研依赖、考公考编、国企、电网、医院、教师、互联网、制造业路径。

输入：

- `candidate_profile`。
- `strategy_profile`。
- 专业名称、专业类或专业方向。
- 专业出口库数据。

输出：

- 推荐专业方向。
- 可选专业方向。
- 慎选专业方向。
- 排除专业方向。
- 每个专业方向的适合条件、风险、替代方向。

职责边界：

- 负责专业出口和适配。
- 不负责学校画像。
- 不负责城市产业事实判断。
- 不直接决定最终志愿顺序。

必须读取的共享资源：

- `shared/schemas/major_exit_profile.schema.json`
- `shared/references/major_exit_methodology.md`
- `shared/config/tag_dictionary.yaml`

### 4.7 gaokao-major-confusion-guard

定位：专业混淆排雷 Skill。

触发场景：

- 涉及名称相近但出口不同的专业。
- 涉及医学、计算机、电子信息、电气、自动化、法学、财经、师范等高混淆专业族。
- 用户把不同专业混为一谈。
- 方案中有调剂到相近但不可接受专业的风险。

输入：

- 专业名称或专业组内专业列表。
- 考生偏好和绝对排斥专业。
- 专业出口库。

输出：

- 易混淆专业对照。
- 专业出口差异。
- 误报风险。
- 调剂后悔风险。
- 需要在报告中提示的专业混淆点。

职责边界：

- 只负责专业混淆与误解排雷。
- 不负责完整专业出口评分。
- 不负责院校排序。

必须读取的共享资源：

- `shared/references/major_confusion_guide.md`
- `shared/config/tag_dictionary.yaml`
- `shared/schemas/major_exit_profile.schema.json`

重点专业族：

- 临床医学、口腔医学、医学影像学、医学影像技术、医学检验技术、护理学、药学。
- 计算机科学与技术、软件工程、人工智能、数据科学与大数据技术、网络工程、物联网工程、信息安全。
- 电气工程及其自动化、自动化、电子信息工程、通信工程、微电子科学与工程。
- 法学、知识产权、社会工作、行政管理、政治学。
- 汉语言文学师范、汉语言文学非师范、教育学、小学教育、学前教育。

### 4.8 gaokao-university-profile

定位：学校画像 Skill。

触发场景：

- 用户问某学校值不值得报。
- 需要建立学校候选池。
- 需要比较学校层级、行业背景、优势专业、区域认可度、就业质量。
- 需要分析民办、中外合作、校区、转专业风险。

输入：

- 学校名称或学校列表。
- 专业方向。
- 考生策略画像。
- 学校画像库。

输出：

- 学校价值判断。
- 学校优势标签。
- 学校风险标签。
- 与目标专业/职业路径的匹配理由。
- 同分替代学校方向。

职责边界：

- 负责学校画像。
- 不负责判断该校当年是否在本省招生该专业。
- 不负责录取风险等级。

必须读取的共享资源：

- `shared/schemas/university_profile.schema.json`
- `shared/references/university_profile_methodology.md`
- `shared/config/tag_dictionary.yaml`

### 4.9 gaokao-city-industry

定位：城市产业匹配 Skill。

触发场景：

- 用户问某城市适不适合某专业。
- 需要生成城市范围。
- 需要判断城市对计算机、电子信息、制造业、财经、法学、医学、师范等方向的支撑。
- 需要分析生活成本、就业半径、留城或回省价值。

输入：

- 城市或区域。
- 专业方向。
- 职业目标。
- 家庭所在地和地域偏好。
- 城市产业库。

输出：

- 推荐城市/区域。
- 慎选城市/区域。
- 专业-城市适配理由。
- 生活成本和竞争风险。
- 留城/回省策略建议。

职责边界：

- 负责城市产业和就业资源。
- 不负责学校层级判断。
- 不直接生成最终志愿顺序。

必须读取的共享资源：

- `shared/schemas/city_profile.schema.json`
- `shared/references/city_industry_methodology.md`
- `shared/config/tag_dictionary.yaml`

### 4.10 gaokao-career-path

定位：职业路径倒推 Skill。

触发场景：

- 用户明确目标为考公、考编、国企、电网、教师、医生、互联网、制造业、财经、政法等。
- 需要从职业目标倒推专业、学校类型、城市范围。
- 需要判断普通家庭就业路径。

输入：

- `candidate_profile`。
- `strategy_profile`。
- 职业目标。
- 招聘目录、岗位目录或职业路径库。

输出：

- 职业路径适配专业。
- 职业路径慎选专业。
- 学校类型建议。
- 城市/区域建议。
- 年度岗位目录待核查事项。

职责边界：

- 负责从目标路径倒推选择逻辑。
- 不替代年度岗位目录检索。
- 不负责最终录取风险。

必须读取的共享资源：

- `shared/references/career_path_methodology.md`
- `shared/schemas/career_path.schema.json`
- `shared/config/tag_dictionary.yaml`

### 4.11 gaokao-admission-unit

定位：招生单元匹配 Skill。

触发场景：

- 需要把学校、专业方向落到当年真实招生单元。
- 需要判断某校某专业是否在考生省份招生。
- 需要处理院校专业组、专业+院校、院校志愿。
- 需要获取专业组内全部专业、计划数、学费、校区、调剂范围。

输入：

- 年份、省份、批次、科类/选科。
- 学校候选池。
- 专业方向池。
- 当年招生计划和招生章程。

输出：

- `admission_unit` 列表。
- `DecisionUnit`。
- 专业组内专业明细。
- 与目标专业的匹配状态。
- 招生计划、学费、校区、调剂范围、source_id。

职责边界：

- 负责“想报”到“能报”的结构化匹配。
- 不负责硬性过滤结论。
- 不负责风险等级。

必须读取的共享资源：

- `shared/schemas/admission_unit.schema.json`
- `shared/references/decision_unit.md`
- `shared/config/province_adapters/{province}.yaml`

### 4.12 gaokao-hard-filter

定位：硬性条件过滤 Skill。

触发场景：

- 需要判断某招生单元是否能进入候选池。
- 需要处理选科、体检、单科、语种、资格、费用、校区、官方数据缺失。
- 需要执行排除、不得保底、不得进入最终方案等动作。

输入：

- `candidate_profile`。
- `admission_unit`。
- `province_rule`。
- `source_document` 状态。

输出：

- `hard_filter_status`。
- `exclude` 清单。
- `not_final_plan` 清单。
- `not_as_safety` 清单。
- `manual_review_required` 清单。
- 每条规则命中的原因。

职责边界：

- 只处理硬性规则和硬性候选资格。
- 不负责综合适配评分。
- 不因为学校好、城市好、专业热而放过硬伤。

必须读取的共享资源：

- `shared/config/hard_filter_rules.yaml`
- `shared/schemas/risk_assessment.schema.json`
- `shared/references/hard_filter_methodology.md`

### 4.13 gaokao-risk-ranker

定位：录取风险和调剂风险分层 Skill。

触发场景：

- 需要对招生单元做冲稳保分层。
- 需要判断 S0-S6、T0-T4。
- 需要处理位次、历年录取、招生计划变化、专业组变化、目标专业热度、专业线缺失。

输入：

- 通过硬过滤的 `admission_unit`。
- 考生位次。
- 历年录取数据。
- 招生计划变化。
- 专业组结构变化。
- 是否接受调剂。

输出：

- `admission_risk`。
- `adjustment_risk`。
- 置信度。
- 风险标签。
- 风险原因。
- 是否可作为冲、稳、保。
- 是否可作为真实保底。

职责边界：

- 负责风险分层。
- 不负责专业出口价值。
- 不负责综合排序。

必须读取的共享资源：

- `shared/config/risk_rules.yaml`
- `shared/schemas/risk_assessment.schema.json`
- `shared/references/risk_methodology.md`

### 4.14 gaokao-fit-scorer

定位：综合适配评分 Skill。

触发场景：

- 需要比较多个候选志愿哪个更适合。
- 需要按不同策略排序候选。
- 需要判断“值不值得报”。

输入：

- `candidate_profile`。
- `strategy_profile`。
- 专业出口结果。
- 学校画像结果。
- 城市产业结果。
- 职业路径结果。
- 风险分层结果。

输出：

- 分策略综合评分。
- 主要加分项。
- 主要扣分项。
- 候选排序依据。
- 不同策略下的取舍说明。

职责边界：

- 负责适配和排序，不负责硬过滤。
- 不能把 S0 或官方数据缺失严重的志愿重新拉回最终方案。

必须读取的共享资源：

- `shared/config/strategy_weights.yaml`
- `shared/config/tag_dictionary.yaml`
- `shared/references/fit_scorer_methodology.md`

### 4.15 gaokao-plan-generator

定位：多方案志愿生成 Skill。

触发场景：

- 需要生成志愿方案。
- 需要输出稳妥录取型、就业优先型、学校平台型等多套方案。
- 需要配置冲稳保梯度。

输入：

- 已过滤候选招生单元。
- 风险分层结果。
- 综合评分结果。
- 策略画像。
- 省份志愿数量和规则。

输出：

- `volunteer_plan`。
- 稳妥录取型方案。
- 就业优先型方案。
- 学校平台型方案。
- 可选的专业优先型、城市优先型、考研提升型、考公考编型、行业路径型。
- 每套方案的冲稳保结构和整体风险。

职责边界：

- 只使用通过硬过滤且风险已分层的候选。
- 不直接创造不存在的招生单元。
- 不把专业组内有绝对排斥专业的志愿作为保底。
- 不在缺少官方招生计划时生成最终志愿顺序。

必须读取的共享资源：

- `shared/schemas/volunteer_plan.schema.json`
- `shared/config/plan_generation_rules.yaml`
- `shared/config/strategy_weights.yaml`
- `shared/references/plan_generation_methodology.md`

### 4.16 gaokao-explanation-builder

定位：解释生成 Skill。

触发场景：

- 需要解释为什么推荐某志愿。
- 需要解释为什么排除某志愿。
- 需要解释为什么放在冲、稳、保某一层。
- 需要生成家长可读说明。

输入：

- `volunteer_plan`。
- 风险评估。
- 综合评分。
- source_id。
- 候选排除清单。

输出：

- 单个志愿解释。
- 排除原因解释。
- 方案差异解释。
- 风险提示文本。
- 人工复核事项文本。

职责边界：

- 负责把结构化判断转为可读解释。
- 不修改风险等级。
- 不新增无来源结论。
- 不使用过度承诺表达。

必须读取的共享资源：

- `shared/references/explanation_templates.md`
- `shared/config/report_sections.yaml`
- `shared/references/safety_rules.md`

### 4.17 gaokao-final-reviewer

定位：最终质量审查 Skill。

触发场景：

- 输出完整方案或最终报告前。
- 用户要求检查方案是否有硬伤。
- 需要防止旧数据、无来源、硬性条件错误、过度承诺。

输入：

- `candidate_profile`。
- `province_rule`。
- `volunteer_plan`。
- `risk_assessment`。
- `source_documents`。
- 报告草稿。

输出：

- 通过/不通过。
- 硬错误清单。
- 高风险问题清单。
- 数据缺口清单。
- 必须人工复核事项。
- 修正建议。

职责边界：

- 最终审查有否决权。
- 不能替 `plan-generator` 重新排方案，除非输出修正建议。
- 不能放过缺少官方计划、章程、选科核验的低风险结论。

必须读取的共享资源：

- `shared/references/final_review_checklist.md`
- `shared/config/final_review_rules.yaml`
- `shared/references/safety_rules.md`

必查项目：

- 当年招生计划。
- 招生章程。
- 选科要求。
- 体检限制。
- 单科和外语语种。
- 学费和校区。
- 专业组内全部专业。
- 调剂范围。
- 是否有绝对排斥专业。
- 是否使用至少三年位次。
- 是否区分学校线、专业组线、专业线。
- 是否考虑计划变化和专业组变化。
- 是否存在过度承诺。
- 是否有人工复核清单。

### 4.18 gaokao-report-writer

定位：报告生成 Skill。

触发场景：

- 需要生成最终分析报告。
- 需要输出咨询师内部版或家长可读版。
- 需要生成志愿表、风险表、复核清单。

输入：

- FinalReviewer 通过后的报告输入包。
- 方案、解释、风险、来源、复核清单。
- 报告类型。

输出：

- Markdown 报告。
- 志愿表。
- 风险提示。
- 正式填报前人工复核清单。
- 可选 Word 导出输入材料。

职责边界：

- 只做报告结构和表达。
- 不修改决策结果。
- 不删除风险提示。
- 不弱化人工复核声明。

必须读取的共享资源：

- `shared/report_templates/consultant_report.md`
- `shared/report_templates/family_readable_report.md`
- `shared/report_templates/volunteer_table.md`
- `shared/report_templates/review_checklist.md`
- `shared/references/safety_rules.md`

## 5. 完整个案调用链

完整个案流程：

```text
gaokao-master-controller
→ gaokao-candidate-profiler
→ gaokao-province-rules
→ gaokao-source-governance
→ gaokao-major-exit
→ gaokao-major-confusion-guard
→ gaokao-city-industry
→ gaokao-university-profile
→ gaokao-career-path
→ gaokao-admission-unit
→ gaokao-hard-filter
→ gaokao-risk-ranker
→ gaokao-fit-scorer
→ gaokao-plan-generator
→ gaokao-explanation-builder
→ gaokao-final-reviewer
→ gaokao-report-writer
```

不是每次都全部触发。单项任务只触发相关 Skill：

- 问专业：`gaokao-major-exit` + 必要时 `gaokao-major-confusion-guard`。
- 问学校：`gaokao-university-profile`。
- 问城市：`gaokao-city-industry`。
- 问省份规则：`gaokao-province-rules`。
- 查资料能否使用：`gaokao-source-governance`。
- 检查方案硬伤：`gaokao-final-reviewer`。
- 生成完整报告：主控串联全流程。

## 6. 共享资源目录

共享资源不放进某一个 Skill，放在插件根目录。

```text
shared/
├── config/
├── schemas/
├── references/
├── report_templates/
└── prompts/
```

### 6.1 shared/config

```text
shared/config/
├── source_priority.yaml
├── strategy_weights.yaml
├── tag_dictionary.yaml
├── hard_filter_rules.yaml
├── risk_rules.yaml
├── plan_generation_rules.yaml
├── final_review_rules.yaml
├── report_sections.yaml
└── province_adapters/
    ├── template.yaml
    ├── yunnan.yaml
    ├── sichuan.yaml
    ├── chongqing.yaml
    ├── guizhou.yaml
    ├── guangdong.yaml
    ├── zhejiang.yaml
    └── shandong.yaml
```

用途：

- `source_priority.yaml`：资料来源等级和使用规则。
- `strategy_weights.yaml`：多策略评分权重。
- `tag_dictionary.yaml`：专业、学校、城市、风险、考生画像标签。
- `hard_filter_rules.yaml`：硬过滤规则。
- `risk_rules.yaml`：录取风险和调剂风险规则。
- `plan_generation_rules.yaml`：多方案生成和冲稳保比例规则。
- `final_review_rules.yaml`：最终复核规则。
- `report_sections.yaml`：报告章节结构。
- `province_adapters/`：各省份规则适配器。

### 6.2 shared/schemas

```text
shared/schemas/
├── workflow_state.schema.json
├── source_document.schema.json
├── candidate_profile.schema.json
├── strategy_profile.schema.json
├── province_rule.schema.json
├── major_exit_profile.schema.json
├── university_profile.schema.json
├── city_profile.schema.json
├── career_path.schema.json
├── admission_unit.schema.json
├── hard_filter_result.schema.json
├── risk_assessment.schema.json
├── fit_score.schema.json
├── volunteer_plan.schema.json
└── final_review_result.schema.json
```

用途：

- 保证 Skill 之间的输入输出统一。
- 后续脚本和测试可直接校验。
- 避免各 Skill 自造字段。

### 6.3 shared/references

```text
shared/references/
├── master_workflow.md
├── safety_rules.md
├── source_governance.md
├── annual_data_build_guide.md
├── province_adapter_guide.md
├── candidate_questionnaire.md
├── major_exit_methodology.md
├── major_confusion_guide.md
├── university_profile_methodology.md
├── city_industry_methodology.md
├── career_path_methodology.md
├── decision_unit.md
├── hard_filter_methodology.md
├── risk_methodology.md
├── fit_scorer_methodology.md
├── plan_generation_methodology.md
├── explanation_templates.md
└── final_review_checklist.md
```

用途：

- 放详细方法论，按需加载。
- 避免每个 `SKILL.md` 重复长段说明。
- 使 Skill body 保持轻量。

### 6.4 shared/report_templates

```text
shared/report_templates/
├── consultant_report.md
├── family_readable_report.md
├── volunteer_table.md
├── excluded_units_table.md
├── risk_summary.md
└── review_checklist.md
```

用途：

- 咨询师内部报告：保留更多判断依据、数据缺口和复核事项。
- 家长可读报告：更重解释和取舍，保留风险提示，不输出过度承诺。
- 志愿表：结构化列出顺序、学校、招生单元、专业组、风险、理由、来源。

## 7. 数据目录规划

```text
data_raw/
├── official_moe/
├── provincial_exam_authorities/
├── sunshine_gaokao/
├── university_admission_sites/
├── employment_reports/
├── city_industry_reports/
└── recruitment_catalogs/

data_processed/
├── universities.parquet
├── majors.parquet
├── cities.parquet
├── major_exit_profiles.parquet
├── university_profiles.parquet
├── city_industry_profiles.parquet
├── career_paths.parquet
├── province_rules.parquet
├── admission_units.parquet
├── historical_admission_records.parquet
└── risk_features.parquet

source_documents/
├── raw_files/
├── parsed_text/
├── chunks/
└── source_index.parquet
```

规则：

- 原文必须保存。
- 结构化数据必须能回溯 `source_id`。
- 招生计划、招生章程、一分一段表、投档线、专业录取线属于年度必须更新数据。
- 专业目录、高校主表、学校基础标签、城市基础画像可年度复用，但来源仍需记录。

## 8. 插件完整目录结构

```text
gaokao-volunteer-advisor/
├── .codex-plugin/
│   └── plugin.json
├── skills/
│   ├── gaokao-master-controller/
│   │   ├── SKILL.md
│   │   └── agents/openai.yaml
│   ├── gaokao-source-governance/
│   ├── gaokao-annual-data-builder/
│   ├── gaokao-province-rules/
│   ├── gaokao-candidate-profiler/
│   ├── gaokao-major-exit/
│   ├── gaokao-major-confusion-guard/
│   ├── gaokao-university-profile/
│   ├── gaokao-city-industry/
│   ├── gaokao-career-path/
│   ├── gaokao-admission-unit/
│   ├── gaokao-hard-filter/
│   ├── gaokao-risk-ranker/
│   ├── gaokao-fit-scorer/
│   ├── gaokao-plan-generator/
│   ├── gaokao-explanation-builder/
│   ├── gaokao-final-reviewer/
│   └── gaokao-report-writer/
├── shared/
│   ├── config/
│   ├── schemas/
│   ├── references/
│   ├── report_templates/
│   └── prompts/
├── data_raw/
├── data_processed/
├── source_documents/
├── decision_engine/
│   ├── candidate_profiler.py
│   ├── source_governance.py
│   ├── province_rules.py
│   ├── admission_unit_matcher.py
│   ├── hard_filter.py
│   ├── risk_ranker.py
│   ├── fit_scorer.py
│   ├── plan_generator.py
│   ├── final_reviewer.py
│   └── report_writer.py
├── crawlers/
├── parsers/
├── enrichers/
├── evaluations/
│   ├── sample_cases/
│   ├── hallucination_checks.md
│   ├── hard_filter_cases.md
│   ├── risk_ranking_cases.md
│   └── final_review_cases.md
└── docs/
```

## 9. Skill 命名和触发边界

所有 Skill 名称使用小写英文和连字符，符合 Skill Creator 命名规则。

每个 `SKILL.md` frontmatter 只保留：

```yaml
---
name: gaokao-example
description: ...
---
```

description 必须写清：

- Skill 做什么。
- 什么场景触发。
- 不做什么。
- 与其他 Skill 的边界。

不要在 body 中写“什么时候使用本 Skill”作为唯一触发依据，因为 body 只有触发后才会加载。

## 10. 每个 Skill 的资源策略

每个 Skill 应有：

```text
SKILL.md
agents/openai.yaml
references/   可选，只放该 Skill 独有补充
scripts/      可选，只放该 Skill 独有脚本
```

共用内容不复制到各 Skill：

- 不复制 `tag_dictionary.yaml`。
- 不复制 `hard_filter_rules.yaml`。
- 不复制 `risk_rules.yaml`。
- 不复制 schemas。
- 不复制报告模板。

Skill 中只写“需要时读取哪个 shared 文件”。这样后续修改规则时，不需要同步改 18 个 Skill。

## 11. 完整开发顺序

这里的开发顺序不是缩减架构，而是完整插件的施工顺序。

第一阶段：插件骨架和 18 个 Skill 骨架

- 创建 `.codex-plugin/plugin.json`。
- 创建 18 个 Skill 目录。
- 为每个 Skill 生成 `SKILL.md` 和 `agents/openai.yaml`。
- 创建 shared/config、shared/schemas、shared/references、shared/report_templates。

第二阶段：共享协议文件

- 写 `source_priority.yaml`。
- 写 `tag_dictionary.yaml`。
- 写 `hard_filter_rules.yaml`。
- 写 `risk_rules.yaml`。
- 写 `strategy_weights.yaml`。
- 写 `plan_generation_rules.yaml`。
- 写 `final_review_rules.yaml`。
- 写全部 schema 初版。

第三阶段：资料与方法论 references

- 写 `source_governance.md`。
- 写 `candidate_questionnaire.md`。
- 写 `major_exit_methodology.md`。
- 写 `major_confusion_guide.md`。
- 写 `university_profile_methodology.md`。
- 写 `city_industry_methodology.md`。
- 写 `career_path_methodology.md`。
- 写 `risk_methodology.md`。
- 写 `final_review_checklist.md`。

第四阶段：主控和单项 Skill 正文

- 写 `gaokao-master-controller/SKILL.md`。
- 写各子 Skill 的 `SKILL.md`。
- 每个 Skill 只保留流程、输入输出、边界、共享资源读取规则。

第五阶段：测试样例

- 高分学校平台型。
- 普通家庭就业优先型。
- 压线稳妥录取型。
- 考公考编型。
- 技术就业型。
- 医学目标型。
- 电网目标型。
- 专业执念型。
- 不能接受调剂型。
- 预算有限型。
- 专业组含绝对排斥专业型。
- 只有学校线无专业线型。
- 招生章程缺失型。
- 第三方数据冲突型。

第六阶段：规则脚本

- 实现 schema 校验。
- 实现 hard filter。
- 实现 risk ranker。
- 实现 final reviewer。
- 实现报告装配。

第七阶段：接入真实资料

- 先按完整数据结构建设，不临时改字段。
- 可以先选一个省进行数据填充，但插件结构保持全国可扩展。

## 12. 完整方案输出链路

最终输出报告之前，必须经过：

```text
CandidateProfiler
→ ProvinceRules
→ SourceGovernance
→ AdmissionUnit
→ HardFilter
→ RiskRanker
→ PlanGenerator
→ ExplanationBuilder
→ FinalReviewer
→ ReportWriter
```

其中 `FinalReviewer` 不通过时，不得输出“最终志愿方案”，只能输出：

- 当前方案草稿。
- 不通过原因。
- 缺失资料。
- 需要人工核对事项。
- 修正建议。

## 13. 当前规划相对上一版的修正

本规划明确修正以下问题：

- 不以 MVP 缩减 Skill 数量。
- 不把专业出口、学校画像、城市产业合并到 plan generator。
- 不把所有内容塞进一个主 Skill。
- 不把省份拆成多个 Skill，而是做省份适配器。
- 不把资料库当 Skill，而是作为共享数据和 config/reference。
- 不让报告生成器承担决策职责。
- 不让主控 Skill 承担专业、学校、城市、风险判断。

## 14. 下一步执行项

下一步应进入插件落地：

1. 创建 `gaokao-volunteer-advisor` 插件骨架。
2. 创建 18 个 Skill 骨架。
3. 创建 shared 目录和所有空资源文件。
4. 先写 `shared/schemas` 和 `shared/config`。
5. 再写每个 Skill 的 `SKILL.md`。
6. 最后运行 Skill 和插件校验。

这一步需要确认插件创建位置：

- 当前项目目录：`C:\Users\monae\Desktop\高考志愿填报\gaokao-volunteer-advisor`
- 或个人插件目录：`C:\Users\monae\plugins\gaokao-volunteer-advisor`

如果目标是最终安装到 Codex 插件市场，本地开发建议放在个人插件目录；如果目标是先在项目中可控开发，建议先放在当前项目目录。
