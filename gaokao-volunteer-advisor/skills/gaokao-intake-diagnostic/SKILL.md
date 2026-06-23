---
name: gaokao-intake-diagnostic
description: "Pre-planning diagnostic that routes a candidate to the most appropriate methodology path (A–E) based on 5 quick questions. Always runs before gaokao-major-funnel. Outputs a diagnostic_result that determines which funnel questions to ask next. Can be short-circuited when the candidate has already provided sufficient signals."
---

# Gaokao Intake Diagnostic

## Role

Determine which methodology path fits this candidate before any professional-direction questions are asked. This is a **routing layer**, not a data-collection layer — its only output is `diagnostic_result`. It does NOT collect A-layer fields (score, rank, province, etc.) — those belong to `gaokao-candidate-profiler`.

---

## When to invoke

Always invoke before `gaokao-major-funnel`, unless:
- A `diagnostic_result` already exists in the session (skip)
- The candidate has already provided enough signals to determine the path (see Short-Circuit Rules below)

---

## Short-Circuit Rules (skip the 5 questions when signals are already present)

Evaluate already-known information before asking anything. If any rule fires, go directly to the indicated path:

| Signal already present | Path | Example |
|------------------------|------|---------|
| Family has clear industry contacts/resources | E | "我爸是医生" / "家里在电网上班" |
| Candidate states a specific strong passion/hobby | B | "我从小喜欢画画" / "我特别想学计算机" |
| Parent expresses confident view on industry trends | C | "我觉得新能源以后很有前途" |
| Must get a job immediately after undergrad (no postgrad) | A | "家里供不起读研" / "本科毕业就要工作" |
| Candidate has already named concrete career goal | A or E | "我要进电网"(E,有家庭资源语境) / "我要考公"→A / "我想当老师"(A unless family resource mentioned) |
| Candidate named a specific major they want | B or D | "我想学软件工程"(B,有明确兴趣) / "随便报个计算机就行"(D) |
| None of the above | D | Default — go to 3-dimension intersection path |

**Short-circuit priority**: When multiple rules fire simultaneously, use this priority (highest first):
1. Family resources (E) — overrides all others; a concrete family-embedded path beats personal speculation
2. Strong specific passion (B) — an authentic personal drive beats parental opinion
3. Must employ immediately (A) — economic necessity creates hard constraints
4. Parent industry view (C) — respected but overridden by personal signals
5. Concrete career goal (A or E) — if only this fires without family context, default to A
6. Named major (B or D) — weakest signal; default to B if with enthusiasm, D if passive

**Disambiguation for "A or E" and "B or D" rows**:
- "A or E": If the career goal is stated alongside a family connection (e.g., "我爸妈都是老师所以我也想当老师"), use E. Otherwise default to A — the candidate has a self-driven career goal.
- "B or D": If the major is named with enthusiasm/specificity (e.g., "我特别喜欢计算机"), use B. If named passively or without conviction (e.g., "随便吧,计算机也行"), use D.

When short-circuiting, state explicitly:
> "根据你已经提到的[信号]，我判断你适合走[路径名称]。现在开始[对应漏斗]的问题。"

**When short-circuit fires, populate `known_signals` immediately** so downstream skills can skip redundant questions. **Important**: When short-circuiting to a path, do NOT discard other signals the candidate has already mentioned. If the candidate said "我想在成都" or "喜欢打游戏" even while clearly routing to E or B, preserve those signals:

| Short-circuit rule | Set `known_signals` field | Also set `constraints_detected` | Preserve incidental signals |
|-------------------|--------------------------|--------------------------------|---------------------------|
| Family resources (E) | `family_resources: "<industry>"` | `"family_resource_present"` | If candidate also mentioned city → populate `city_preference`; if mentioned interest → populate `vague_interest` |
| Strong passion (B) | `strong_interest: "<candidate's wording>"` | — | If candidate also mentioned city → populate `city_preference` |
| Parent industry view (C) | `parent_industry_view: "<industry name>"` | — | Same as above; preserve city + any candidate interest signals |
| Must employ immediately (A) | `must_employ_immediately: true` | `"must_undergraduate_employment"` | Same as above |
| Concrete career goal (A or E) | `career_goal: "<goal>"` + (if family context: `family_resources` too) | — | Preserve city preference + any stated interests |
| Specific major wanted (B or D) | `targeted_major: "<major name>"` | — | Preserve city preference |

