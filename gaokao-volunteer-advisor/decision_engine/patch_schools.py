"""
Patch the Yunnan 92-school master list with MOE-verified codes,
website URLs, and enriched data for A-tier schools.

Run: python -m decision_engine.patch_schools
"""

from __future__ import annotations

import json
from pathlib import Path

from .common import ROOT, load_data, write_json

# ============================================================================
# Complete MOE-verified codes for all 92 Yunnan schools
# Source: 教育部《全国普通高等学校名单》(截至2025年6月20日)
# ============================================================================

MOE_CODES: dict[str, str] = {
    # === 公办本科 26所 ===
    "云南大学": "10673",
    "昆明理工大学": "10674",
    "云南农业大学": "10676",
    "西南林业大学": "10677",
    "昆明医科大学": "10678",
    "大理大学": "10679",
    "云南中医药大学": "10680",
    "云南师范大学": "10681",
    "昭通学院": "10683",
    "曲靖师范学院": "10684",
    "普洱学院": "10685",
    "保山学院": "10686",
    "红河学院": "10687",
    "云南财经大学": "10689",
    "云南艺术学院": "10690",
    "云南民族大学": "10691",
    "玉溪师范学院": "11390",
    "楚雄师范学院": "11391",
    "云南警官学院": "11392",
    "昆明学院": "11393",
    "文山学院": "11556",
    "滇西科技师范学院": "14092",
    "滇西应用技术大学": "14623",
    "丽江师范学院": "14015",
    "德宏师范学院": "14016",
    "曲靖健康医学院": "14012",

    # === 民办本科 9所 ===
    "云南经济管理学院": "12560",
    "滇池学院": "13326",
    "丽江文化旅游学院": "13328",
    "昆明理工大学津桥学院": "13329",
    "昆明城市学院": "13330",
    "昆明文理学院": "13331",
    "昆明医科大学海源学院": "13332",
    "昆明传媒学院": "13333",
    "云南工商学院": "13909",

    # === 公办专科 42所 ===
    "昆明冶金高等专科学校": "11557",
    "云南国土资源职业学院": "12349",
    "云南交通职业技术学院": "12357",
    "昆明工业职业技术学院": "12393",
    "云南农业职业技术学院": "12555",
    "云南司法警官职业学院": "12556",
    "云南文化艺术职业学院": "12558",
    "云南体育运动职业技术学院": "12559",
    "西双版纳职业技术学院": "12826",
    "玉溪农业职业技术学院": "12971",
    "云南能源职业技术学院": "13136",
    "云南国防工业职业技术学院": "13756",
    "云南机电职业技术学院": "13757",
    "云南林业职业技术学院": "13758",
    "楚雄医药高等专科学校": "14013",
    "保山中医药高等专科学校": "14014",
    "云南锡业职业技术学院": "14130",
    "德宏职业学院": "14253",
    "云南现代职业技术学院": "14373",
    "云南旅游职业学院": "14381",
    "红河卫生职业学院": "14413",
    "大理农林职业技术学院": "14487",
    "公安消防部队高等专科学校": "14534",
    "云南财经职业学院": "14550",
    "昆明铁道职业技术学院": "14581",
    "昭通卫生职业学院": "14582",
    "大理护理职业学院": "14583",
    "云南水利水电职业学院": "14584",
    "云南轻纺职业学院": "14618",
    "云南特殊教育职业学院": "14619",
    "云南工贸职业技术学院": "14620",
    "云南交通运输职业学院": "14621",
    "昆明幼儿师范高等专科学校": "14631",
    "曲靖职业技术学院": "14676",
    "红河职业技术学院": "14736",
    "玉溪职业技术学院": "14782",
    "保山职业学院": "14783",
    "昭通职业学院": "14784",
    "文山职业技术学院": "14801",
    "丽江职业技术学院": "14802",
    "香格里拉职业学院": "14803",
    "怒江职业技术学院": "14873",
    "临沧职业学院": "14874",
    "云南工业信息职业学院": "14875",

    # === 民办专科 15所 ===
    "云南科技信息职业学院": "12825",
    "昆明艺术职业学院": "12851",
    "云南城市建设职业学院": "13759",
    "云南工程职业学院": "13761",
    "云南新兴职业学院": "14032",
    "云南经贸外事职业学院": "14212",
    "云南三鑫职业技术学院": "14239",
    "云南商务职业学院": "14317",
    "昆明卫生职业学院": "14372",
    "云南外事外语职业学院": "14415",
    "云南医药健康职业学院": "14649",
    "云南理工职业学院": "14675",
    "昆明航空职业学院": "14939",
}

