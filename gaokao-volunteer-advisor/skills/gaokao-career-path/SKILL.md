---
name: gaokao-career-path
description: "Career-path reverse planning for Gaokao volunteer decisions. Use when Codex needs to work backward from a career goal (公务员/教师/医生/电网/国企/互联网/制造业/金融/法律/铁路/能源) to suitable majors, school types, city scopes, and annual catalog verification needs. Searches current recruitment catalogs and job market data when relevant."
---

# Gaokao Career Path

## Role

Translate career goals into major, university, city, and risk-control priorities. Search current-year recruitment catalogs and job market information when the career path depends on annual lists or current hiring conditions.

---

## Workflow

### Step 1 — Identify Career Goal Type

Classify the primary career goal:

| Goal type | Example goals | Key constraints |
|-----------|--------------|-----------------|
| 公职路径 | 公务员、选调生、事业单位 | 年度招录目录；学校层次要求 |
| 教育路径 | 中学教师、高校教师 | 省/市教师编制招考条件 |
| 医疗路径 | 医生、护士、医技 | 执照要求；规培周期；家庭支持年限 |
| 行业国企 | 电网、铁路、航天、石化 | 校园招聘目标院校偏好 |
| 互联网/科技 | 软件开发、算法、产品 | 学校平台和城市影响大 |
| 制造业技术 | 工程师、技术岗 | 行业特色高校；地区分布 |
| 金融 | 银行、证券、保险 | 顶层机构竞争激烈；城市集中 |
| 法律 | 律师、法官、企业法务 | 法考依赖；学校平台影响大 |

---

### Step 2 — Map Goals to Major/School Directions

Apply known mapping patterns:

| Career goal | Suitable major clusters | School type priority |
|------------|------------------------|---------------------|
| 电网/电力国企 | 电气类、电力系统自动化、能源动力类 | 行业特色校（华电、华能系、东电、昆工等）> 地方重点 |
| 互联网/IT | 计算机类、软件工程、人工智能 | 双一流 CS 强校；城市（北上杭深）影响就业上限 |
| 公务员/选调 | 法学、汉语言、经济学、行政管理 | 985/211 对选调生有明显加成 |
| 中学教师 | 师范类专业 | 省内师范大学认可度高于外省 |
| 医生（本科） | 临床医学（5年）| 医学院平台；规培医院资源 |
| 护士 | 护理学 | 省内医学院/卫校 |
| 制造业工程师 | 机械、材料、化工、自动化 | 行业特色校；地方重点 |
| 金融从业 | 金融学、经济学、统计学 | 北上深集中；985 加成明显 |
| 矿山/资源国企 | 矿业工程、资源勘查 | 矿业特色高校（昆工、中矿大等）|

---

### Step 3 — Search Annual Catalog / Current Hiring Conditions (When Path Depends on It)

For career paths that change annually, search before advising:

| Path | What to search | Where to search |
|------|---------------|----------------|
| 省级选调生 | "[省份] [年份] 选调生报名条件 学校要求" | 省委组织部官网、省人社厅 |
| 教师编制 | "[省份/城市] [年份] 教师招聘 专业要求 学历" | 省/市教育局官网、教师招聘公告 |
| 电网校招 | "国家电网 [年份] 校园招聘 目标高校" | 国家电网招聘官网 |
| 中央企业 | "[央企名称] [年份] 校园招聘" | 企业官网招聘页面 |
| 铁路 | "中国铁路 [年份] 校园招聘 专业要求" | 12306 招聘或各铁路局招聘公告 |

State clearly: "以下信息基于[年份]年搜索结果，招录条件每年变化，最终以当年官方公告为准。"

---

### Step 4 — Flag Postgraduate Dependency

When the career path requires postgraduate study:

```
该职业路径（[路径名称]）通常需要读研：
- 头部机构（三甲医院/顶级律所/核心央企研究院）普遍要求研究生学历
- 本科直接就业通道存在但竞争力较弱

当前考生情况：
- 家庭是否支持读研：[是/否/未确认]
- 影响：[如不支持，该路径风险较高；建议优先考虑本科就业路径更稳定的专业]
```

---

### Step 5 — Output Suitable/Cautious/Unsuitable Directions

```
[职业目标] 反推专业/学校方向：

✅ 适合方向：
  - 专业：...
  - 学校类型：...
  - 城市范围：...

⚠️ 谨慎方向：
  - ...（说明为什么谨慎）

❌ 不适合方向：
  - ...（说明原因）

📋 需年度核对：
  - ...（哪些条件每年变化，需在填报前确认）
```

---

## Data Sources

See `../../shared/references/data_sources.md` — sections 5, 6, 7.

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/career_path.schema.json` | Career path output schema |
| `../../shared/references/career_path_methodology.md` | Career-path methodology |

## Boundaries

- Do not replace current-year recruitment catalog verification — always note that conditions change annually.
- Do not score admission risk or generate volunteer order.
- When annual catalog search returns no results, state this explicitly rather than assuming prior-year conditions apply.
- Do not fabricate job market data — if no reliable current data is found, state the gap.
