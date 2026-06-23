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

### Using diagnostic_result fields across all paths

| diagnostic_result field | How each path uses it |
|------------------------|----------------------|
| `primary_path` | Selects the funnel (A/B/C/D/E) |
| `city_preference` | **Path D**: hard constraint (only schools in/near the city). **Paths A/B/C/E**: soft constraint — prefer majors that match the city's dominant industries (e.g., 深圳→偏电子/互联网, 西安→偏航天/军工, 武汉→偏汽车/光电). Not a hard filter, but informs secondary directions. **Rationale for asymmetry**: Path D is the default/undecided path — city serves as the only concrete anchor for otherwise directionless candidates. Paths A/B/C/E already have strong directional signals (employment urgency, interest, industry insight, family resource) that override geographic preference. However, if a candidate on A/B/C/E explicitly says "必须留在XX市", treat city as a hard constraint regardless of path (add to `constraints_detected`). |
| `known_signals` | **Path A**: if `must_employ_immediately` is true, skip A-6 (sector preference is employment-constrained) or shorten its scope. **Path E**: if `family_resources` is set, start E-1 with the known resource instead of asking. **Path B**: if `strong_interest` has details, use them to contextualize the Holland test introduction. |
| `constraints_detected` | Pre-fills B-layer fields for `gaokao-candidate-profiler` without re-asking (e.g., `must_undergraduate_employment` → skip the employment-urgency question in the profiler) |
| `skip_funnel_questions` | Question IDs to skip; e.g., if the candidate already answered "不想学医", skip A-1 |
| `self_awareness_level` | **Path D only**: Determines whether to use standard D-3 questions or activate D-2alt awakening sub-process |

---

## Shared Pre-Check: Subject Score Screening

Before running any path, if `single_subject_scores` is available, apply these automatic flags:

| Condition | Action |
|-----------|--------|
| chemistry < 80 | Add `"化工类/药学/应用化学/材料类"` to `soft_excluded` with reason "化学单科偏弱" |
| biology < 80 | Add `"生物工程/生物技术/生物医学工程/农林类"` to `soft_excluded` with reason "生物单科偏弱" |
| physics < 85 | Add note: 力学方向（土木/机械/航天）对物理基础要求较高，建议结合兴趣谨慎选择 |
| math >= 130 | Add to `ability_strengths`: 数学突出，强烈利好计算机/统计/电气/电子方向 |
| chemistry >= 110 | Remove chemistry from soft_excluded if present; add note: 化学强，可考虑药学/材料 |

These flags are NOT hard exclusions — they inform the funnel questions and the final direction_profile confidence.

**When `single_subject_scores` is unavailable but `selected_subjects` exists** (e.g., 新高考 3+1+2 candidate selected 物理+化学+生物): Use selected subjects as a weak proxy:
- Selected 物理 → assume physics is at least moderate (~≥80 implied); treat as `physics >= 80` for D-1 purposes
- Selected 化学 → assume chemistry is at least moderate; skip chemistry-based exclusions in D-1
- Selected 生物 → assume biology is at least moderate; skip biology-based exclusions in D-1
- Mark `ability_source: "inferred_from_selected_subjects"` in direction_profile to indicate lower confidence than actual scores

**Physics threshold note**: Shared Pre-Check uses `< 85` (warning threshold — flag that力学方向 needs caution), while D-1 uses `>= 88` (affirmative threshold — student is clearly strong enough for engineering physics). The 3-point gap prevents borderline scores from being both warned and affirmed simultaneously. Scores in [85, 87] receive neither warning nor affirmation.

**Interest-ability conflict resolution**: When an interest/Holland signal points toward a direction that Shared Pre-Check has soft_excluded (e.g., Path B produces a chemistry-oriented direction but chemistry < 80), do NOT silently override the interest. Instead: (1) surface the conflict to the candidate, (2) ask if they want to persist, (3) if yes, keep the direction but add `ability_warning` to `direction_profile`.

This same resolution protocol applies to Holland test ability cross-validation warnings (see `gaokao-holland-test/SKILL.md` Ability Cross-Validation). Both systems — Shared Pre-Check soft_exclusions and Holland ability warnings — feed into the same `ability_warnings` array in `direction_profile`. When BOTH systems warn about the same direction (e.g., math < 80 AND Holland says CS needs math ≥ 100), mark it as `hard_excluded` rather than `soft_excluded`.

---

## Low-Score / 专科 Awareness

Before entering any path, if the candidate's province and score context suggests they may be near or below the 本科线 (undergraduate cutoff), set `score_near_cutoff: true` and add a pre-funnel advisory:

> "根据你的情况，除了本科志愿，我们也需要考虑专科（高职）方向作为备选。要不要同时帮你看看专科的热门方向？"

- YES → set `consider_vocational: true` in `direction_profile`; after the main path produces `primary_directions` / `secondary_directions`, also generate `vocational_directions` based on the same methodology
- "如果本科报不上就去专科" / "看情况" / "先报本科试试，不行再征集" → set `consider_vocational: true` + `can_accept_junior_college` is conditional;
  在 `direction_profile` 中标注 `junior_college_stance: "conditional"`;
  在后续 `plan_generator` 中对此类考生生成含专科 batch 的备选方案，但主方案仍优先本科
- NO → continue with 本科-only focus

### 专科 Direction Mapping (when `consider_vocational = true`)

Translate the 本科 directions into corresponding 专科 majors:

| 本科方向 | 对应专科方向 | 备注 |
|---------|-----------|------|
| 计算机/软件 | 计算机应用技术、软件技术、大数据技术 | 专科就业不输本科 |
| 电气工程 | 电力系统自动化技术、供用电技术 | 电网/电厂技术岗 |
| 机械/制造 | 机械制造与自动化、数控技术、工业机器人技术 | 制造业刚需 |
| 医学 | 护理、医学检验技术、医学影像技术、口腔医学技术 | 专科医学技术类就业好 |
| 会计/财务 | 大数据与会计、财务管理 | 企业刚需 |
| 师范/教育 | 学前教育、小学教育 | 幼师/小教需求稳定 |
| 药学 | 药学、药品生产技术 | 药企/药店 |
| 电子信息 | 电子信息工程技术、通信技术 | 电子厂/运营商 |
| 汉语言/法学 | 现代文秘、法律事务 | 考公/文职 |
| 土木/建筑 | 建筑工程技术、工程造价 | 施工/造价 |