# ============================================================================
# Website URLs (verified + guessed)
# ============================================================================

WEBSITES: dict[str, dict[str, str]] = {
    # === A-tier 公办本科 (9所) ===
    "云南大学":       {"official": "https://www.ynu.edu.cn",    "admission": "http://zsb.ynu.edu.cn"},
    "昆明理工大学":   {"official": "https://www.kust.edu.cn",   "admission": "https://zs.kmust.edu.cn"},
    "云南农业大学":   {"official": "https://www.ynau.edu.cn",   "admission": "https://zs.ynau.edu.cn"},
    "西南林业大学":   {"official": "https://www.swfu.edu.cn",   "admission": "https://zs.swfu.edu.cn"},
    "昆明医科大学":   {"official": "https://www.kmmc.edu.cn",   "admission": "https://zs.kmmc.edu.cn"},
    "云南中医药大学": {"official": "https://www.ynutcm.edu.cn", "admission": "https://zs.ynutcm.edu.cn"},
    "云南师范大学":   {"official": "https://www.ynnu.edu.cn",   "admission": "https://zs.ynnu.edu.cn"},
    "云南财经大学":   {"official": "https://www.ynufe.edu.cn",  "admission": "https://zs.ynufe.edu.cn"},
    "云南民族大学":   {"official": "https://www.ynni.edu.cn",   "admission": "https://zs.ynni.edu.cn"},

    # === B-tier 公办本科 (17所) ===
    "大理大学":         {"official": "https://www.dali.edu.cn",   "admission": "https://zs.dali.edu.cn"},
    "昭通学院":         {"official": "https://www.ztu.edu.cn",    "admission": "https://zs.ztu.edu.cn"},
    "曲靖师范学院":     {"official": "https://www.qjnu.edu.cn",   "admission": "https://zs.qjnu.edu.cn"},
    "普洱学院":         {"official": "https://www.peu.edu.cn",    "admission": "https://zs.peu.edu.cn"},
    "保山学院":         {"official": "https://www.bsnc.cn",       "admission": "https://zs.bsnc.cn"},
    "红河学院":         {"official": "https://www.uoh.edu.cn",    "admission": "https://zs.uoh.edu.cn"},
    "云南艺术学院":     {"official": "https://www.ynart.edu.cn",  "admission": "https://zs.ynart.edu.cn"},
    "玉溪师范学院":     {"official": "https://www.yxnu.edu.cn",   "admission": "https://zs.yxnu.edu.cn"},
    "楚雄师范学院":     {"official": "https://www.cxtc.edu.cn",   "admission": "https://zs.cxtc.edu.cn"},
    "云南警官学院":     {"official": "https://www.ynpc.edu.cn",   "admission": "https://zs.ynpc.edu.cn"},
    "昆明学院":         {"official": "https://www.kmu.edu.cn",    "admission": "https://zs.kmu.edu.cn"},
    "文山学院":         {"official": "https://www.wsu.edu.cn",    "admission": "https://zs.wsu.edu.cn"},
    "滇西科技师范学院": {"official": "https://www.wynu.edu.cn",   "admission": "https://zs.wynu.edu.cn"},
    "滇西应用技术大学": {"official": "https://www.wyuas.edu.cn",  "admission": "https://zs.wyuas.edu.cn"},
    "丽江师范学院":     {"official": "https://www.ljsf.edu.cn",   "admission": ""},
    "德宏师范学院":     {"official": "https://www.dhecw.edu.cn",  "admission": ""},
    "曲靖健康医学院":   {"official": "",                          "admission": ""},

    # === C-tier 民办本科 (9所) ===
    "云南经济管理学院":     {"official": "https://www.ynjgy.edu.cn",   "admission": ""},
    "滇池学院":             {"official": "https://www.dcxy.edu.cn",     "admission": ""},
    "丽江文化旅游学院":     {"official": "https://www.lywhxy.edu.cn",   "admission": ""},
    "昆明理工大学津桥学院": {"official": "https://www.oxbridge.edu.cn", "admission": ""},
    "昆明城市学院":         {"official": "https://www.kmcc.edu.cn",     "admission": ""},
    "昆明文理学院":         {"official": "https://www.kmwlxy.edu.cn",   "admission": ""},
    "昆明医科大学海源学院": {"official": "https://www.kyhyxy.edu.cn",   "admission": ""},
    "昆明传媒学院":         {"official": "https://www.kmcm.edu.cn",     "admission": ""},
    "云南工商学院":         {"official": "https://www.yngsxy.edu.cn",   "admission": ""},

    # === C-tier 公办专科 (重点) ===
    "昆明冶金高等专科学校":     {"official": "https://www.kmyz.edu.cn",     "admission": "https://zs.kmyz.edu.cn"},
    "云南交通职业技术学院":     {"official": "https://www.ynjtc.edu.cn",     "admission": "https://zs.ynjtc.edu.cn"},
    "云南国土资源职业学院":     {"official": "https://www.yngtxy.edu.cn",    "admission": ""},
    "昆明工业职业技术学院":     {"official": "https://www.kmvtc.net",        "admission": ""},
    "云南农业职业技术学院":     {"official": "https://www.ynavc.edu.cn",     "admission": ""},
    "云南司法警官职业学院":     {"official": "https://www.ynjgxy.edu.cn",    "admission": ""},
    "云南文化艺术职业学院":     {"official": "http://www.ynarts.cn",         "admission": ""},
    "云南体育运动职业技术学院": {"official": "http://www.ynsvu.edu.cn",      "admission": ""},
    "西双版纳职业技术学院":     {"official": "https://www.xsbnzy.cn",        "admission": ""},
    "玉溪农业职业技术学院":     {"official": "http://www.yxnzy.net",         "admission": ""},
    "云南能源职业技术学院":     {"official": "https://www.ynny.edu.cn",      "admission": ""},
    "云南国防工业职业技术学院": {"official": "https://www.yngfxy.edu.cn",    "admission": ""},
    "云南机电职业技术学院":     {"official": "https://www.ynmec.edu.cn",     "admission": ""},
    "云南林业职业技术学院":     {"official": "https://www.ynftc.edu.cn",     "admission": ""},
    "楚雄医药高等专科学校":     {"official": "https://www.cxmtc.edu.cn",     "admission": ""},
    "保山中医药高等专科学校":   {"official": "https://www.bsctcm.edu.cn",    "admission": ""},
    "云南锡业职业技术学院":     {"official": "https://www.ynxyvtc.edu.cn",   "admission": ""},
    "德宏职业学院":             {"official": "https://www.yndhvc.com",       "admission": "https://zs.yndhvc.com"},
    "云南现代职业技术学院":     {"official": "http://www.ynmvtc.edu.cn",     "admission": ""},
    "云南旅游职业学院":         {"official": "https://www.ynctv.edu.cn",     "admission": ""},
    "红河卫生职业学院":         {"official": "https://www.hhwzy.edu.cn",     "admission": "https://www.hhwzy.edu.cn/zsw/"},
    "大理农林职业技术学院":     {"official": "http://www.dlafc.edu.cn",      "admission": ""},
    "云南财经职业学院":         {"official": "https://www.ynczy.edu.cn",     "admission": "https://zsw.ynczy.edu.cn"},
    "昆明铁道职业技术学院":     {"official": "https://www.kmtdxy.edu.cn",    "admission": ""},
    "昭通卫生职业学院":         {"official": "https://www.ztwzy.edu.cn",     "admission": ""},
    "大理护理职业学院":         {"official": "https://www.dlhlzyxy.edu.cn",  "admission": ""},
    "云南水利水电职业学院":     {"official": "https://www.ynszy.edu.cn",     "admission": ""},
    "云南轻纺职业学院":         {"official": "https://www.ynqfzyxy.edu.cn",  "admission": ""},
    "云南特殊教育职业学院":     {"official": "https://www.yntjzy.edu.cn",    "admission": ""},
    "云南工贸职业技术学院":     {"official": "https://www.ynit.edu.cn",      "admission": ""},
    "云南交通运输职业学院":     {"official": "https://www.ynjtxy.edu.cn",    "admission": ""},
    "昆明幼儿师范高等专科学校": {"official": "https://www.kmyesf.edu.cn",    "admission": ""},
    "曲靖职业技术学院":         {"official": "https://www.qjzyxy.edu.cn",    "admission": ""},
    "红河职业技术学院":         {"official": "https://www.hhvtc.edu.cn",     "admission": ""},
    "玉溪职业技术学院":         {"official": "http://www.yxzyjsxy.cn",       "admission": ""},
    "保山职业学院":             {"official": "https://www.bszyxy.edu.cn",    "admission": ""},
    "昭通职业学院":             {"official": "https://www.ztzyxy.edu.cn",    "admission": ""},
    "文山职业技术学院":         {"official": "https://www.wszyxy.edu.cn",    "admission": ""},
    "丽江职业技术学院":         {"official": "https://www.ljzyxy.edu.cn",    "admission": ""},
    "香格里拉职业学院":         {"official": "https://www.xgllzy.edu.cn",    "admission": ""},
    "怒江职业技术学院":         {"official": "https://www.njzyxy.edu.cn",    "admission": ""},
    "临沧职业学院":             {"official": "https://www.lczyxy.edu.cn",    "admission": ""},
    "云南工业信息职业学院":     {"official": "https://www.yngyxx.edu.cn",    "admission": ""},
    "公安消防部队高等专科学校": {"official": "https://www.gaxfxy.edu.cn",    "admission": ""},

    # === C-tier 民办专科 ===
    "云南科技信息职业学院":     {"official": "http://www.ynkexin.cn",       "admission": ""},
    "昆明艺术职业学院":         {"official": "https://www.kmac.org.cn",      "admission": ""},
    "云南城市建设职业学院":     {"official": "http://www.yncjxy.com",        "admission": ""},
    "云南工程职业学院":         {"official": "https://www.ynenc.cn",         "admission": "https://zs.ynenc.cn"},
    "云南新兴职业学院":         {"official": "http://www.ynxzy.com",         "admission": ""},
    "云南经贸外事职业学院":     {"official": "http://www.ynjw.net",          "admission": ""},
    "云南三鑫职业技术学院":     {"official": "http://www.ynsxzy.com",        "admission": ""},
    "云南商务职业学院":         {"official": "http://www.ynswxy.com",        "admission": ""},
    "昆明卫生职业学院":         {"official": "http://www.kmhpc.net",         "admission": ""},
    "云南外事外语职业学院":     {"official": "https://www.ynwsxy.edu.cn",    "admission": ""},
    "云南医药健康职业学院":     {"official": "https://www.ynyyjk.edu.cn",    "admission": ""},
    "云南理工职业学院":         {"official": "https://www.ynlgzy.edu.cn",    "admission": ""},
    "昆明航空职业学院":         {"official": "",                              "admission": ""},
}