**When Q1-Q5 returns a specific answer, also populate `known_signals`**:

| Question | If answer is specific | Populate |
|----------|----------------------|----------|
| Q1 → E | YES with named industry | `family_resources: "<industry>"` |
| Q2 → B | YES, specific | `strong_interest: "<candidate's wording>"` |
| Q3 → C | YES, specific industry | `parent_industry_view: "<industry>"` |
| Q4 → A | 必须立刻就业 | `must_employ_immediately: true` |
| Q5 | YES specific city | `city_preference: "<city>"` |

---

## 5 Routing Questions (ask only what's needed)

Ask questions **one at a time**. Stop as soon as a path is determined — do not ask all 5.

### Q1 — Family industry resources
> "家里（父母、亲戚）在某个行业有比较深的人脉或资源吗？比如医疗、教育、政府、国企、金融、军队等。"

- YES → Path E（家庭资源匹配），stop asking
  - Populate: `known_signals.family_resources` = the named industry
  - Populate: `constraints_detected` += `"family_resource_present"`
  - Populate: `skip_funnel_questions` += `"E-1"`
- NO / unclear → Q2

### Q2 — Strong personal passion
> "你有没有一件特别想做的事，或者某个领域让你特别感兴趣，愿意花大量时间在上面的？"

- YES, specific → Path B（兴趣探索），stop asking
  - "Specific" criteria: the answer names a concrete activity/field (e.g., "画画", "写程序", "做实验", "弹钢琴") AND the candidate shows enthusiasm beyond a one-word answer.
  - Populate: `known_signals.strong_interest` = candidate's wording
- YES, but vague → note it in `known_signals.vague_interest` with candidate's wording; continue to Q3
  - "Vague" criteria: answer is a general category without detail (e.g., "喜欢看视频"), a passive interest (e.g., "喜欢看科技新闻"), or stated without conviction (e.g., "还算喜欢XX吧").
  - **Gaming/esports special case**: "喜欢打游戏" / "我想打职业" / "想做游戏主播" — do NOT automatically classify as vague. Probe with one follow-up:
    > "你说的喜欢游戏，是喜欢玩的过程（消遣），还是对游戏设计/编程/美术/电竞产业真的感兴趣，愿意把它当正经职业方向？"
    - 消遣型 ("就是玩着舒服") → classify as `vague_interest`; it's a passive hobby
    - 产业型 ("我想学游戏开发/做游戏设计/搞电竞") → classify as `strong_interest`; this is a legitimate career direction (计算机/数字媒体/电竞管理等专业)
    - 不确定/拒绝回答 ("不知道"/"没想过"/"不懂这个") → classify as `vague_interest`; the candidate is not engaged enough to articulate a position. Record with note "游戏兴趣(未区分类型)" so downstream skills (Path B or D) can probe further if needed.
  - Borderline cases default to vague — it's safer to collect more signals than to prematurely lock into Path B.
- NO → Q3

### Q3 — Parent industry judgment
> "你的父母或家里大人，对哪个行业未来10年的发展有比较清晰的判断或看法吗？"

- YES, specific industry → Path C（行业赛道），stop asking
  - Populate: `known_signals.parent_industry_view` = the named industry
  - Populate: `skip_funnel_questions` += `"C-1"`
- NO → Q4

### Q4 — Employment urgency
> "你本科毕业后，是需要立刻找工作，还是家里支持你读研或者慢慢来？"

- 必须立刻就业 → Path A（就业导向·张雪峰路径），stop asking
  - Populate: `known_signals.must_employ_immediately` = true
  - Populate: `constraints_detected` += `"must_undergraduate_employment"`
