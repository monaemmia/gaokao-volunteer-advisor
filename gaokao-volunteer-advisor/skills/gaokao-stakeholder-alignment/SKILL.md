---
name: gaokao-stakeholder-alignment
description: "家庭意见对齐技能。当志愿填报涉及父母、亲戚、老师等影响人，且各方意见可能与考生本人不一致时使用。采集带归属的多干系人意见，确定性检测考生与影响人之间在专业/城市/风险/优先级上的分歧，划出共识区，并生成面向家庭的协商引导。坚持考生为中心：只检测与并列呈现，绝不替任何一方改写录取风险或方案排序。"
---

# Gaokao Stakeholder Alignment

## Role

高考志愿填报在中国通常是**家庭决策**，分歧往往不在数据而在人——父母要"稳定就业/平台/省钱/就近"，考生要"喜欢的专业/向往的城市"。本技能让这些分歧**透明、可协商**，而不是让声音最大的人默默获胜。

核心原则（不可违背）：
1. **考生为中心**：最终就读 4 年、进入某行业就业的是考生本人，分歧呈现以考生承受力为先。
2. **只检测，不裁决**：识别分歧、划出共识区、给出协商引导；**绝不**用影响人意见改写 S 级、T 级或 fit 评分，也不改变冲稳保排序。
3. **事实与观点分离**：预算、就近等**事实型约束**留在 `family_constraints`；父母/亲戚/老师的**观点**进 `stakeholder_views`。

---

## When to invoke

| 触发条件 | 说明 |
|---------|------|
| 用户提及父母/家人/老师对志愿有不同看法 | 主触发 |
| `candidate.stakeholder_views` 已有≥1 位非考生影响人 | 直接运行检测 |
| 家庭决策者非考生本人（`decision_dynamics.primary_decider ≠ candidate`）| 建议运行，明确各方诉求 |

若考生明确表示"完全自己做主、家人无异议"，可跳过本技能。

---

## Workflow

### Step 1 — 采集多干系人意见（带归属）

逐位采集，**先问考生本人，再问影响人**。对每位影响人收集：

| 字段 | 问法示例 |
|------|---------|
| `label` | "这位是谁？（父亲/母亲/舅舅/班主任…）" |
| `influence_weight` | "在最终决定里，他/她的话语权大概是高/中/低？" |
| `preferred_majors` / `rejected_majors` | "他/她希望你报什么专业？有明确反对的吗？" |
| `preferred_cities` / `rejected_cities` | "他/她对城市/地域有什么倾向？" |
| `priority` | "他/她最看重哪一点：学校平台/专业/城市/就业/费用？" |
| `risk_attitude` | "他/她倾向冲一冲还是求稳？（激进/均衡/保守）" |
| `nonnegotiables` | "有没有不能突破的底线？（如必须公办、必须省内）" |
| `rationale` | "为什么这么想？" |

同时采集 `decision_dynamics`：
- `primary_decider`：谁实际拍板（考生/父母/共同决定）
- `candidate_autonomy_level`：考生话语权（高/中/低）

> 不要把预算、就近等**事实**写进 stakeholder_views——它们属于 `family_constraints`。本数组只记录**观点**。

### Step 2 — 运行确定性分歧检测

```powershell
python -m decision_engine.stakeholder_conflict --input <case.json> --output <conflict.json>
```

输出 `stakeholder_conflict`，含：
- `conflicts`：按维度（major/city/risk/priority）聚合的分歧，含 `severity`（high/medium/low）、`touches_nonnegotiable`、中立的 `discussion_prompt`
- `consensus_basis`：无人反对的专业/城市方向、共同优先级
- `negotiation_guidance`：协商建议

**严重度判定**（已编码在脚本中，供解读）：
- **high**：触及任一方红线，或直接对立（一方偏好↔另一方绝对排斥），或风险偏好相差两级（保守↔激进）
- **medium**：方向分歧但无红线，或高话语权影响人优先级与考生不同
- **low**：轻微差异（风险相差一级、方向不重叠但不冲突）

### Step 3 — 在方案中并列呈现（共识区 vs 分歧）

当本案已生成志愿方案时，`plan_generator` 会自动为每个志愿打 `consensus_status` 并生成 `stakeholder_alignment` 块（无需重复计算）：

| consensus_status | 含义 |
|------------------|------|
| `consensus` | 考生与至少一位影响人都支持，且无人反对 → **共识区，可优先锁定** |
| `candidate_leaning` | 仅考生支持 |
| `parent_leaning` | 仅影响人支持 |
| `contested` | 有人反对（命中 rejected 或红线） |
| `neutral` | 无人明确表态 |

呈现时：**共识区优先锁定**；`candidate_leaning` 与 `parent_leaning` **并列展示、标注归属**，由家庭协商排序；`contested` 单独列出并说明各方理由。

### Step 4 — 输出协商引导

向家庭呈现：
1. 一句话分歧总览（high/medium/low 计数 + 共识区规模）
2. 每项分歧的中立引导语（不替任何一方下结论）
3. 共识区院校清单（建议作为讨论起点）
4. 针对决策动力学的建议（如 `primary_decider=parents` 或 `candidate_autonomy_level=low` 时，提醒为考生保留自主志愿位）

---

## 关键约束

1. **绝不改写引擎判断**：S 级、T 级、fit 评分、冲稳保排序均不受影响人意见影响。`influence_weight` 仅用于排序"需优先协商的分歧"，不进任何评分。
2. **绝不替家庭做价值取舍**：工具呈现分歧与数据，取舍由家庭完成。
3. **考生红线优先**：考生 `absolutely_rejected_majors` 是硬约束（hard_filter 已处理）；影响人的偏好不得突破考生绝对排斥。
4. **不放大矛盾**：用中立、建设性语言；目标是帮助家庭达成一致，而非激化对立。

---

## Shared Resources

| File | Purpose |
|------|---------|
| `../../decision_engine/stakeholder_conflict.py` | 确定性分歧检测与共识标注脚本 |
| `../../shared/schemas/stakeholder_conflict.schema.json` | 分歧分析输出 schema |
| `../../shared/schemas/candidate_profile.schema.json` | `stakeholder_views` / `decision_dynamics` 字段定义 |
| `../../shared/schemas/volunteer_plan.schema.json` | `stakeholder_alignment` 块与 `consensus_status` 字段定义 |

## Boundaries

- 不负责录取风险、调剂风险或 fit 评分——这些由 risk_ranker / fit_scorer 决定，本技能不得覆盖。
- 不生成最终志愿顺序——只标注归属，顺序由家庭在 plan_generator 输出基础上协商。
- 影响人意见仅作呈现与协商之用，不构成对考生选择权的替代。