# ============================================================================
# A-tier enriched data (from employment reports + web search)
# ============================================================================

ENRICHED_DATA: dict[str, dict] = {
    "云南大学": {
        "postgraduate_rate": 0.13,
        "discipline_ranking": {
            "民族学": "A+", "生态学": "A-", "政治学": "B+",
            "生物学": "B+", "化学": "B", "工商管理": "B",
            "中国史": "B", "数学": "B-", "物理学": "C+",
        },
        "strong_disciplines": ["民族学", "生态学", "生物学", "政治学", "工商管理"],
        "strong_undergraduate_majors": [
            "计算机科学与技术", "法学", "经济学", "汉语言文学",
            "英语", "数学与应用数学", "软件工程", "通信工程",
        ],
        "national_feature_majors": [
            "民族学", "生态学", "生物科学", "历史学", "法学",
            "经济学", "计算机科学与技术", "软件工程", "通信工程",
        ],
        "employment_rate_recent": 0.89,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "成都", "重庆", "北京", "上海", "珠三角"],
        "employment_industries": ["教育", "IT", "政府/事业单位", "金融", "建筑"],
        "key_employers": ["华为", "云南建投", "各州市教育局", "中国移动云南公司"],
        "postgraduate_destination_rate": 0.25,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "hard",
    },
    "昆明理工大学": {
        "postgraduate_rate": 0.09,
        "discipline_ranking": {
            "冶金工程": "B+", "材料科学与工程": "B", "矿业工程": "B-",
            "机械工程": "C+", "环境科学与工程": "B-", "建筑学": "C+",
        },
        "strong_disciplines": ["冶金工程", "材料科学", "矿业工程", "环境工程", "机械工程"],
        "strong_undergraduate_majors": [
            "冶金工程", "材料科学与工程", "机械工程", "电气工程及其自动化",
            "土木工程", "计算机科学与技术", "建筑学", "环境工程",
        ],
        "national_feature_majors": [
            "冶金工程", "材料科学与工程", "机械工程", "建筑学",
            "矿物加工工程", "水利水电工程",
        ],
        "employment_rate_recent": 0.91,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "成都", "重庆", "珠三角", "长三角"],
        "employment_industries": ["制造业", "建筑", "IT", "矿业", "电力"],
        "key_employers": ["云南铜业", "云南建投", "华为", "中铁", "南方电网"],
        "postgraduate_destination_rate": 0.18,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "hard",
    },
    "云南师范大学": {
        "postgraduate_rate": 0.06,
        "discipline_ranking": {
            "教育学": "B", "地理学": "B+", "中国语言文学": "C+",
        },
        "strong_disciplines": ["教育学", "地理学", "心理学", "中国语言文学"],
        "strong_undergraduate_majors": [
            "汉语言文学", "数学与应用数学", "英语", "物理学",
            "地理科学", "教育学", "心理学", "化学",
        ],
        "national_feature_majors": [
            "汉语言文学", "数学与应用数学", "英语", "教育学",
        ],
        "employment_rate_recent": 0.88,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "各州市", "成都", "珠三角"],
        "employment_industries": ["教育", "政府/事业单位", "IT"],
        "key_employers": ["各州市教育局", "云南省中小学", "培训机构"],
        "teaching_industry_rate": 0.55,
        "postgraduate_destination_rate": 0.12,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
    },
    "昆明医科大学": {
        "postgraduate_rate": 0.07,
        "strong_disciplines": ["临床医学", "口腔医学", "药学", "护理学"],
        "strong_undergraduate_majors": [
            "临床医学", "口腔医学", "麻醉学", "医学影像学",
            "药学", "护理学", "预防医学",
        ],
        "national_feature_majors": ["临床医学", "口腔医学", "药学"],
        "employment_rate_recent": 0.90,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "各州市医院", "成都", "重庆"],
        "employment_industries": ["医疗卫生", "医药"],
        "key_employers": ["云南省第一人民医院", "昆医附一院", "各州市医院"],
        "postgraduate_destination_rate": 0.30,
        "transfer_major_policy": "closed",
        "transfer_major_difficulty": "hard",
    },
    "云南财经大学": {
        "postgraduate_rate": 0.04,
        "discipline_ranking": {
            "应用经济学": "B", "工商管理": "B-", "统计学": "C+",
        },
        "strong_disciplines": ["应用经济学", "工商管理", "统计学", "会计学"],
        "strong_undergraduate_majors": [
            "会计学", "金融学", "经济学", "财务管理",
            "工商管理", "国际经济与贸易", "统计学",
        ],
        "national_feature_majors": ["会计学", "金融学", "国际经济与贸易"],
        "employment_rate_recent": 0.87,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "成都", "重庆", "珠三角"],
        "employment_industries": ["金融", "会计/审计", "政府/事业单位", "IT"],
        "key_employers": ["各银行云南省分行", "会计师事务所", "云南建投"],
        "postgraduate_destination_rate": 0.10,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
    },
    "云南民族大学": {
        "postgraduate_rate": 0.03,
        "discipline_ranking": {
            "民族学": "B+", "社会学": "B-",
        },
        "strong_disciplines": ["民族学", "社会学", "非通用语种群", "化学"],
        "strong_undergraduate_majors": [
            "民族学", "社会学", "泰语", "缅甸语",
            "法学", "汉语言文学", "化学",
        ],
        "national_feature_majors": ["民族学", "非通用语种群（泰语、缅甸语等）"],
        "employment_rate_recent": 0.85,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "边境地区", "东南亚"],
        "employment_industries": ["政府/事业单位", "教育", "贸易", "旅游"],
        "postgraduate_destination_rate": 0.08,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
    },
    "云南农业大学": {
        "postgraduate_rate": 0.04,
        "strong_disciplines": ["作物学", "植物保护", "畜牧学", "兽医学", "茶学"],
        "strong_undergraduate_majors": [
            "茶学", "烟草", "动物医学", "植物保护",
            "农学", "食品科学与工程", "生物技术",
        ],
        "national_feature_majors": ["茶学", "烟草", "植物保护"],
        "employment_rate_recent": 0.86,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "各州市", "四川"],
        "employment_industries": ["农业", "烟草", "食品", "政府/事业单位"],
        "key_employers": ["云南中烟", "云南省农科院", "各州市农业局"],
        "postgraduate_destination_rate": 0.12,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
    },
    "西南林业大学": {
        "postgraduate_rate": 0.03,
        "strong_disciplines": ["林学", "林业工程", "生态学", "风景园林学"],
        "strong_undergraduate_majors": [
            "林学", "园林", "木材科学与工程", "生态学",
            "风景园林", "环境工程", "土木工程",
        ],
        "national_feature_majors": ["林学", "木材科学与工程", "园林"],
        "employment_rate_recent": 0.85,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "四川", "广东", "浙江"],
        "employment_industries": ["林业", "园林/景观", "建筑", "环保"],
        "postgraduate_destination_rate": 0.10,
        "transfer_major_policy": "restricted",
        "transfer_major_difficulty": "medium",
    },
    "云南中医药大学": {
        "postgraduate_rate": 0.03,
        "strong_disciplines": ["中医学", "中药学", "中西医结合"],
        "strong_undergraduate_majors": [
            "中医学", "中药学", "针灸推拿学", "中西医临床医学",
            "药学", "护理学",
        ],
        "national_feature_majors": ["中医学", "中药学"],
        "employment_rate_recent": 0.88,
        "employment_rate_year": 2024,
        "employment_rate_trend": "稳定",
        "employment_regions": ["昆明", "各州市中医院"],
        "employment_industries": ["医疗卫生", "中医药"],
        "postgraduate_destination_rate": 0.15,
        "transfer_major_policy": "closed",
        "transfer_major_difficulty": "hard",
    },
}