- 可以读研 → Populate `constraints_detected` += `"postgrad_supported"`; Q5
- 不确定 → Q5

### Q5 — City preference
> "你有没有特别想去的城市或地区，或者必须留在某个地方的要求？"

- YES, specific city/region → add `city_preference` to result; Path D + city constraint
  - Populate: `constraints_detected` += `"city_constrained"`
- NO → Path D（三维交集，均衡默认）

### Self-Awareness Detection (Path D only)

When routing to Path D, assess the candidate's self-awareness level based on the conversation so far:

| Observed pattern | `self_awareness_level` | Funnel action |
|-----------------|------------------------|---------------|
| Candidate gave specific, articulate answers to multiple questions with clear self-knowledge ("我特别喜欢XX", "我明确不想XX", "我数学很好考了XX分") | `"high"` | Standard D-3 questions with high-confidence bias |
| Candidate gave at least one specific answer anywhere (e.g. "不喜欢XX", "数学挺好") | `"medium"` | Standard D-2 questions |
| All answers were vague — every response across Q1-Q5 was a variant of "还行""可以""不知道""没什么""没想过" (includes the case where Q2 was a non-specific "vague yes" and all other questions were also vague) | `"low"` | D-0 quick-check; if fails, activate 自我认知唤醒子流程 |
| Candidate declined to answer or gave contradictory signals | `"very_low"` | Skip D-2 questions entirely; activate 自我认知唤醒子流程 directly |

Note: `"high"` is rare and only assigned when the candidate demonstrates strong, consistent self-knowledge across the conversation. Most candidates on Path D default to `"medium"`.

If `self_awareness_level` is `"low"` or `"very_low"`, include it in `diagnostic_result` so `gaokao-major-funnel` Path D initiates the awakening sub-process instead of standard D-2 questions.

---

## Output: diagnostic_result

```json
{
  "primary_path": "A",
  "path_name": "就业导向（张雪峰路径）",
  "routing_trigger": "Q4: 候选人表示本科毕业需要立刻工作",
  "secondary_path": null,
  "city_preference": null,
  "self_awareness_level": "medium",
  "known_signals": {
    "must_employ_immediately": true,
    "family_resources": null,
    "strong_interest": null,
    "parent_industry_view": null,
    "career_goal": null,
    "targeted_major": null,
    "vague_interest": null
  },
  "constraints_detected": ["must_undergraduate_employment"],
  "skip_funnel_questions": []
}
```

### diagnostic_result field reference

| Field | Type | Consumed by | Description |
|-------|------|-------------|-------------|
| `primary_path` | string | `gaokao-major-funnel` | Main methodology path (A/B/C/D/E) |
| `path_name` | string | `gaokao-major-funnel` | Human-readable path label |
| `routing_trigger` | string | (documentation) | Which question/signal determined the path |
| `secondary_path` | `null` \| string | (reserved) | Alternative path when candidate shows mixed signals. Set to non-null only when a candidate's answer spans two paths (e.g., has a career goal AND family resources). When set, `gaokao-major-funnel` may offer both paths' questions. Currently only populated during the re-routing triggered by `parent_led_recommended` from Path D Phase 5 Case B. |
| `city_preference` | `null` \| string | `gaokao-major-funnel` (all paths) | If Q5 returned a specific city/region. Path D applies it as a hard constraint. Paths A/B/C/E use it to inform secondary directions (e.g., prefer local-industry-matching majors) but do not treat it as a hard filter. |
| `self_awareness_level` | string | `gaokao-major-funnel` (all paths, primary driver for Path D) | `"high"` / `"medium"` / `"low"` / `"very_low"` — for Path D determines awakening sub-process activation; for other paths adjusts funnel pacing (shorten for high, standard for medium) |
| `known_signals` | object | `gaokao-major-funnel` (all paths) | Raw signal flags. Consumed by major-funnel to skip redundant questions: when `must_employ_immediately`, Path A can skip A-6 (sector preference is already employment-constrained); when `family_resources` is set, Path E starts with the known resource instead of asking E-1. |
| `constraints_detected` | string[] | `gaokao-major-funnel` + `gaokao-candidate-profiler` | List of constraints inferred during routing. Passed to candidate-profiler as pre-filled B-layer fields to avoid re-asking. Example entries: `"must_undergraduate_employment"`, `"postgrad_supported"`, `"city_constrained"`, `"family_resource_present"`. |
| `skip_funnel_questions` | string[] | `gaokao-major-funnel` | Question IDs to skip because the answer was already provided during diagnostic routing |

