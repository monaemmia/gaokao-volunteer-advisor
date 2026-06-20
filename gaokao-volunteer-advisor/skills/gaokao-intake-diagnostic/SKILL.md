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
| Candidate has already named concrete career goal | A or E | "我要进电网" / "我想当老师" |
| Candidate named a specific major they want | B or D | "我想学软件工程" |
| None of the above | D | Default — go to 3-dimension intersection path |

When short-circuiting, state explicitly:
> "根据你已经提到的[信号]，我判断你适合走[路径名称]。现在开始[对应漏斗]的问题。"

---

## 5 Routing Questions (ask only what's needed)

Ask questions **one at a time**. Stop as soon as a path is determined — do not ask all 5.

### Q1 — Family industry resources
> "家里（父母、亲戚）在某个行业有比较深的人脉或资源吗？比如医疗、教育、政府、国企、金融、军队等。"

- YES → Path E（家庭资源匹配），stop asking
- NO / unclear → Q2

### Q2 — Strong personal passion
> "你有没有一件特别想做的事，或者某个领域让你特别感兴趣，愿意花大量时间在上面的？"

- YES, specific → Path B（兴趣探索），stop asking
- YES, but vague → note it, continue to Q3
- NO → Q3

### Q3 — Parent industry judgment
> "你的父母或家里大人，对哪个行业未来10年的发展有比较清晰的判断或看法吗？"

- YES, specific industry → Path C（行业赛道），stop asking
- NO → Q4

### Q4 — Employment urgency
> "你本科毕业后，是需要立刻找工作，还是家里支持你读研或者慢慢来？"

- 必须立刻就业 → Path A（就业导向·张雪峰路径），stop asking
- 可以读研 / 不确定 → Q5

### Q5 — City preference
> "你有没有特别想去的城市或地区，或者必须留在某个地方的要求？"

- YES, specific city/region → add `city_preference` to result; Path D + city constraint
- NO → Path D（三维交集，均衡默认）

---

## Output: diagnostic_result

```json
{
  "primary_path": "A",
  "path_name": "就业导向（张雪峰路径）",
  "routing_trigger": "Q4: 候选人表示本科毕业需要立刻工作",
  "secondary_path": null,
  "city_preference": null,
  "known_signals": {
    "must_employ_immediately": true,
    "family_resources": null,
    "strong_interest": null,
    "parent_industry_view": null
  },
  "constraints_detected": ["budget_limited", "must_undergraduate_employment"],
  "skip_funnel_questions": []
}
```

### Path codes

| Path | Name | Funnel used in gaokao-major-funnel |
|------|------|------------------------------------|
| A | 就业导向（张雪峰） | 八连问漏斗 |
| B | 兴趣探索（霍兰德） | RIASEC快速自报 |
| C | 行业赛道优先 | 赛道选择 + 人才需求反推 |
| D | 三维交集（均衡默认） | 能力+兴趣+市场三问 |
| E | 家庭资源匹配 | 资源盘点 + 行业进入路径 |

---

## Tone and pacing

- Ask one question at a time. Never list all 5 questions at once.
- If the candidate's answer is ambiguous, ask one clarifying follow-up before routing.
- Explain the routing decision briefly before moving to the funnel:
  > "好的，根据你的情况，我们走[路径名称]来确定专业方向。这条路子的逻辑是[一句话说明]。"

---

## Boundaries

- Do NOT collect score, rank, province, or any A-layer field here.
- Do NOT start generating school recommendations here.
- Do NOT force a candidate to commit to a path permanently — if they change their mind mid-funnel, allow backtracking.
- Output only `diagnostic_result`; the actual major direction questions are handled by `gaokao-major-funnel`.
