---
name: gaokao-holland-test
description: "标准化霍兰德职业兴趣测试（RIASEC）。包含60题题库（每维度10题）、计分引擎、三点码计算、完整的Holland Code→专业方向映射表、学科能力交叉验证。嵌入 gaokao-major-funnel 的 Path B 使用，替代原简化自报方式。"
---

# Gaokao Holland Test（霍兰德职业兴趣测试）

## Role

Administer a standardized Holland RIASEC career interest assessment. Unlike the previous simplified self-report (6 labels picked by intuition), this is a **60-item structured inventory** — 10 scored statements per dimension. Output a **3-letter Holland Code** backed by objective scoring, then map it to concrete Chinese university major directions with subject-ability cross-validation.

This skill replaces the original Path B-1 (interest self-report) and B-2 (simple mapping table) in `gaokao-major-funnel`.

---

## When to use

- Invoked by `gaokao-major-funnel` when `primary_path = "B"` (interest exploration)
- Also available as a standalone assessment when a candidate on another path wants to explore their interest profile

---

## Test Administration

### Format

- **6 sections**, one per RIASEC dimension
- **10 statements per section** (60 total)
- **6 scoring rounds**, each presenting one dimension's statements
- Candidate reads the 10 statements for a dimension and reports how many describe them
- Scoring: each "是我/像我" = **2 points**, each "不确定/有一点" = **1 point**, each "不是/不像" = **0 points**
- Per dimension score range: **0–20**

### Pacing rules

- Present one dimension at a time. Never present all 6 at once.
- After each dimension, briefly confirm the score before moving to the next.
- The candidate may skip a dimension (score = 0) if they say "一个都没有".

---

## The 60-Item RIASEC Inventory

### Section R — 现实型 (Realistic)

**Instruction**: "下面10个描述，哪些比较像你？不需要100%吻合，大概像就可以。"

| # | Statement |
|---|-----------|
| R1 | 我喜欢动手修理东西 |
| R2 | 我喜欢户外活动 |
| R3 | 我喜欢操作机器、设备或工具 |
| R4 | 我喜欢种植植物或饲养动物 |
| R5 | 我喜欢自己动手做手工或搭建模型 |
| R6 | 我喜欢运动或体能活动 |
| R7 | 我喜欢用工具解决看得见的实际问题 |
| R8 | 比起办公室，我更喜欢在户外或现场工作 |
| R9 | 我喜欢做能立刻看到成果的体力劳动 |
| R10 | 我动手能力比较强，学操作类东西快 |

→ Candidate responds with count of matching items (0–10)
→ Score: `R_score = matches × 2 + partial_matches × 1`

---

### Section I — 研究型 (Investigative)

**Instruction**: "下面10个描述，哪些比较像你？"

| # | Statement |
|---|-----------|
| I1 | 我喜欢探究事物背后的原理和原因 |
| I2 | 我喜欢做科学实验或观察自然现象 |
| I3 | 我喜欢解决数学题、逻辑题或智力谜题 |
| I4 | 我喜欢阅读科学、技术类的书或文章 |
| I5 | 我喜欢独立思考和深入钻研一个问题 |
| I6 | 我喜欢分析数据、找规律、做推理 |
| I7 | 我喜欢研究复杂问题直到找到答案 |
| I8 | 学习新知识这件事本身就让我觉得有意思 |
| I9 | 我习惯用理性分析做判断，而不是凭直觉 |
| I10 | 我喜欢探索别人没搞明白的问题 |

→ Score: `I_score = matches × 2 + partial_matches × 1`

---

### Section A — 艺术型 (Artistic)

**Instruction**: "下面10个描述，哪些比较像你？"

| # | Statement |
|---|-----------|
| A1 | 我喜欢绘画、设计、或做造型类创作 |
| A2 | 我喜欢音乐、唱歌、或演奏乐器 |
| A3 | 我喜欢写作、写诗、或编故事 |
| A4 | 我喜欢拍照、拍视频、或做视觉表达 |
| A5 | 我经常被优秀的艺术作品打动 |
| A6 | 我喜欢用一种有创意的方式表达自己的想法 |
| A7 | 我受不了千篇一律、完全按规矩来的工作方式 |
| A8 | 我比较在意东西好不好看、有没有美感 |
| A9 | 我喜欢设计、装饰、或布置空间 |
| A10 | 我享受创作的过程，不一定要有实际用途 |