Add `vocational_directions` field to `direction_profile` output when populated.

---

## Path A — 就业导向漏斗（张雪峰八连问）

**When to use**: `primary_path = "A"` — candidate must get a job immediately after undergrad, or has a concrete career goal.

**Logic**: Work backwards from employment outcomes. Each question either outputs a direction immediately or narrows the field.

**Score availability note**: All Path A questions that reference `single_subject_scores` for ability checks (A-1 medical, A-2 teaching, A-4 chemistry) fall back to the Shared Pre-Check `selected_subjects` proxy when scores are unavailable. When both scores AND selected_subjects are missing, the question's `single_subject_scores unavailable` branch applies (ask the candidate directly or skip as documented).

Ask one at a time. Stop when direction is clear.

### A-1: Medical path
> "你考虑学医吗？（临床医学、口腔医学、护理、中医等）"

**subject_category pre-check**: 临床医学/口腔医学 in China's gaokao system requires 理科 (or 新高考 with 物理+化学). If the candidate's `subject_category` is 文科:
- If they explicitly said "我想当医生" during intake: "医学专业（临床/口腔）在高考中基本只招理科生，文科生报不了。你考虑护理学或中医学吗？（部分院校中医招文科，护理学文理兼招）"
  - 愿意护理/中医 → 方向 = 护理学 > 中医学，记录 `subject_mismatch_resolved: "switched_to_wenke_medical"`
  - 都不愿意 → A-2
- If they did NOT mention medical (no implicit YES): skip A-1 entirely, go to A-2

**Skip/proxy rule**:
- If the candidate already stated a **non-medical** career goal during intake (e.g., "我想当老师", "我要进电网"), skip A-1 and go directly to A-2.
- If the candidate already stated a **medical** career goal ("我想当医生", "我想学医"), treat A-1 as implicitly YES — skip asking and proceed to the A-1 YES branch logic directly (but subject_category pre-check above still applies first).

- YES →
  - **chemistry ≥ 80 AND biology ≥ 80**: 方向 = 口腔 > 临床 > 麻醉 > 护理（就业排序）。注: 若考生明确说的是"医生"而非"牙医"，推荐排序改为 临床 > 口腔 > 麻醉 > 护理。
  - **chemistry < 80 OR biology < 80**: ⚠️ "你的化学/生物成绩偏弱（需要≥80），医学专业学习会比较吃力。你确定要学医吗？"
    - Still YES → 记录风险，输出方向但标注 `ability_warning: true`
    - NO → A-2
  - **single_subject_scores unavailable**: 提问 "你的化学和生物大概能考多少分？"
    - 自报 ≥80/≥80 → 按第一个分支处理
    - 自报偏低 → 按第二个分支处理
    - 不确定 → 记录 `ability_warning: "成绩未知，无法评估医学专业基础"`, 输出方向
- NO → A-2

### A-2: Teaching path (编制)
> "你有没有考虑当老师、进学校工作？（师范类、公费师范生、教师编制）"

- YES → clarify the type of teaching:
  > "你说的当老师，是哪一种？
  > ① 中小学教师（需要师范/公费师范/考编）——最稳
  > ② 大学老师（需要读博/科研路径）——周期最长
  > ③ 幼儿园/学前教育——需求大，稳定
  > ④ 职业教育/中职教师——对口专业+教师资格证
  > ⑤ 培训机构/教育科技——不一定要师范"

  - ① 中小学教师：
    - **理科 candidate**:
      - math ≥ 130: 推荐数学师范（最强匹配）> 其他理科师范
      - physics ≥ 90: 可选物理师范
      - single_subject_scores unavailable: 提问 "你哪一科成绩最好？" 按回答推荐对应师范方向；若回答含糊，推荐计算机/信息技术师范（社会需求高）
      - 否则: 推荐计算机/信息技术师范（社会需求高）
    - **文科 candidate**:
      - 优先推荐: 汉语言文学师范 > 历史师范 > 思政师范 > 英语师范
      - single_subject_scores unavailable: 提问 "你哪一科成绩最好？" 按回答推荐对应师范方向
      - 若回答含糊: 推荐汉语言文学师范（考编岗位最多，适用面最广）
  - ② 大学老师/科研 → 这不是师范路径。**理科**: 推荐对应的基础学科（数学/物理/化学/生物）并标注 "需要读到博士"。**文科**: 推荐历史/哲学/中文/法学等基础学科，标注"需要读到博士"。同时询问是否考虑中小学教师作为备选
  - ③ 学前教育 → 推荐学前教育/小学教育（师范），稳定就业，不需要高分数
  - ④ 职业教育 → 按想教的专业推荐对应专业+教育技术/职业技术教育，标注"需要研究生"（中职教师编制一般要求硕士）
  - ⑤ 培训机构/教育科技 → 推荐对应学科背景 + 教育技术，标注"不提供编制，靠市场需求"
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
>
> 如 single_subject_scores 不可用：
> 用 selected_subjects proxy：选了化学 → 假定化学 ≥ 80 但不确认 ≥ 90，直接跳到 A-5（保守处理）。
> 未选化学 → 同 < 90，跳到 A-5。
> 若 selected_subjects 也不可用：直接跳到 A-5，标注 `chemistry_score_missing: true`。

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

## Path B — 兴趣探索漏斗（霍兰德标准化测试）

**When to use**: `primary_path = "B"` — candidate has strong interest but doesn't know which major.

**Logic**: Administer standardized Holland RIASEC assessment → compute Holland Code → map to majors → cross-validate with subject scores and employment reality.