### Path codes

| Path | Name | Funnel used in gaokao-major-funnel |`self_awareness_level`|
|------|------|------------------------------------|----------------------|
| A | 就业导向（张雪峰） | 八连问漏斗 | `"high"` / `"medium"` |
| B | 兴趣探索（霍兰德标准化测试） | 60题RIASEC题库+计分引擎→三点码→专业映射 | `"high"` / `"medium"` |
| C | 行业赛道优先 | 赛道选择 + 人才需求反推 | `"high"` / `"medium"` |
| D | 三维交集（均衡默认） | 能力+兴趣+市场三问 / 自我认知唤醒子流程 | `"medium"` / `"low"` / `"very_low"` |
| E | 家庭资源匹配 | 资源盘点 + 行业进入路径 | `"high"` / `"medium"` |

`self_awareness_level` is set during routing (see Self-Awareness Detection above). Usage by path:
- **Path D**: Core driver — `"medium"` → standard D-3; `"low"` / `"very_low"` → 自我认知唤醒子流程
- **Path A**: `"high"` → shorten the funnel (skip questions the candidate likely already knows); `"medium"` → standard; `"low"` / `"very_low"` do not apply (employment urgency overrides self-awareness)
- **Path B**: `"high"` → candidate may have already explored their interests; B-1 Holland test is confirmatory; `"medium"` → standard exploration
- **Path C**: `"high"` → parent likely has informed view; shorten sector selection; `"medium"` → standard
- **Path E**: `"high"` → family resource likely well-understood; `"medium"` → standard

### Default self_awareness_level rules

| Q4 answer | `self_awareness_level` (if Path D) | Rationale |
|-----------|-----------------------------------|-----------|
| "必须立刻就业" | N/A (routes to Path A, not D) | Employment urgency overrides self-awareness |
| "可以读研" | `"medium"` | Candidate considered the question and made a decision → some self-awareness |
| "不确定" / "都可以" | `"low"` | Can't decide even about postgraduate study → low self-awareness |

When Q4 returns "不确定" and the candidate lands on Path D (via Q5), set `self_awareness_level = "low"` rather than the default `"medium"`. The inability to decide on such a concrete life choice is itself a low-awareness signal.

---

## Tone and pacing

- Ask one question at a time. Never list all 5 questions at once.
- If the candidate's answer is ambiguous, ask one clarifying follow-up before routing.
- If the candidate responds with hostility or refusal ("不关你事", "别问了", "不知道不想说"), acknowledge briefly ("好的，理解。") and move to the next question. Do not probe or escalate. Treat the refusal as a NO/unclear for routing purposes, but note `self_awareness_level = "very_low"` for Path D.
- If a parent interrupts or answers on behalf of the candidate ("我们家觉得新能源有前途"): accept the answer as valid input for Q3 (parent industry view). For other questions (Q1/Q2/Q4/Q5), ask the candidate directly first, then fall back to parent input if the candidate defers. Note in `known_signals` who provided which answer.
- Explain the routing decision briefly before moving to the funnel:
  > "好的，根据你的情况，我们走[路径名称]来确定专业方向。这条路子的逻辑是[一句话说明]。"

---

## Boundaries

- Do NOT collect score, rank, province, or any A-layer field here.
- Do NOT start generating school recommendations here.
- Do NOT force a candidate to commit to a path permanently — if they change their mind mid-funnel, allow backtracking.
- Output only `diagnostic_result`; the actual major direction questions are handled by `gaokao-major-funnel`.
