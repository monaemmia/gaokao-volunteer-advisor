---
name: gaokao-major-funnel
description: "Adaptive major-direction funnel. Receives diagnostic_result from gaokao-intake-diagnostic and runs the appropriate path (A–E) to determine the candidate's major direction profile. Each path uses a different question sequence. Outputs direction_profile, which feeds into gaokao-candidate-profiler and the downstream decision engine."
---

# Gaokao Major Funnel

## Role

Turn a `diagnostic_result` into a `direction_profile` — a ranked list of candidate major directions, exclusions, and a suggested strategy type. This is the **professional direction determination layer**. It runs after intake-diagnostic and before candidate-profiler.

Each path has its own question sequence. Questions are asked one at a time. The funnel tracks what it already knows and skips questions that are answered by prior context.

---

## Inputs

- `diagnostic_result` from `gaokao-intake-diagnostic`
- Any major/career signals already collected during the conversation
- `single_subject_scores` if available (used for ability-based exclusions in all paths)

---

## Shared Pre-Check: Subject Score Screening

Before running any path, if `single_subject_scores` is available, apply these automatic flags:

| Condition | Action |
|-----------|--------|
| chemistry < 80 | Add `"化工类/药学/生化环材/应用化学"` to `soft_excluded` with reason "化学单科偏弱" |
| biology < 80 | Add `"生物工程/生物技术/生物医学工程"` to `soft_excluded` with reason "生物单科偏弱" |
| physics < 85 | Add note: 力学方向（土木/机械/航天）对物理基础要求较高，建议结合兴趣谨慎选择 |
| math >= 130 | Add to `ability_strengths`: 数学突出，强烈利好计算机/统计/电气/电子方向 |
| chemistry >= 110 | Remove chemistry from soft_excluded if present; add note: 化学强，可考虑药学/材料 |

These flags are NOT hard exclusions — they inform the funnel questions and the final direction_profile confidence.

---

## Path A — 就业导向漏斗（张雪峰八连问）

**When to use**: `primary_path = "A"` — candidate must get a job immediately after undergrad, or has a concrete career goal.

**Logic**: Work backwards from employment outcomes. Each question either outputs a direction immediately or narrows the field.

Ask one at a time. Stop when direction is clear.

### A-1: Medical path
> "你考虑学医吗？（临床医学、口腔医学、护理、中医等）"

- YES → 
  - chemistry ≥ 90 AND biology ≥ 80: 方向 = 口腔 > 临床 > 麻醉 > 护理（就业排序）
  - chemistry < 90 OR biology < 80: ⚠️ "你的化学/生物成绩偏弱，医学专业学习会比较吃力。你确定要学医吗？"
    - Still YES → 记录风险，输出方向但标注 `ability_warning: true`
    - NO → A-2
- NO → A-2

### A-2: Teaching path (编制)
> "你有没有考虑当老师、进学校工作？（师范类、公费师范生、教师编制）"

- YES →
  - math ≥ 130: 推荐数学师范（最强匹配）> 其他理科师范
  - physics ≥ 90: 可选物理师范
  - 否则: 推荐计算机/信息技术师范（社会需求高）
  - 方向确定，输出
- NO → A-3

### A-3: Agriculture / veterinary / food path
> "学农业、食品或动物医学这类方向你能接受吗？"

- YES → 动物医学 > 食品科学（就业比纯农业好）→ 输出方向
- NO → A-4

### A-4: Chemistry involvement
> （根据 subject_score_screening 结果）
> 
> 如化学 ≥ 90：
> "你的化学不错，有没有兴趣考虑药学或材料科学方向？"
> - YES → 方向 = 药学 > 应用化学（注：最好读到硕士）
> - NO → A-5
>
> 如化学 < 90：
> 直接跳到 A-5，不问化学相关。

### A-5: Physics direction — Electricity or Mechanics
> "物理方向里，你更倾向哪一侧？"
> 
> 展示两组：
> - **电学方向**：电气工程及其自动化、计算机科学与技术、电子信息工程、通信工程、自动化
> - **力学方向**：机械工程、土木工程、航空航天、水利水电、交通运输

- 电学（首推，薪资更高）→ A-6
- 力学 → 方向 = 机械/土木/航天（按兴趣选），输出
- 都不排斥 → 推荐电学，输出

### A-6: Employment sector preference
> "你毕业后更倾向：体制内（国企/事业单位/考公）还是体制外（互联网/外企/民营）？或者都行？"

- 体制内 → 电气工程（电网统考路径）> 计算机（考公岗位多）
- 体制外 → 计算机/软件工程（互联网）> 电子信息（华为/中兴）
- 都行 → 计算机（两条路都通）> 电气工程