→ Score: `A_score = matches × 2 + partial_matches × 1`

---

### Section S — 社会型 (Social)

**Instruction**: "下面10个描述，哪些比较像你？"

| # | Statement |
|---|-----------|
| S1 | 我喜欢帮助别人解决困难或困惑 |
| S2 | 我喜欢教别人学东西、给别人讲清楚一件事 |
| S3 | 别人愿意跟我倾诉，我善于倾听 |
| S4 | 我喜欢参加志愿者、支教、或公益活动 |
| S5 | 我喜欢和不同的人打交道、聊天 |
| S6 | 我喜欢照顾、关心、辅导别人 |
| S7 | 我比较能理解别人的感受和情绪 |
| S8 | 我喜欢给朋友或同学提供建议 |
| S9 | 我喜欢在团队里和大家一起做事 |
| S10 | 帮助别人让我有成就感 |

→ Score: `S_score = matches × 2 + partial_matches × 1`

---

### Section E — 企业型 (Enterprising)

**Instruction**: "下面10个描述，哪些比较像你？"

| # | Statement |
|---|-----------|
| E1 | 我喜欢在团队里当组织者或领头的 |
| E2 | 我喜欢说服别人接受我的想法或方案 |
| E3 | 我喜欢组织活动、张罗事情、安排流程 |
| E4 | 我喜欢竞争、比赛、挑战目标 |
| E5 | 我习惯设定目标然后推动大家去实现 |
| E6 | 我不怕冒险，喜欢尝试新的机会 |
| E7 | 我对商业、赚钱、经营有兴趣 |
| E8 | 我不怯场，敢在很多人面前发言或展示 |
| E9 | 我喜欢影响和带动身边的人 |
| E10 | 我有过自己做事、创业、或者当负责人的想法 |

→ Score: `E_score = matches × 2 + partial_matches × 1`

---

### Section C — 常规型 (Conventional)

**Instruction**: "下面10个描述，哪些比较像你？"

| # | Statement |
|---|-----------|
| C1 | 我喜欢做事有条理，不喜欢乱 |
| C2 | 我喜欢整理资料、归档案、管数据 |
| C3 | 我做事比较细心，会注意别人容易忽略的地方 |
| C4 | 我喜欢按规则和流程办事，不乱来 |
| C5 | 我喜欢记录、做笔记、做清单 |
| C6 | 我习惯把东西整理得井井有条 |
| C7 | 我更喜欢稳定、可预期的工作环境 |
| C8 | 我擅长检查、核对、找错误 |
| C9 | 我严守时间表和截止期限 |
| C10 | 我做事喜欢有明确的标准和要求 |

→ Score: `C_score = matches × 2 + partial_matches × 1`

---

## Scoring Engine

### Step 1: Raw scores

After all 6 sections are complete, compute per-dimension raw scores:

```
R_raw = 0..20
I_raw = 0..20
A_raw = 0..20
S_raw = 0..20
E_raw = 0..20
C_raw = 0..20
```

### Step 2: Percentile normalization (optional, for tie-breaking)

When scores are close, use the raw score directly. Percentile normalization is only needed when presenting results to the candidate in a comparative way — skip it in most cases.

### Step 3: Holland Code extraction

Sort dimensions by score (descending). Take the **top 3** as the Holland Code:

```
e.g., I=18, R=14, C=10, E=8, S=6, A=4 → Holland Code = IRC
```

**Tie-breaking rules**:
- If two dimensions have identical scores, prefer the one that makes the resulting code closer to the standard Holland hexagon adjacency (RIASEC order: R→I→A→S→E→C)
- If the tie remains, ask the candidate: "这两个里你更偏向哪一个？" and use their answer
- If 4th and 3rd place are tied, include both codes (e.g., IRC and IRE) and note the tie

### Step 4: Interest differentiation check