### B-1: Holland RIASEC Test (60-item inventory)

Invoke **`gaokao-holland-test`**. This replaces the previous simplified self-report with a structured 60-item inventory.

The test administers 6 sections (one per RIASEC dimension: R/I/A/S/E/C), each with 10 scored statements. Administration rules:
- Present one dimension at a time. Never present all 6 at once.
- Each section: candidate reads 10 statements and reports how many describe them.
- Score per dimension: each "是" = 2 points, each "不确定" = 1 point. Range 0–20.
- After all 6 sections, compute 3-letter Holland Code (top 3 dimensions by score).

Output: `holland_test_result` containing `holland_code`, `raw_scores`, `differentiation` level, `primary_directions`, `secondary_directions`, and `ability_warnings`.

See `skills/gaokao-holland-test/SKILL.md` for full item bank, scoring engine, and code-to-major mapping tables.

### B-2: Map Holland Code to direction_profile

`holland_test_result` already includes computed major directions. Map them directly into `direction_profile`:

| From holland_test_result | → direction_profile field |
|-------------------------|--------------------------|
| `primary_directions` | `primary_directions` |
| `secondary_directions` | `secondary_directions` |
| `soft_excluded` | `soft_excluded` |
| `ability_warnings` | `ability_warnings` |
| `key_reasoning` | `key_reasoning` (each prefixed with "霍兰德: ") |
| `holland_code` + `differentiation` | `interest_signals` |

Set `methodology_path = "B"`, `path_name = "兴趣探索（霍兰德标准化测试）"`, and `interest_driven: true`.

### B-3: Employment reality check
> "你知道[推荐方向]本科毕业后通常做什么工作、薪资大概什么水平吗？"

- 如果候选人了解 → 确认方向，输出
- 如果不了解 → 简要介绍就业现实，询问是否继续或调整

→ 输出 `direction_profile`（标注 `interest_driven: true`, `holland_code`）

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
- 如 `single_subject_scores` 可用: 自动检查所选赛道对应专业与单科成绩是否匹配
  - 有 `ability_warning`: 提示并询问是否仍要坚持
  - 无冲突: 直接输出
- 如 `single_subject_scores` 不可用: 提示 "我们还需要你的单科成绩来确认这个方向是否适合，后面会一起收集。" 跳过检查，不阻塞输出。成绩缺失不会导致方向被排除，但会在 `direction_profile` 中标注 `subject_fit_unverified: true`

→ 输出 `direction_profile`（标注 `industry_driven: true`）

---

## Path D — 三维交集漏斗（均衡默认）

**When to use**: `primary_path = "D"` — no strong signals from family or interests; default path.

**Logic**: Find intersection of ability (from scores), inclination (from questions — direct or indirect), and market (built-in).

---

### D-1: Ability (auto-inferred from single_subject_scores, no questions needed)
- math ≥ 130 → 数理强
- physics ≥ 88 → 工程物理可选
- chemistry < 80 → 化学方向软排除
- biology < 80 → 生物方向软排除

**Precedence rule — D-1 vs Shared Pre-Check**: D-1 ability inference runs within Path D context and may differ from Shared Pre-Check exclusions (which are path-independent). When both exist:
- Shared Pre-Check `soft_excluded` entries take precedence for the exclusion list (they are based on hard scores, not inference)
- D-1 affirmatives (e.g., math ≥ 130 → 数理强) are ADDITIVE — they provide positive direction signals, not exclusions
- If D-1 `selected_subjects` proxy infers a moderate ability (e.g., "selected 化学 → assume ≥ 80") and Shared Pre-Check has an actual chemistry score that contradicts (e.g., chemistry = 55), the actual score overrides the proxy
- Record the source of each ability signal: `"from_shared_pre_check"` or `"from_d1_inference"` or `"from_selected_subjects_proxy"`

**Fallback when single_subject_scores is unavailable**: If no subject scores exist, skip all D-1 checks and proceed with no ability signals. In Phase 5 synthesis, rely entirely on Phase 2-4 signals and D-4 market defaults.

**Three-tier default for Phase 5 Case B when ALL signals are absent**:

| Tier | Condition | primary_directions | secondary_directions |
|------|-----------|-------------------|---------------------|
| 1 | `subject_category = "理科"` or selected 物理 | 计算机科学与技术、电气工程及其自动化 | 自动化、电子信息工程 |
| 2 | `subject_category = "文科"` or selected 历史 | 会计学、法学、汉语言文学 | 行政管理、新闻传播学 |
| 3 | `subject_category` ALSO unknown | 会计学、计算机科学与技术、法学 | 汉语言文学、自动化、行政管理 |

Tier 3 defaults to the broadest cross-category majors — 会计学 (文理兼招, stable employment), 计算机 (highest demand, note that 文科 cannot enroll in pure CS but some schools offer 文理兼招 information-management variants), 法学 (文科 stronghold, 理科 also eligible). Label with `subject_category_missing: true` and `primary_directions_tentative: true` — these are tentative placeholders until `subject_category` is determined by `gaokao-candidate-profiler`.

---

### D-2: Self-Awareness Gate

Check `self_awareness_level` from `diagnostic_result`:

| Level | Action |
|-------|--------|
| `"medium"` | Proceed to **D-3 Direct Inclination** (standard 3 questions) |
| `"low"` | Run **D-2alt Quick Probe** first; if it yields ANY signal, route to D-3 Direct Inclination; otherwise, activate **D-2alt 自我认知唤醒子流程** |
| `"very_low"` | Skip D-3 entirely; go directly to **D-2alt 自我认知唤醒子流程** |

#### D-2alt Quick Probe (when `self_awareness_level = "low"`)

Before launching the full sub-process, try one lightweight anchor:

> "如果让你从这几个工作里直接划掉一个，你最不想做哪一个：整天坐电脑前写东西 / 整天跑出差和人谈生意 / 整天在实验室做实验 / 整天在医院看病患 / 整天在工地或工厂 ?"