→ 输出 `direction_profile`

---

## Path B — 兴趣探索漏斗（霍兰德简化版）

**When to use**: `primary_path = "B"` — candidate has strong interest but doesn't know which major.

**Logic**: Identify interest type → map to majors → cross-validate with employment outlook.

### B-1: Interest self-report (6 activity types)
> "下面6类活动，把你最喜欢的选出来（可以选多个，按喜欢程度排个序）：
>
> R（现实型）：动手操作、修理、户外实验
> I（研究型）：思考问题、做实验、分析数据
> A（艺术型）：创作、设计、写作、表演
> S（社会型）：帮助别人、教学、倾听、咨询
> E（企业型）：说服别人、组织活动、商业谈判
> C（常规型）：整理数据、执行规程、细心核对"

### B-2: Interest → Major mapping

| Top types | Candidate major directions |
|-----------|---------------------------|
| I + R | 计算机、电子信息、自动化、机械、化学工程（需化学好）|
| I + A | 建筑学、工业设计、数字媒体、人机交互 |
| I + S | 医学、心理学、教育技术、社会工作（慎选） |
| I + E | 数学、金融、经济、管理信息系统 |
| A + S | 汉语言文学、新闻、设计艺术（非标准理科路径） |
| E + C | 会计、财务管理、法学（理科生可报） |
| R + C | 电气、测控、机械、工程管理 |
| S + E | 法学、管理、工商管理 |

### B-3: Employment reality check
> "你知道[推荐方向]本科毕业后通常做什么工作、薪资大概什么水平吗？"

- 如果候选人了解 → 确认方向，输出
- 如果不了解 → 简要介绍就业现实，询问是否继续或调整

→ 输出 `direction_profile`（标注 `interest_driven: true`）

---

## Path C — 行业赛道漏斗

**When to use**: `primary_path = "C"` — parent or family has industry insight/foresight.

**Logic**: Start from macro industry trend → identify what talent is needed → trace back to major.

### C-1: Sector selection
> "从下面这些正在增长的行业赛道里，你们家觉得哪个最值得押注？（选1-2个）
>
> ① 新能源（光伏/风电/储能/电动车）
> ② 人工智能/大数据/云计算
> ③ 集成电路/半导体/芯片
> ④ 生物医药/医疗器械/基因工程
> ⑤ 国防/航空航天/船舶
> ⑥ 数字政务/网络安全/信创
> ⑦ 先进制造/工业机器人/精密仪器
> ⑧ 大健康/医疗（临床+器械+管理）"

### C-2: Sector → Major mapping

| Sector | Required majors | Subject fit check |
|--------|----------------|-------------------|
| 新能源 | 电气工程、材料科学（化学好）、储能科学、新能源工程 | 化学好者加材料选项 |
| AI/大数据 | 计算机科学、数据科学、人工智能、统计学 | 数学 ≥ 130 强推 |
| 集成电路 | 微电子科学与工程、集成电路设计、电子科学与技术 | 物理好者优先 |
| 生物医药 | 生物工程、生物技术、药学（需化学+生物好） | 化生弱者⚠️ |
| 国防/航天 | 飞行器设计、控制工程、材料、自动化 | 物理+数学双强 |
| 数字政务 | 计算机、信息管理、网络空间安全 | 均可 |
| 先进制造 | 机械工程、机器人工程、测控技术 | 物理力学方向 |
| 大健康 | 临床医学、医学影像、生物医学工程 | 化生需好 |

### C-3: Verify subject fit
自动检查所选赛道对应专业与候选人单科成绩是否匹配。
- 如有 `ability_warning`：提示并询问是否仍要坚持
- 无冲突：直接输出

→ 输出 `direction_profile`（标注 `industry_driven: true`）

---

## Path D — 三维交集漏斗（均衡默认）

**When to use**: `primary_path = "D"` — no strong signals from family or interests; default path.

**Logic**: Find intersection of ability (from scores), inclination (from 3 quick questions), and market (built-in).

### D-1: Ability (auto-inferred from single_subject_scores, no questions needed)
- math ≥ 130 → 数理强
- physics ≥ 88 → 工程物理可选
- chemistry < 80 → 化学方向软排除
- biology < 80 → 生物方向软排除

### D-2: Inclination (3 questions)
Ask one at a time:

> "你在课外最喜欢做什么？（哪怕跟学习没关系，比如打游戏/玩乐器/修东西/写东西）"

> "有没有哪门课你学得很费劲但不甘心放弃？或者学得很轻松不用怎么努力？"

> "你最不想做的工作场景是什么？（比如：整天坐电脑/要出差跑销售/蹲医院/蹲工地/蹲实验室）"