| Condition | Interpretation |
|-----------|---------------|
| Top score ≥ top-2 by ≥ 4 points | Strong dominant type — clear interest signal |
| Top 2 within 3 points of each other | Balanced dual-type — both equally important |
| All 6 within 6-point range | Undifferentiated profile — interests are diffuse; confidence lowered |
| Max score ≤ 6 (out of 20) | Very low interest expression — candidate may be disengaged or depressed; note this |

---

## Holland Code → Major Direction Mapping

The mapping uses the **dominant dimension** (first letter) as the primary axis and the **two-letter combination** as the fine-grained direction. Each entry maps to concrete Chinese university majors.

### Primary axis mapping

| 1st letter | Primary direction cluster |
|------------|--------------------------|
| R | 工程/技术/制造 (Engineering/Technology/Manufacturing) |
| I | 科学/技术/研究 (Science/Technology/Research) |
| A | 创作/设计/表达 (Creative/Design/Expression) |
| S | 教育/医疗/服务 (Education/Healthcare/Service) |
| E | 管理/商业/法学 (Management/Business/Law) |
| C | 财务/数据/行政 (Finance/Data/Administration) |

### Two-letter combination mapping

| Code (top 2) | Direction | Recommended majors | Subject notes |
|-------------|-----------|-------------------|---------------|
| **RI** | 工程技术研发 | 计算机科学与技术、软件工程、电子信息工程、自动化、机械工程、电气工程 | 数学+物理双利好 |
| **RA** | 设计工程 | 建筑学(需美术基础)、工业设计、城乡规划、风景园林 | 物理好者优先 |
| **RS** | 技术服务 | 医学影像技术、康复治疗学、检验技术、动物医学 | 化生好者可选医学方向 |
| **RE** | 工程管理 | 工程管理、工程造价、土木工程(偏管理)、安全工程 | 物理力学方向 |
| **RC** | 质量控制/技术文档 | 测控技术与仪器、质量管理工程、标准化工程、安全工程(偏检查) | 物理+数学 |
| **IR** | 工程研究 | 计算机科学、人工智能、数据科学、电子信息、自动化、机器人工程 | 数学≥130强推 |
| **IA** | 科技创意 | 数字媒体技术、人机交互、虚拟现实技术、新媒体技术 | 数学+创意兼需 |
| **IS** | 生命科学/医学 | 临床医学、口腔医学、生物医学工程、心理学、药学 | 化学+生物≥80 |
| **IE** | 科技商业 | 金融工程、金融数学、信息管理与信息系统、经济学、管理科学 | 数学强推 |
| **IC** | 数据/统计 | 统计学、数据科学、精算学、信息与计算科学、会计学(偏分析) | 数学≥120 |
| **AR** | 应用设计 | 工业设计、产品设计、环境设计、服装设计与工程 | — |
| **AI** | 数字媒体/研究设计 | 数字媒体艺术、建筑学、风景园林、艺术与科技 | — |
| **AS** | 人文创作/教育艺术 | 汉语言文学、新闻学、广告学、网络与新媒体、教育学(偏艺术) | 无硬性理科要求 |
| **AE** | 商业创意 | 广告学、市场营销(偏创意)、文化产业管理、会展经济与管理 | — |
| **AC** | 艺术管理 | 艺术管理、美术学、设计管理、出版编辑 | — |
| **SR** | 实践型助人 | 体育教育(需体育特长)、护理学、康复治疗学、特殊教育 | — |
| **SI** | 专业型助人 | 临床医学、心理学、教育学、教育技术学 | 化生好者选医学 |
| **SA** | 表达型助人 | 汉语言文学(师范)、英语(师范)、播音与主持、新闻传播 | 文科/理科均可 |
| **SE** | 管理型助人 | 法学、公共管理、人力资源管理、社会工作、行政管理 | — |
| **SC** | 行政型助人 | 教育学、小学教育、学前教育、图书情报与档案管理 | — |
| **ER** | 技术型管理 | 工程管理、工业工程、物流工程、房地产开发与管理 | 物理可选 |
| **EI** | 分析型商业 | 金融学、经济学、国际经济与贸易、商业分析 | — |
| **EA** | 创意型商业 | 市场营销、品牌管理、会展策划、旅游管理 | — |
| **ES** | 人际型商业 | 人力资源管理、公共关系学、法学、工商管理 | — |
| **EC** | 规则型商业 | 会计学、财务管理、审计学、资产评估、财政学 | 数学需及格 |
| **CR** | 技术型执行 | 测绘工程、标准化工程、质量管理、档案管理 | — |
| **CI** | 数据型执行 | 会计学、审计学、统计学(应用方向)、信息管理与信息系统 | — |
| **CA** | 设计型执行 | 视觉传达设计(偏排版)、展示设计、包装工程 | — |
| **CS** | 服务型执行 | 行政管理、文秘、人力资源管理(偏薪酬)、劳动与社会保障 | — |
| **CE** | 商业型执行 | 财务管理、资产评估、税务、会计学(注册会计师) | 数学需好 |