- Candidate picks one → extracted as `negative_constraint`; proceed to D-3 with context
- "都可以""都还行""不知道" → activate **D-2alt 自我认知唤醒子流程** below

---

### D-2alt: 自我认知唤醒子流程

**Purpose**: When direct questions ("你喜欢什么?") consistently fail, use indirect methods to surface latent preferences. The core principle is **先帮考生知道自己不喜欢什么，再谈喜欢什么** (first help them know what they don't want, then talk about what they want).

The sub-process has 5 phases. Ask one phase at a time. Stop early if any phase yields a usable signal — do not over-ask. Each phase has a **stop condition**: if the candidate gives any specific answer, extract what you can and move to Phase 5 synthesis.

Flow:
```
Phase 1: 场景排除法 → 有信号? → Phase 5
Phase 2: 霍兰德标准化测试 → 有明确三点码? → Phase 5
Phase 3: 同伴参照法 → 有信号? → Phase 5
Phase 4: 学科情感锚定 → Phase 5
Phase 5: 综合归纳与输出 (synthesize Phase 1-4 signals + D-1 ability + D-4 market weights)
```

---

#### Phase 1: 场景排除法（A/B强制选择）

Goal: Use forced binary choices to surface negative constraints, since "我不想要什么" is easier to answer than "我想要什么".

Ask **up to 3 pairs**. Stop after any pair yields a clear response. Present as "你必须选一个":

**Pair 1 — Work rhythm (工作节奏)**:
> "两个工作都必须选一个，你觉得哪个稍微能接受一点？
> A) 大部分时间坐办公室，对着电脑，比较稳定但有时候挺闷的
> B) 经常要跑现场、出差、见不同的人，不闷但比较折腾"

- 选A → 偏室内/分析型方向；标记 `avoids_frequent_travel: true`
- 选B → 偏外勤/人际型方向
- 仍然"都行" → 下一对

**Pair 2 — Interaction style (人际方式)**:
> "那再试一个：必须选的话，你觉得哪种更难熬？
> A) 一整天不怎么跟人说话，自己闷头做事
> B) 一整天都在跟人打交道、沟通、解释、说服"

- 选A更难受 → 排斥独处型工作，偏向需要人际互动的工作
- 选B更难受 → 排斥高频人际工作，偏向独立作业型
- 仍然分不出 → 下一对

**Pair 3 — Work object (工作对象)**:
> "最后一组：你更不愿意整天面对什么？
> A) 和机器/代码/数据打交道
> B) 和人（客户/学生/病人）打交道
> C) 和抽象概念/理论/公式打交道"

- 选A → 不做纯技术/纯开发方向；偏人际/管理/教育
- 选B → 不做高频服务/销售/教育方向；偏技术/工程
- 选C → 不做纯理论/学术方向；偏应用型工程

*Stop condition*: Any specific answer → extract signal, skip remaining pairs, go to Phase 5.

---

#### Phase 2: 霍兰德标准化测试（Structured Interest Inventory）

**Goal**: When conversational probing (Phase 1) fails, switch to a standardized, clinical tool. Holland RIASEC is ideal for "不了解自己" type candidates because:
- It doesn't ask "what do you like?" — it asks "does this describe you?"
- Each statement is a concrete behavior, not an abstract preference
- Even vague respondents produce aggregate scores that reveal patterns
- The quantitative output (3-letter code + scores) provides an objective anchor

**Transition wording** — explain why we're switching methods:
> "好，看起来这种二选一的方式不太容易判断。我们换一种更系统的方式——这是一个标准化的职业兴趣测评。我会依次给你看6组描述，每组10句话，你只需要告诉我每组里哪些描述比较像你。做完之后会自动算出你的兴趣类型，再对应到大学专业。我们试试看。"

Then invoke **`gaokao-holland-test`** (see `skills/gaokao-holland-test/SKILL.md`).

Administer the full 6-section (60-item) test. After scoring, interpret the result through the lens of the awakening context:

| Holland result | Awakening interpretation | Action |
|---------------|------------------------|--------|
| `differentiation = "strong_dominant"` or `"balanced"` | 考生在结构化测试中表达了明确兴趣倾向 — **这本身就是自我认知唤醒成功的标志** | Use `holland_test_result.primary_directions` directly; set `confidence: "low"` (indirect but scored); go to Phase 5 |
| `differentiation = "undifferentiated"` | 考生确实对所有维度都没有明显偏好 — 兴趣是真正弥漫的 | Record the profile; proceed to Phase 3 (同伴参照); Holland result will be one input among many in Phase 5 |
| `differentiation = "very_low"` | 考生要么极度无兴趣表达，要么未认真作答 | Record and note; proceed to Phase 3; in Phase 5 this strengthens the case for `parent_led_recommended` |

**Important**: When Holland test produces a clear code, store `holland_test_result` in full. In Phase 5, the Holland directions take **precedence** over signals from later conversational phases (Phase 3/4), because Holland is a validated structured inventory while conversational probes are ad-hoc.

**Ability cross-validation deferral**: The Holland test's built-in Ability Cross-Validation (checking math/physics/chemistry scores) requires `single_subject_scores`. When invoked from the D-2alt awakening sub-process, scores are often not yet available (collected later by `gaokao-candidate-profiler`). In this case:
- Run the Holland test without ability cross-validation — produce the Holland Code and directions based on interest only
- Record `ability_check_deferred: true` in `holland_test_result`
- In Phase 5 synthesis, if D-1 has any ability signals (from Shared Pre-Check or Phase 4), apply a lightweight cross-check against the Holland directions
- The full ability cross-validation (as defined in `gaokao-holland-test/SKILL.md`) is applied retrospectively when `single_subject_scores` become available via the Shared Pre-Check in `gaokao-major-funnel`

*Stop condition*: `differentiation` is `"strong_dominant"` or `"balanced"` → go to Phase 5.

**Refusal handling**: If the candidate refuses the Holland test entirely ("我不想做" / "太长了" / "没必要"):
> "理解。那我们换一种方式——用聊天的办法试试。"