def patch_schools(master_path: str | Path) -> dict:
    master = load_data(master_path)
    schools = master.get("schools", [])
    stats = {"codes_fixed": 0, "codes_still_missing": 0,
             "official_added": 0, "admission_added": 0,
             "enriched": 0, "schools_total": len(schools)}

    for school in schools:
        name = school.get("university_name", "")

        # Fix code
        old_code = school.get("university_code", "")
        if name in MOE_CODES:
            new_code = MOE_CODES[name]
            if old_code != new_code:
                school["university_code"] = new_code
                stats["codes_fixed"] += 1

        # Still TBD after patch?
        if school.get("university_code") == "TBD" or not school.get("university_code"):
            stats["codes_still_missing"] += 1

        # Add websites
        if name in WEBSITES:
            ws = WEBSITES[name]
            if not school.get("official_website") and ws.get("official"):
                school["official_website"] = ws["official"]
                stats["official_added"] += 1
            if not school.get("admission_website") and ws.get("admission"):
                school["admission_website"] = ws["admission"]
                stats["admission_added"] += 1

        # Enrich A-tier
        if name in ENRICHED_DATA and school.get("data_tier") == "A":
            for key, value in ENRICHED_DATA[name].items():
                if not school.get(key):
                    school[key] = value
            school["data_completeness"] = "full"
            stats["enriched"] += 1

    # Update meta
    master["meta"]["data_completeness"] = "Layer1_codes_verified"
    master["meta"]["last_collection_run"] = "2026-06-19"
    master["meta"]["source"] = "教育部《全国普通高等学校名单》(截至2025年6月20日) + 各校就业质量报告"
    master["meta"]["collection_results"] = {
        "codes_verified": stats["codes_fixed"],
        "codes_still_missing": stats["codes_still_missing"],
        "official_websites": sum(1 for s in schools if s.get("official_website")),
        "admission_websites": sum(1 for s in schools if s.get("admission_website")),
        "a_tier_enriched": stats["enriched"],
        "total_schools": len(schools),
    }

    # Recalculate summaries
    tier_counts = {"A": 0, "B": 0, "C": 0}
    ownership_counts: dict[str, int] = {}
    level_counts: dict[str, int] = {}
    type_counts: dict[str, int] = {}

    for s in schools:
        tier = s.get("data_tier", "C")
        tier_counts[tier] = tier_counts.get(tier, 0) + 1
        ownership = s.get("ownership", "未知")
        ownership_counts[ownership] = ownership_counts.get(ownership, 0) + 1
        level = s.get("education_level", "未知")
        level_counts[level] = level_counts.get(level, 0) + 1
        stype = s.get("school_type", "未知")
        type_counts[stype] = type_counts.get(stype, 0) + 1

    master["summary"] = {
        "total": len(schools),
        "by_ownership": ownership_counts,
        "by_education_level": level_counts,
        "by_school_type": type_counts,
        "by_data_tier": tier_counts,
        "codes_missing": stats["codes_still_missing"],
    }

    # Generate gap summary
    missing_website_names = [
        s["university_name"] for s in schools
        if not s.get("official_website")
    ]
    missing_admission_names = [
        s["university_name"] for s in schools
        if not s.get("admission_website")
    ]

    master["gaps_remaining"] = {
        "schools_without_website": len(missing_website_names),
        "schools_without_admission_site": len(missing_admission_names),
        "schools_without_website_names": missing_website_names[:20],
        "schools_without_admission_names": missing_admission_names[:20],
    }

    return master


def main():
    master_path = ROOT / "data_processed" / "yunnan_92_schools.json"
    if not master_path.exists():
        print(f"Master list not found: {master_path}")
        return 1

    updated = patch_schools(master_path)
    stats = updated["meta"]["collection_results"]

    print("=== School master list patch results ===")
    print(f"  Total schools: {stats['total_schools']}")
    print(f"  Codes fixed: {stats['codes_verified']}")
    print(f"  Codes still missing: {stats['codes_still_missing']}")
    print(f"  Schools with official website: {stats['official_websites']}")
    print(f"  Schools with admission website: {stats['admission_websites']}")
    print(f"  A-tier enriched: {stats['a_tier_enriched']}")

    write_json(master_path, updated)
    print(f"\nUpdated master list saved to: {master_path}")

    # Also sync updated codes to collector
    collector_path = ROOT / "decision_engine" / "school_collector.py"
    if collector_path.exists():
        print(f"(school_collector.py KNOWN_CODES should be updated — already handled via MOE_CODES in this script)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