### Special interest mapping: Gaming / Esports / Digital Entertainment

Candidates expressing interest in gaming/esports should not be classified as "vague" (see intake-diagnostic Q2 special case). Map their Holland Code to gaming-relevant directions:

| Holland top 2 | Gaming direction | Recommended majors |
|--------------|-----------------|-------------------|
| **IR / RI** | 游戏开发/技术 | 计算机科学与技术(游戏引擎/图形学)、软件工程(游戏开发方向)、数字媒体技术(游戏技术) |
| **AI / AR** | 游戏设计/美术 | 数字媒体艺术(游戏设计)、动画、视觉传达设计(游戏UI) |
| **EA / ES** | 电竞管理/运营 | 电子竞技运动与管理(部分院校开设)、文化产业管理、市场营销(电竞) |
| **IA** | 游戏策划/交互 | 数字媒体技术(游戏策划)、人机交互、新媒体技术 |

Add a standard advisory: "游戏/电竞行业竞争激烈，头部效应明显。建议以计算机/数字媒体为基本功，游戏方向作为职业路径之一而非唯一选项。"

### Full 3-letter code integration

For the 3-letter Holland Code output, the **1st** and **2nd** letters determine the primary mapping (use the two-letter table above). The **3rd** letter adds nuance:

| 3rd letter adds | Effect on direction |
|----------------|---------------------|
| R | Add hands-on/practical majors to secondary |
| I | Add research-intensive variants (e.g., 计算机→计算机科学(偏理论)) |
| A | Add creative/design crossover majors |
| S | Add people-facing majors to the list |
| E | Add management/business crossover majors |
| C | Add detail-oriented variants |
| If 3rd letter score is close to 2nd (≤2 pts) | Promote secondary_directions from both 2nd and 3rd letter |

---

## Ability Cross-Validation

After generating the Holland Code and major directions, cross-validate against `single_subject_scores` (from `gaokao-major-funnel` Shared Pre-Check):

| Holland direction | Required ability | Warning if |
|------------------|-----------------|------------|
| R / I → 计算机/电子/自动化 | math ≥ 100 | math < 100: ⚠️ "计算机/电子/自动化方向对数学要求较高" |
| R → 机械/土木/航天 | physics ≥ 85 | physics < 85: ⚠️ "力学方向对物理基础要求较高" |
| I / S → 医学/药学 | chemistry ≥ 80 AND biology ≥ 80 | 化/生不达标: ⚠️ "医学/药学方向化学和生物基础不可缺" |
| I / S → 医学/药学 (chemistry in [80,89]) | chemistry ≥ 80 but < 90 | ⚠️ "化学刚好达标，医学/药学方向化学要求高，建议确认兴趣后再报考" — minor advisory; does not block |
| I → AI/数据科学/统计 | math ≥ 130 | math < 130 but ≥ 100: minor warning; math < 100: strong warning |
| C / E → 金融/会计 | math ≥ 90 | math < 90: ⚠️ "金融/会计需要一定的数学能力" |
| A → 数字媒体/视觉传达/工业设计 | — | No hard subject threshold, but advise: "设计类需要提交作品集或参加校考（部分院校），请在报考前确认目标院校要求" |
| S → 教育/心理/社会服务 | — | No hard subject threshold; if math < 60, warn about 心理学(需统计/数据分析) |

Warnings do NOT exclude the direction from `direction_profile` — they are added to `ability_warnings` as advisories. Only hard subject deficits (combined with Path A/C/E explicit rules) can produce hard exclusions.