Treat the refusal as equivalent to `differentiation = "very_low"` — the test was not administered but the candidate's disengagement is itself a signal. Proceed to Phase 3. Record `holland_differentiation = "refused"` in the eventual `direction_profile`.

**Cascade failure (refusal + all phases fail)**: If the candidate refuses the Holland test AND Phase 3 yields no signal ("没有认识的人" + "想象不出来") AND Phase 4 yields no signal ("没有不想学的" + "都不想再学"):
- Phase 5 automatically becomes **Case B** (zero signals)
- The refusal to engage with a standardized test + inability to answer conversational probes = very strong signal for `parent_led_recommended`
- Include a stronger advisory in the consultant message: "该考生拒绝霍兰德标准化测试，且所有对话探针均无信号——请强烈建议由家长/咨询师主导方向决策。"

---

#### Phase 3: 同伴参照法（Peer Reference）

**Only when Holland result is `"undifferentiated"` or `"very_low"`** — this is the fallback when even structured testing didn't surface clear preferences.

Goal: People who lack self-awareness often have clearer judgments about others. Use "who do you admire?" as a mirror.

Ask up to 2:

> "你身边有没有你认识的、你觉得'混得还不错'的人？可以是亲戚、学长学姐、邻居都行。他们做了什么工作/学了什么专业？"

- YES, names someone → follow up:
  > "你觉得他们哪里让你羡慕？是因为赚钱多/稳定/受人尊重/有意思/自由？"

  The *reason* is more important than the person. Map it:
  - 赚钱多 → 偏计算机/金融/电子
  - 稳定/体面 → 偏师范/医学/公务员路径
  - 有意思 → 综合Holland+场景排除的答案找方向
  - 自由 → 偏互联网/创意/自雇方向

- NO, no one comes to mind → try:
  > "那如果让你想象一下，等你30岁了，你希望别人怎么描述你？比如'他是个很厉害的工程师'、'她在医院很有名'、'他做生意很成功'这种？"

  Extract even a vague preference; any answer is a signal.

*Stop condition*: Any named person or imagined future → extract signal, go to Phase 5.
*No-signal transition*: If both questions (real person + imagined future) yield no usable signal, continue to Phase 4.

---

#### Phase 4: 学科情感锚定（Emotional + Score Anchoring）

Goal: Use concrete, already-lived experience (subject emotions) rather than abstract preferences.

Ask 2 questions. Use `single_subject_scores` for context if available.

> "你想一下：高考考完最后一科，你最庆幸'再也不用学这门课了'的是哪一科？"

- Answers reveal strong negative signals:
  - 化学 → 软排除化工/药学/材料/生化环材类
  - 生物 → 软排除生物工程/生物技术/农林类
  - 物理 → 软排除机械/土木/电气/航天等力学方向（但仅限力学厌恶，电学仍可选）
  - 英语 → 软排除中外合作/涉外专业
  - "没有特别庆幸的" → 无强烈排除信号

> "反过来，如果大学必须选一门课再学四年，你勉强愿意选哪门？（数学/物理/化学/生物/历史/地理/政治里面选）"

- 数学 → 利好计算机/统计/电气/电子/金融
- 物理 → 利好电气/电子/机械/航天
- 化学/生物 → 利好药学/材料/医学（需配合成绩验证）
- 历史/地理/政治 → 偏文科方向
- "都不想" → 标注 `phase4_no_signal: true`；进入Phase 5。Phase 5中根据Phase 4累积信号判断Case：
  - 若Q1有排除信号但Q2"都不想" → 仅获取负向排除，无正向倾向信号，按borderline Case A处理：confidence="low"，在key_reasoning中注明"仅有学科排除信号(来自Phase 4 Q1)，无正向倾向信号"。建议在输出后继续追问家长意见（参见Case B的re-routing流程）。
  - 若Q1"没有特别庆幸的"且Q2"都不想" → 标注 `phase4_no_signal: true`；带上Phase 1/2/3/4累积结果进入Phase 5。若Phase 1-4全部无信号，按Phase 5 Case B处理（confidence="very_low", parent_led_recommended=true）

*Stop condition*: Any answer → extract signal, go to Phase 5.

#### Phase 4 备选问题（仅在Q1和Q2均无信号时触发）

**Trigger**: Phase 4 Q1 returned "没有特别庆幸的" AND Q2 returned "都不想" — both standard questions failed to yield usable signals. Before proceeding to Phase 5, try one last lightweight question using a different angle.

> "最后一个问题——如果让你在高中的课堂里选一个'最不折磨你'的时刻，是什么样的？
> 比如：做数学题做出来的时候 / 物理实验成功的时候 / 写作文写high了的时候 / 看懂历史逻辑的时候 / 画地图的时候 / 跟同学讨论问题的时候 / 体育课动起来的时候"

**Rationale**: This bypasses "what major do you want?" entirely. It asks about concrete classroom peak-experience moments. Even the most disengaged students usually remember at least one type of class that felt less painful.

- 做数学题做出来 → 利好数学相关（计算机/统计/电气/电子），偏I型
- 物理实验成功 → 利好物理相关（电气/电子/机械），偏R/I型
- 写作文写high了 → 利好文科/表达（汉语言/新闻/法律），偏A/S型
- 看懂历史逻辑 → 利好文科/分析（历史/法学/社会学），偏I/S型
- 画地图 → 利好地理/空间（GIS/城乡规划/测绘），偏R/A型
- 跟同学讨论 → 利好人际交互（教育/管理/公共事务），偏S/E型
- 体育课 → 利好体育/户外（体育教育/康复/户外相关），偏R/S型
- "没有"/"都想不出来" → **确认全部无信号**；标注 `phase4_all_signals_null: true`；正式进入Phase 5 Case B。这比Q2的"都不想"更有确定性——连回忆中的课堂高峰体验都无法提取，Signal Poverty 是真正的Case B

*Stop condition*: Any specific answer → extract signal as a weak positive direction signal; go to Phase 5.