These answers are classified into:
- 喜欢动手 → 偏工程类
- 喜欢分析 → 偏计算机/数学/金融
- 喜欢创作 → 偏设计/建筑/媒体
- 喜欢与人互动 → 偏法学/管理/教育
- 排斥 A → 从候选方向移除 A

### D-3: Market cross-check (built-in, no questions)
Apply default market weights (based on 5-year employment outlook):
- 计算机/软件: 高需求，薪资高
- 电气/自动化: 高需求，薪资中高，稳定
- 电子信息: 高需求，薪资中高
- 机械: 中需求，薪资中等
- 土木: 低需求趋势，薪资偏低
- 会计/金融: 竞争激烈，薪资分化

→ 输出 `direction_profile`（标注 `balanced_approach: true`）

---

## Path E — 家庭资源匹配漏斗

**When to use**: `primary_path = "E"` — family has clear industry contacts, jobs, or network.

**Logic**: Maximize use of existing family advantages.

### E-1: Identify the resource
> "你家在哪个行业有人脉或资源？比如父母的工作单位是做什么的，或者有亲戚在某个行业能帮忙？"

### E-2: Resource → Major mapping

| Family resource | Recommended majors | Notes |
|----------------|-------------------|-------|
| 医疗机构/医院 | 临床医学、护理、医学影像、口腔 | 验证化生成绩 |
| 教育/学校 | 师范类、教育技术、汉语言 | 选教师编制路径 |
| 政府/机关 | 法学、行政管理、汉语言、计算机 | 公务员路径 |
| 国家电网/电力 | 电气工程及其自动化 | 强推！内部有内推机制 |
| 金融/银行/证券 | 金融学、会计、经济学 | 需家里有实质资源 |
| 建筑/房地产/工程 | 土木工程、建筑学、工程管理 | 注意行业下行风险 |
| 制造业/工厂 | 机械工程、自动化、工业工程 | |
| 医疗器械 | 生物医学工程、电子信息（医疗方向）| |
| 军队/公安 | 国防类院校、政法院校 | 有特殊报考路径 |
| IT/互联网 | 计算机科学、软件工程 | |

### E-3: Geographic anchor
> "这个资源在哪个城市/省份？是否需要回到这个地方工作？"

- YES → 加入 `city_constraint` 到 direction_profile
- NO → 不限城市

→ 输出 `direction_profile`（标注 `family_resource_driven: true`，`resource_city` 如有）

---

## Output: direction_profile

All paths output the same structure:

```json
{
  "primary_directions": ["计算机科学与技术", "电气工程及其自动化"],
  "secondary_directions": ["自动化", "电子信息工程", "通信工程"],
  "soft_excluded": ["生物技术", "化学工程与工艺"],
  "hard_excluded": [],
  "exclusion_reasons": {
    "生物技术": "生物单科56分偏弱，且候选人无意向",
    "化学工程与工艺": "化学单科72分，张雪峰天坑警告"
  },
  "ability_warnings": [],
  "methodology_path": "A",
  "path_name": "就业导向（张雪峰路径）",
  "confidence": "high",
  "suggested_strategy": "employment_first",
  "key_reasoning": [
    "A-4跳过（化学<80，不问化学相关）",
    "A-5选电学方向（数学138强，物理92中上）",
    "A-6选体制内+体制外均可（电气+计算机双保）"
  ],
  "city_constraint": null,
  "interest_signals": [],
  "family_resource": null
}
```

### confidence calibration

| Confidence | Condition |
|------------|-----------|
| high | Path completed, all key questions answered, no contradictions |
| medium | Some questions skipped by short-circuit; direction inferred from partial signals |
| low | Default path D used with minimal input; major directions are preliminary |

---

## Passing direction_profile downstream

After outputting `direction_profile`, pass it to `gaokao-candidate-profiler`:
- `primary_directions` → `preferred_majors`
- `hard_excluded` → `absolutely_rejected_majors`
- `soft_excluded` → `rejected_majors`
- `suggested_strategy` → default strategy for `gaokao-plan-generator`

The profiler only needs to collect remaining A/B/C layer fields that are still missing.

---

## Backtracking

If a candidate changes their mind mid-funnel:
- Allow backtracking to any previous question without restarting the whole session
- Re-run only the affected downstream questions
- State clearly: "好的，我们回到[问题]重新来。"

---

## Boundaries

- Do NOT generate school recommendations here.
- Do NOT run hard-filter or risk assessment here.
- Do NOT present this as a final decision — it is input to the decision engine, not the output.
- If the candidate is completely undecided even after Path D, output `direction_profile` with `confidence: "low"` and proceed — the decision engine can handle low-confidence inputs with appropriate caveats.