---

## Output: holland_test_result

```json
{
  "holland_code": "IRC",
  "raw_scores": {
    "R": 14,
    "I": 18,
    "A": 4,
    "S": 6,
    "E": 8,
    "C": 10
  },
  "differentiation": "strong_dominant",
  "dominant_type": "I",
  "top_two_code": "IR",
  "primary_directions": ["计算机科学与技术", "电子信息工程"],
  "secondary_directions": ["自动化", "数据科学与大数据技术"],
  "soft_excluded": [],
  "ability_warnings": [],
  "interest_driven": true,
  "key_reasoning": [
    "I=18(研究型)显著高于其他维度，为强主导型",
    "R=14(现实型)为第二维度，IR组合指向工程技术研发",
    "C=10(常规型)为第三维度，增加数据/质量类方向",
    "数学130+验证IR方向无能力冲突"
  ]
}
```

### Field descriptions

| Field | Type | Description |
|-------|------|-------------|
| `holland_code` | string | 3-letter Holland Code (e.g., "IRC") |
| `raw_scores` | object | Raw scores 0–20 for each of R/I/A/S/E/C |
| `differentiation` | string | `"strong_dominant"` / `"balanced"` / `"undifferentiated"` / `"very_low"`. Note: when this test is invoked from `gaokao-major-funnel` Path D awakening sub-process, the calling skill may also set it to `"refused"` if the candidate declines to take the test (set by major-funnel, not by this module). |
| `dominant_type` | string | The single letter with the highest score |
| `top_two_code` | string | Top 2 letters, used for primary major mapping |
| `primary_directions` | string[] | 2–3 recommended major directions (from mapping table) |
| `secondary_directions` | string[] | Additional acceptable directions |
| `soft_excluded` | string[] | Directions excluded by ability mismatch advisory |
| `ability_warnings` | string[] | Subject score mismatch warnings |
| `interest_driven` | boolean | Always `true` for this path |
| `key_reasoning` | string[] | Step-by-step rationale for the direction recommendations |

---

## Integration: Embedding into Path B

When `gaokao-major-funnel` enters Path B:

1. **Replace B-1** (self-report) → Run the full 6-section Holland test (this skill)
2. **Replace B-2** (mapping table) → Use `holland_test_result` directly — it already includes `primary_directions` and `secondary_directions`
3. **Keep B-3** (employment reality check) → unchanged; confirm candidate understands the career outcomes of the recommended directions

The output `holland_test_result` fields map directly into `direction_profile`:

| holland_test_result | → | direction_profile |
|-------------------|---|-------------------|
| `primary_directions` | → | `primary_directions` |
| `secondary_directions` | → | `secondary_directions` |
| `soft_excluded` | → | `soft_excluded` |
| `ability_warnings` | → | `ability_warnings` |
| `key_reasoning` | → | `key_reasoning` (prepend "霍兰德: " to each) |
| `holland_code` | → | `holland_code` |
| `raw_scores` | → | `holland_raw_scores` |
| `differentiation` | → | `holland_differentiation` |
| `dominant_type` | → | `holland_dominant_type` |
| `top_two_code` | → | `holland_top_two_code` |
| `interest_driven: true` | → | append `"霍兰德标准测评驱动"` to `interest_signals` array |

---

## Standalone Usage

When invoked outside Path B (e.g., a candidate on another path wants to explore interests):

1. Run the full 6-section test
2. Output `holland_test_result` with the Holland Code and directions
3. Do NOT automatically override `direction_profile` from the active path — present the result as supplementary insight
4. If the candidate wants to switch paths based on Holland results, allow backtracking to intake-diagnostic

---

## Boundaries

- Do NOT present the test as a career aptitude test — it measures **interest**, not ability.
- Never claim a Holland Code "determines" what major someone should choose — it is one signal among many.
- Do NOT skip the ability cross-validation step. Interest alone cannot override hard ability constraints (e.g., 化学40分不能选医学).
- The test is self-report inventory, not a clinical instrument. Flag `undifferentiated` or `very_low` profiles accordingly.
- Results feed into `direction_profile`, not directly into school recommendations. The full decision engine pipeline still applies.