---

#### Phase 5: 综合归纳与输出

Synthesize all signals collected from Phases 1–4, with the following priority:

| Priority | Signal source | Weight in synthesis |
|----------|--------------|-------------------|
| 1 (highest) | Holland test (Phase 2) — structured, scored inventory | **Highest** when `differentiation` is `strong_dominant` or `balanced` |
| 2 | Phase 1 场景排除 — concrete negative constraints | High for exclusion; moderate for direction |
| 3 | Phase 4 学科情感锚定 — lived experience signals | Moderate; cross-reference with D-1 ability |
| 4 | Phase 3 同伴参照 — indirect aspiration signals | Moderate; use as validation, not primary direction |

**Case A — At least one usable signal was found**:
Construct `direction_profile` from the intersection of:
1. Ability signals (D-1)
2. Holland directions (Phase 2) — if applicable
3. Negative constraints (from Phase 1/4 — what they DON'T want)
4. Positive signals (from Phase 3/4 — what they might tolerate)
5. Market weights (D-4)

Set `confidence: "low"` (rather than `"medium"`) since signals are indirect. If Holland test produced a clear code, set `holland_code` in `direction_profile` and note that Phase 2 was the primary signal source.

**Borderline Case A note**: If the only usable signal is a Phase 4 Q1 subject exclusion (e.g., "化学") with no corresponding positive signal (Phase 4 Q2 answered "都不想"), mark `borderline: true` in key_reasoning: "仅获取学科排除信号，无正向倾向信号". After outputting the direction_profile, follow the same parent consultation flow as Case B (ask if parent is available, offer parent-led re-routing). The borderline case differs from true Case B only in that the direction_profile has one concrete exclusion — it's a slightly better starting point for parent/consultant discussion.

**Post-synthesis employment reality check**: After constructing the direction_profile in Case A, apply the same reality check as Path B-3:
> "根据刚才的测试和你的回答，推荐的方向是[primary_directions]。你知道这个方向本科毕业后通常做什么工作、薪资大概什么水平吗？"

- If the candidate understands → confirm and output
- If not → briefly explain the employment reality and ask if they're still OK with the direction
- This ensures D-2alt candidates receive the same employment-awareness step as Path B candidates

**Case B — Holland produced undifferentiated/very_low AND zero signals from Phases 1/3/4**:
This candidate genuinely has no expressed preferences — verified by both conversational probing AND a standardized psychometric instrument. Output with:
- `confidence: "very_low"`
- `parent_led_recommended: true`
- `suggested_strategy: "parent_led"`
- `holland_code` + `holland_test_result.raw_scores` included for documentation
- `direction_profile` constructed purely from D-1 ability + D-4 market defaults
- Include explicit message to the consultant:
  > "该考生经过自我认知唤醒全流程（场景排除+霍兰德标准化60题测评+同伴参照+学科锚定）仍无法提供任何有效信号——连标准化测评都呈现弥漫型（undifferentiated）或极低分（very_low）模式。建议切换为父母主导模式，或由咨询师直接根据家庭经济条件和社会资源做方向推定。"

**Re-routing to parent-led mode**: After outputting Phase 5 Case B direction_profile, DO NOT re-invoke the intake diagnostic. Instead, continue directly within the major-funnel:

> "看来你对专业的偏好比较模糊，我们换个思路——让家长帮忙看看。请问家长在吗？"

1. **If parent is available**:
   > "请问家长，您对哪个行业比较了解，或者家里在哪个行业有人脉资源？"
   - Wait for answer → classify as Path C (industry insight) or Path E (specific resource)
   - If Path C: ask C-1 (sector selection, skipping if parent already named one)
   - If Path E: ask E-1 (resource identification, skipping if already known from diagnostic)
   - Continue through the selected path's funnel questions to produce a parent-led direction
   - **Output a SECOND `direction_profile`** labeled `parent_led_direction: true`, with `methodology_path` set to the parent-led path (C or E), `confidence` based on the parent's specificity
   - The two profiles are structured as siblings: `direction_profile_self` (Case B, confidence=very_low) and `direction_profile_parent` (from C or E)

2. **If parent is NOT available**:
   - Set `suggested_strategy = "safety_first"` (conservative default)
   - Explain to the consultant: "无考生偏好、无家长输入，只能按学科能力和市场前景做最保守推荐。"
   - No second profile is generated

**Data contract for dual profiles**: When two direction_profiles exist, the downstream `gaokao-candidate-profiler` should:
- Use `direction_profile_parent` as the primary source for `preferred_majors`
- Keep `direction_profile_self` as documentation/reference only
- If the profiler receives only one profile, treat it as primary regardless of source

When `parent_led_recommended = true`, downstream steps should:
- Set `suggested_strategy = "parent_led"` (parent/consultant-led direction)
- Use `direction_profile_parent` (if available from inline re-routing) as the primary direction for plan generation
- Treat `direction_profile_self` from the awakening sub-process as documentation only, not the active direction
- Treat the active profile as consultant-proposed, not candidate-endorsed
- Explicitly flag in the final report: "专业方向由家长/咨询师基于有限信息推定，考生本人未表达明确偏好（已通过霍兰德标准化测评验证）"

The `parent_led` strategy tells `gaokao-plan-generator` to:
- Deprioritize personal_preference in fit scoring (weight from 1.0 → 0.3)
- Prioritize family_fit and employment_outlook instead
- Use `safety_first` as the default plan template when no other strategy is specified

---

### D-3: Direct Inclination (3 questions)

**Only when** `self_awareness_level = "medium"` or Quick Probe passed.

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

---

### D-4: Market cross-check (built-in, no questions)
Apply default market weights (based on 5-year employment outlook):
- 计算机/软件: 高需求，薪资高
- 电气/自动化: 高需求，薪资中高，稳定
- 电子信息: 高需求，薪资中高
- 机械: 中需求，薪资中等
- 土木: 低需求趋势，薪资偏低
- 会计/金融: 竞争激烈，薪资分化

---

→ 输出 `direction_profile`

D-3/D-4 route: 标注 `balanced_approach: true`
D-2alt route: 标注 `awakening_subprocess: true`, 额外包含 `negative_constraints`, `peer_signals`, `holland_code`, `holland_raw_scores`（如适用）, `parent_led_recommended`（如适用）

---

## Path E — 家庭资源匹配漏斗

**When to use**: `primary_path = "E"` — family has clear industry contacts, jobs, or network.

**Logic**: Maximize use of existing family advantages.

### E-1: Identify the resource
> "你家在哪个行业有人脉或资源？比如父母的工作单位是做什么的，或者有亲戚在某个行业能帮忙？"

### E-2: Resource → Major mapping

| Family resource | Recommended majors | Notes |
|----------------|-------------------|-------|
| 医疗机构/医院 | 临床医学、护理、医学影像、口腔 | 验证化生成绩；文科仅可选护理/中医/中西医结合 |
| 教育/学校 | 师范类、教育技术、汉语言 | 选教师编制路径 |
| 政府/机关 | 法学、行政管理、汉语言、计算机 | 公务员路径；文科侧重法/汉语言，理科可计算机 |
| 国家电网/电力 | 电气工程及其自动化 | 强推！仅限理科(选物理)；文科不可报 |
| 金融/银行/证券 | 金融学、会计、经济学 | 需家里有实质资源 |
| 建筑/房地产/工程 | 土木工程、建筑学、工程造价、工程管理 | 仅限理科(选物理)；注意行业下行；文科可考虑工程造价(部分文理兼招) |
| 制造业/工厂 | 机械工程、自动化、工业工程 | 仅限理科 |
| 医疗器械 | 生物医学工程、电子信息（医疗方向）| 仅限理科 |
| 军队/公安 | 国防类院校、政法院校 | 有特殊报考路径；文科可报公安学类、政法类 |
| IT/互联网 | 计算机科学、软件工程 | 仅限理科(选物理)；文科不可报 |
| 互联网/电商/新媒体 | 电子商务、网络与新媒体、数字媒体技术(部分文理兼招) | 文科友好选项 |
| 物流/供应链 | 物流管理、供应链管理、交通运输 | 文科可选物流管理 |
| 文化传媒/出版 | 新闻学、广告学、编辑出版、文化产业管理 | 文科推荐 |

### E-2a: subject_category cross-check

After mapping the family resource to recommended majors, verify against `subject_category`:

| Recommended major type | 文科 candidate? | Action |
|-----------------------|----------------|--------|
| 纯理科专业：临床医学、口腔医学、电气工程、计算机科学、软件工程、机械工程、土木工程、自动化、电子信息、人工智能、生物医学工程 | Cannot enroll | ⚠️ "这个方向需要理科背景（或新高考选物理+化学），你是文科考生，这个专业报不了。家里有没有其他行业的资源，或者同一行业内有没有偏文科的岗位方向？" → re-ask with文科-compatible alternatives from the table above |
| 文理兼招：金融、会计、法学、行政管理、汉语言、新闻传播、师范、护理、中医 | No conflict | Proceed normally |
| 有文科替代路径：建筑类→工程造价(文理兼招)、医疗→护理/中医/中西医结合、IT→电子商务/网络与新媒体、制造业→物流管理 | Offer alternative | ⚠️ "这个行业的纯技术岗报不了，但你文科可以考虑同行业的[替代方向]。要不要试试？" |

When a 文科 conflict blocks the primary recommendation, re-ask E-1 for an alternative industry if the candidate has another family resource. If no alternative exists, route to the most suitable Path for this `subject_category` (A for employment urgency, D for default).

**Substitution confidence labeling**: When a subject_category conflict forces a major substitution (e.g., 电气工程→财务管理 for a 文科 candidate with 电网 resources):
- If the candidate **actively accepts** the alternative with understanding: set `confidence = "medium"` and record `major_substitution_due_to_subject: true` in `key_reasoning`.
- If the candidate **passively accepts** ("也可以吧"/"那就这个吧"/"都行"): set `confidence = "low"`, record `major_substitution_due_to_subject: true`, and state explicitly:
  > "这些[替代方向]不是[原行业]的核心技术岗位，进入门槛和薪资预期与核心岗位有差距。建议你和家人确认一下是否能接受这个方向的职业发展。"

This substitution labeling ensures downstream skills (fit-scorer, plan-generator) are aware that the primary direction was a forced substitution, not a preferred match.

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
  "holland_code": null,
  "holland_raw_scores": null,
  "holland_differentiation": null,
  "holland_dominant_type": null,
  "holland_top_two_code": null,
  "family_resource": null,
  "self_awareness_level": "medium",
  "awakening_subprocess": false,
  "negative_constraints": [],
  "peer_signals": [],
  "parent_led_recommended": false,
  "vocational_directions": [],
  "score_near_cutoff": false,
  "path_switched_from": null
}
```

### Fields added by 自我认知唤醒子流程 (Path D only)

| Field | Type | Description |
|-------|------|-------------|
| `awakening_subprocess` | boolean | `true` if the sub-process was activated |
| `negative_constraints` | string[] | What the candidate explicitly rejected, e.g. `["排斥整天坐电脑", "排斥跑销售"]` |
| `peer_signals` | object[] | `[{person: "表哥在华为", reason: "赚钱多"}]` |
| `holland_code` | string | 3-letter Holland Code from Phase 2 (e.g., `"IRC"`, `null` if not run) |
| `holland_raw_scores` | object | Raw RIASEC scores 0–20 from Phase 2 (e.g., `{"R":14,"I":18,"A":4,...}`, `null` if not run) |
| `holland_differentiation` | string | `"strong_dominant"` / `"balanced"` / `"undifferentiated"` / `"very_low"` / `"refused"` from Phase 2. `"refused"` means the candidate declined to take the Holland test; treated as equivalent to `"very_low"` for downstream processing. |
| `parent_led_recommended` | boolean | `true` if Phase 5 Case B; downstream should pivot to parent/consultant-led direction |

### key_reasoning format by path

Each path produces a `key_reasoning` array. Format differs by path:

**Paths A/B/C/E (direct)** — Concise step-by-step trace:
```
"key_reasoning": ["A-1: 不考虑学医", "A-2选数学师范（数学138）", "跳过A-3至A-5（方向已确定）"]
```

**Path D standard (D-3/D-4)** — Three dimensions checked:
```
"key_reasoning": ["D-1: 数学130+，数理强", "D-3: 喜欢动手修东西→偏工程", "D-3: 排斥整天坐电脑→排除纯计算机", "D-4: 电气+机械交叉方向，市场中等偏上"]
```

**Path D awakening (D-2alt)** — Phase-by-phase trace:
```
"key_reasoning": [
  "Phase 1 场景排除: 选A(室内/分析)→_avoids_frequent_travel_",
  "Phase 2 霍兰德: IRC(18/14/10), differentiation=strong_dominant",
  "Phase 5 综合: Holland IRC为主信号，能力D-1验证无冲突，D-4市场高需求"
]
```

For awakening Case A (some signal):
```
"key_reasoning": [
  "Phase 1 场景排除: Pair2选B更难受→排斥高频人际，偏独立作业型",
  "Phase 2 霍兰德: undifferentiated(全维度4-7分)，无明确倾向",
  "Phase 3 同伴参照: 表哥在华为→羡慕赚钱多→偏计算机/电子",
  "Phase 4 学科锚定: 庆幸不用学化学→软排除化工/药学",
  "Phase 5 综合: 同伴参照为主信号(计算机/电子)，配合D-1数学优势+场景排除→独立作业型，排除化学方向"
]
```

For awakening Case B (zero signals):
```
"key_reasoning": [
  "Phase 1 场景排除: 3对全部'都行'→无信号",
  "Phase 2 霍兰德: very_low(最高分R=5/20)→弥漫型",
  "Phase 3 同伴参照: 无人可参照，无想象画面→无信号",
  "Phase 4 学科锚定: 无庆幸免学科，不愿再学任何→无信号",
  "Phase 5 Case B: 纯D-1能力+D-4市场默认推荐，parent_led_recommended=true"
]
```

### confidence calibration

| Confidence | Condition |
|------------|-----------|
| high | Path completed, all key questions answered, no contradictions |
| medium | Some questions skipped by short-circuit; direction inferred from partial signals; or standard D-3 answered with moderate specificity |
| low | Default path D used with minimal input; major directions are preliminary; or awakening sub-process yielded indirect but usable signals (excluding borderline — see very_low) |
| very_low | Awakening sub-process Phase 5 Case B — zero usable signals from all phases (including the standardized Holland test); direction constructed purely from ability + market defaults; parent-led recommended; OR borderline Case A where only a single weak exclusion signal (e.g., Phase 4 subject exclusion without any corresponding positive signal) was extracted |

---

## Passing direction_profile downstream

After outputting `direction_profile`, pass it to `gaokao-candidate-profiler`:
- `primary_directions` → `preferred_majors`
- `hard_excluded` → `absolutely_rejected_majors`
- `soft_excluded` → `rejected_majors`
- `suggested_strategy` → default strategy for `gaokao-plan-generator`

The profiler only needs to collect remaining A/B/C layer fields that are still missing.

---

## Mid-Funnel Path Switching

Candidates may realize mid-funnel that the initial routing was wrong for their situation. Allow switching between paths:

### Path switch triggers

| Scenario | Current path | Switch to | Action |
|----------|-------------|-----------|--------|
| Candidate reveals family resource during Path A/B/C/D | A/B/C/D | E | Pause current path; ask E-1 about the resource; if confirmed, continue with E-2+ |
| Path D candidate discovers strong interest during awakening | D | B | D-2alt Phase 2 produced a clear Holland code → treat as B-1 complete; run B-3 reality check; output as Path B direction_profile |
| Path A candidate says "其实家里有资源" | A | E | Switch to E-1, use known career goal as context |
| Path C parent choice rejected by candidate | C | B or D | Ask candidate: "你觉得按你自己的兴趣走还是均衡考虑？" → B or D |
| Path B Holland test returns very_low/undifferentiated | B | D | Preserve the original Path B entry signal (if candidate expressed a concrete interest during intake-diagnostic, e.g., "我想学计算机") as `vague_interest` in `known_signals`; switch to D-2 self-awareness gate with this signal already in context |

### Switching protocol

1. Acknowledge the new information: "好的，这个信息很重要，我们调整一下方向。"
2. Preserve all signals already collected — carry forward `known_signals`, `negative_constraints`, and subject score flags. For B→D switches specifically: if the candidate originally expressed a concrete interest (e.g., "我想学计算机", "想做游戏") during intake-diagnostic, carry it as `vague_interest` in `known_signals` so the D path starts with context, not from zero. The original B-entry interest becomes a soft directional hint in D-4 market cross-check (e.g., "考生曾表示对计算机有兴趣，即使霍兰德测试不显著，仍作为微弱正向信号参考")
3. Do NOT restart the full intake-diagnostic — switch directly within the major-funnel
4. Update `direction_profile.methodology_path` and `direction_profile.path_name` to reflect the actual final path
5. Add `path_switched_from: "<original_path>"` to direction_profile for traceability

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
- If the candidate is completely undecided even after the awakening sub-process — both conversational probes AND the standardized Holland test (Phase 5 Case B) — output `direction_profile` with `confidence: "very_low"`, `parent_led_recommended: true`, and include `holland_code` + `holland_raw_scores` for documentation. The downstream skills should pivot to parent/consultant-led direction with the note that even a validated psychometric instrument could not surface preferences.
- Do NOT re-ask questions the candidate already answered in the awakening sub-process when passing data to downstream skills. Carry forward `negative_constraints`, `peer_signals`, `holland_code`, `holland_raw_scores`, and `parent_led_recommended`.
