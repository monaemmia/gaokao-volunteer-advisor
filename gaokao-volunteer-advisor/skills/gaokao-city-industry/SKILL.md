---
name: gaokao-city-industry
description: "City industry and regional opportunity analysis for Gaokao planning. Use when Codex needs to assess whether a city supports a candidate's major and career path, compare city industry fit, internship resources, employer density, living cost, 留城/回省 strategy, and regional recognition. Searches current job market data and city industry profiles rather than relying on static knowledge."
---

# Gaokao City Industry

## Role

Assess city and regional fit for a candidate's major and career direction. Output feeds the `city_industry_fit` dimension in `gaokao-fit-scorer`. Search current job market data when specific city-industry claims need to be verified.

---

## Workflow

### Step 1 — Identify Analysis Target

From candidate profile:
- `preferred_cities` — cities the candidate prefers
- `family_constraints.must_near_home` — whether staying in or returning to home province is required
- `career_goals` — what industry/employer type the candidate is targeting

---

### Step 2 — Assess City × Major Fit

Apply the following framework, supplementing with search when needed:

| Major cluster | Strong city types | Signals to verify online |
|--------------|------------------|-------------------------|
| 计算机/互联网 | 北京、上海、杭州、深圳、成都 | BOSS直聘/智联该城市相关岗位数量 |
| 电气/电力 | 省会城市（国家电网覆盖广）| 国网/南网在该城市的分支机构 |
| 金融 | 北京、上海、深圳 | 证券、银行总部/区域中心分布 |
| 医疗 | 省会三甲医院所在地 | 搜索"[城市] 三甲医院 [科室] 招聘" |
| 能源/化工 | 资源产区（四川盆地、西北、云贵）| 搜索"[城市/省份] [行业] 企业分布" |
| 制造业 | 长三角、珠三角、成渝、武汉城市圈 | 搜索"[城市] 制造业 主导产业" |
| 矿业/资源 | 云南、贵州、四川、内蒙古、新疆 | 搜索"[省份] 矿业 国企" |

---

### Step 3 — Search When Specific Claims Needed

When the candidate asks about a specific city or when city claims need to be current:

**Employer density search:**
- Go to BOSS直聘或智联招聘，搜索"[专业相关职位] [城市]"，观察岗位数量
- Search: "[城市] [行业] 就业机会" 或 "[城市] [行业] 企业聚集"

**City industry profile search:**
- Search: "[城市] [年份] 主导产业" 或 "[城市] 十四五 产业规划"
- Provincial/city government websites often publish industry development plans

**Living cost:**
- Do not assert specific numbers — note that living costs vary significantly and the candidate should research via housing platforms or official statistics if needed.

---

### Step 4 — Apply 留城/回省 Analysis

When `must_near_home` is True or the candidate is considering out-of-province schools:

```
留城 vs 回省分析：

目标城市：[城市]
考生家乡省份：[省份]

留城条件：
- 该城市[行业]岗位密度：[高/中/低]（基于搜索结果）
- 就业上限：[说明]
- 留城生活成本：[高/中/低]

回省条件：
- 在[省份]，[行业]主要集中在[城市]
- 省属国企/政府机构对本省院校的认可度：[说明]
- 回省路径的职业天花板：[说明]

建议：
- [基于候选人具体情况的判断]
```

---

### Step 5 — Output City Fit Assessment

```
城市适配评估：

✅ 推荐城市范围：
  - [城市]：[原因，含具体数据支撑]

⚠️ 可接受但有限制：
  - [城市]：[原因]

❌ 不推荐（对该专业/目标）：
  - [城市]：[原因]

city_industry_fit 维度输入：
- city_match_reason: [说明]
- regional_employer_density: high / medium / low
- 留城_feasibility: high / medium / low / not_applicable
- 回省_recognition: [是否认可外省院校]
```

---

## Data Sources

See `../../shared/references/data_sources.md` — section 7 (城市产业与就业环境).

## Shared Resources

| File | Purpose |
|------|---------|
| `../../shared/schemas/city_profile.schema.json` | City industry profile output schema |
| `../../shared/references/city_industry_methodology.md` | City-industry methodology |

## Boundaries

- Do not generate final volunteer order or admission risk.
- City fit is one of 8 dimensions — do not let it override hard-filter exclusions.
- Do not assert city job market data without a search basis; state "based on [search result/source]" for specific claims.
- Do not generate living cost figures without a reliable current source.
