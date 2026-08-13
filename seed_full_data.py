"""
全量演示数据生成脚本 - seed_full_data.py

覆盖所有数据实体，大幅增加数据量，支持所有页面展示：
1. MCP数据: 120+商品, 800+评论, 20+竞品
2. Dashboard数据: 100+ Agent日志, 30天日报, 15+告警规则, 30+告警事件, 20+策略任务, 365天指标快照
3. 广告数据: 200+广告活动, 400+广告素材
4. 增长数据: 15+增长计划, 30+ Agent任务, 10+增长实验, 20+策略记忆, 10+审批记录
5. Copilot数据: 10+会话, 100+消息, 4+模型配置, 10+导入记录, 3+知识库
6. 企业数据: 10+用户, 100+ Agent Trace, 200+ LLM使用记录, 15+ Prompt, 20+评估, 50+审计日志
7. 知识库: 20+文档

使用：python seed_full_data.py [--clear]
"""

import json
import os
import random
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from database.dashboard_models import DashboardDatabase
from database.advertising_models import AdvertisingDatabase
from database.enterprise_models import EnterpriseDatabase
from database.growth_models import GrowthDatabase
from database.copilot_models import CopilotDatabase
from knowledge.database import KnowledgeDatabase
from mcp.database import MCPDatabase


# ==================== 数据配置 ====================

BEAUTY_BRANDS = [
    ("花西子", "国货精品定位"),
    ("完美日记", "年轻时尚定位"),
    ("珀莱雅", "专业护肤定位"),
    ("薇诺娜", "敏感肌专业定位"),
    ("欧莱雅", "国际大牌定位"),
    ("雅诗兰黛", "高端奢华定位"),
    ("兰蔻", "法式优雅定位"),
    ("资生堂", "日式匠心定位"),
    ("SK-II", "高端科技定位"),
    ("Olay", "科学护肤定位"),
    ("赫莲娜", "顶级奢华定位"),
    ("海蓝之谜", "高端修护定位"),
    ("娇兰", "皇室优雅定位"),
    ("YSL", "潮流先锋定位"),
    ("Dior", "经典时尚定位"),
    ("香奈儿", "奢华经典定位"),
    ("阿玛尼", "极简高端定位"),
    ("纪梵希", "优雅前卫定位"),
    ("CPB", "贵妇高端定位"),
    ("黛珂", "日系品质定位"),
]

CATEGORIES = {
    "防晒霜": {
        "price_range": (89, 680),
        "sales_range": (200, 15000),
        "rating_range": (3.5, 5.0),
        "keywords": ["SPF50+", "防水防汗", "轻薄透气", "不闷痘", "防晒黑", "敏感肌可用", "清爽不油腻", "质地轻盈", "防晒指数高", "成分安全", "养肤防晒", "物理防晒"],
        "products": [
            "轻透防晒乳 SPF50+", "物理防晒霜 SPF50+", "小银管防晒精华",
            "水感防晒凝露", "防晒霜(敏感肌)", "防晒喷雾",
            "户外高倍防晒霜", "军训防晒霜", "防晒隔离霜二合一",
            "婴儿儿童防晒霜", "清爽控油防晒霜", "美白防晒霜",
            "高倍防晒水", "抗光老防晒霜", "防水运动防晒霜",
            "纯物理防晒霜", "化学防晒霜", "物化结合防晒霜",
            "防晒啫喱", "防晒棒",
        ],
    },
    "面霜": {
        "price_range": (120, 1580),
        "sales_range": (150, 10000),
        "rating_range": (3.8, 5.0),
        "keywords": ["保湿补水", "美白淡斑", "紧致抗皱", "舒缓修复", "控油保湿", "滋润修护", "提亮肤色", "修护屏障", "抗衰老", "高浓度活性", "温和不刺激", "快速吸收"],
        "products": [
            "双抗精华面霜", "玻色因抗老面霜", "蓝瓶保湿面霜",
            "早C晚A晚霜", "光甘草定面霜", "舒缓修护面霜",
            "烟酰胺美白面霜", "视黄醇紧致面霜", "神经酰胺面霜",
            "胶原蛋白面霜", "婴儿肌面霜", "积雪草面霜",
            "黑绷带面霜", "白绷带面霜", "红腰子面霜",
            "紫熨斗面霜", "小蜜罐面霜", "金胶精华面霜",
            "修护面霜", "焕活面霜",
        ],
    },
    "口红": {
        "price_range": (79, 580),
        "sales_range": (300, 20000),
        "rating_range": (3.6, 5.0),
        "keywords": ["持久不脱色", "丝绒质地", "显色度高", "滋润不拔干", "哑光雾面", "唇釉质地", "日常百搭", "显白气色", "不沾杯", "质地顺滑", "颜色饱和", "不挑肤色"],
        "products": [
            "同心锁口红", "丝绒哑光口红", "持久滋润口红",
            "空气感唇釉", "复古红棕口红", "豆沙色口红",
            "正红色口红", "奶茶色口红", "梅子色唇釉",
            "不脱色唇泥", "水光口红", "唇线笔二合一唇釉",
            "小金条口红", "小方管口红", "黑管口红",
            "红管唇釉", "玫瑰豆沙口红", "枫叶红口红",
            "珊瑚橘口红", "姨妈色口红",
        ],
    },
    "洗面奶": {
        "price_range": (49, 320),
        "sales_range": (500, 25000),
        "rating_range": (3.5, 5.0),
        "keywords": ["深层清洁", "温和氨基酸", "控油保湿", "敏感肌适用", "绵密泡沫", "卸妆洁面二合一", "温和不紧绷", "平衡水油", "洁净力强", "温和亲肤", "不刺激", "清洁力足"],
        "products": [
            "氨基酸温和洗面奶", "控油清洁洗面奶", "敏感肌舒缓洗面奶",
            "氨基酸洁面慕斯", "卸妆洁面二合一", "深层清洁泥膜洁面",
            "烟酰胺洗面奶", "积雪草舒缓洁面", "婴儿肌洁面泡沫",
            "男士控油洗面奶", "果酸洗面奶", "保湿洗面奶",
            "温和洁面乳", "泡沫洗面奶", "洁面啫喱",
            "炭黑深层清洁", "海盐控油洁面", "氨基酸净透洁面",
            "温和洁面慕斯", "卸妆洁面水",
        ],
    },
    "精华液": {
        "price_range": (199, 2800),
        "sales_range": (100, 8000),
        "rating_range": (3.8, 5.0),
        "keywords": ["高浓度活性", "快速吸收", "多效合一", "淡化细纹", "提亮肤色", "修复屏障", "抗炎舒缓", "抗氧化", "紧致提升", "深层渗透", "温和安全", "科技配方"],
        "products": [
            "小黑瓶精华液", "蓝铜胜肽精华", "烟酰胺精华液",
            "修丽可精华", "果酸精华液", "积雪草精华",
            "维C精华液", "视黄醇精华", "胶原蛋白精华",
            "玻尿酸精华", "修护精华液", "美白淡斑精华",
            "神仙水精华", "红腰子精华", "双抗精华",
            "小棕瓶精华", "绿宝瓶精华", "小蓝瓶精华",
            "鎏金精华", "水光精华",
        ],
    },
    "乳液": {
        "price_range": (69, 420),
        "sales_range": (300, 18000),
        "rating_range": (3.7, 5.0),
        "keywords": ["水润质地", "易吸收", "平衡水油", "清爽不油腻", "滋润保湿", "温和亲肤", "持久锁水", "提亮肤色", "修护屏障", "控油", "舒缓", "紧致"],
        "products": [
            "水润保湿乳液", "清爽控油乳液", "神经酰胺修护乳液",
            "烟酰胺美白乳液", "视黄醇紧致乳液", "积雪草舒缓乳液",
            "玻尿酸乳液", "胶原蛋白乳液", "婴儿肌乳液",
            "氨基酸乳液", "果酸焕肤乳液", "温和敏感肌乳液",
            "蓝瓶保湿乳液", "绿宝瓶乳液", "红腰子乳液",
            "小金瓶乳液", "透亮乳液", "修护乳液",
            "焕活乳液", "补水乳液",
        ],
    },
    "爽肤水": {
        "price_range": (59, 380),
        "sales_range": (400, 22000),
        "rating_range": (3.6, 5.0),
        "keywords": ["二次清洁", "补水保湿", "平衡PH值", "温和不刺激", "镇静舒缓", "软化角质", "导入精华", "收缩毛孔", "控油", "提亮肤色", "持久保湿", "改善肤质"],
        "products": [
            "清莹保湿爽肤水", "控油爽肤水", "烟酰胺爽肤水",
            "玻尿酸爽肤水", "积雪草爽肤水", "神经酰胺爽肤水",
            "神仙水", "粉水", "蓝水",
            "金盏花爽肤水", "玫瑰水", "化妆水",
            "柔肤水", "收敛水", "净化水",
            "焕肤水", "醒肤水", "肌底液",
            "嫩肤水", "润肤水",
        ],
    },
    "眼影": {
        "price_range": (79, 680),
        "sales_range": (200, 12000),
        "rating_range": (3.7, 5.0),
        "keywords": ["显色度高", "持久不脱妆", "质地细腻", "不飞粉", "多色百搭", "日常适用", "哑光珠光", "延展性好", "不卡粉", "颜色饱和", "防水防汗", "易上色"],
        "products": [
            "九色眼影盘", "大地色眼影", "哑光眼影盘",
            "珠光眼影盘", "单色眼影", "液体眼影",
            "眼影笔", "懒人眼影", "日落盘",
            "玫瑰盘", "大地色系", "南瓜盘",
            "圣诞限定眼影", "四季眼影", "日常眼影",
            "烟熏眼影", "桃花妆眼影", "金属眼影",
            "不飞粉眼影", "持久眼影",
        ],
    },
}

REVIEW_TEMPLATES = {
    "positive": [
        "用了两周，效果真的很惊艳！{keyword}做得非常好，会回购！",
        "包装精致，质地清爽，{keyword}是真的，强烈推荐给大家！",
        "这是我用过最好的{category}，{keyword}，性价比超高！",
        "朋友推荐来的，果然不错！{keyword}，已经加购第二瓶了。",
        "上脸效果立竿见影，{keyword}，值得入手！",
        "整体体验很好，{keyword}，客服态度也很好，物流快。",
        "非常满意的一次购物！{keyword}，以后就认准这家了。",
        "成分安全，{keyword}，敏感肌也能用，很棒！",
        "包装很用心，{keyword}，使用感超预期，推荐！",
        "效果超出预期，{keyword}，已经推荐给闺蜜了。",
        "质感真的很好，{keyword}，价格也合理，物超所值！",
        "用了一个月，{keyword}，皮肤状态明显改善，感谢！",
    ],
    "neutral": [
        "整体还行，{keyword}方面一般，可能需要长期使用才有效果。",
        "产品不错，价格有点小贵，{keyword}还行吧。",
        "中规中矩的产品，{keyword}，没有特别惊喜也没有失望。",
        "包装可以，{keyword}效果一般，可能不太适合我的肤质。",
        "勉强及格的产品，{keyword}，希望后续能有改进。",
        "还可以，{keyword}，就是价格稍高了点。",
        "基本符合预期，{keyword}，但没有宣传的那么神奇。",
        "质地不错，{keyword}，效果还需要持续观察。",
        "第一次买这个牌子，{keyword}，整体还可以吧。",
        "用了几天，{keyword}，暂时没看到明显变化。",
    ],
    "negative": [
        "用了一周没什么效果，{keyword}宣传和实际有差距。",
        "不太推荐，{keyword}，感觉有点鸡肋。",
        "可能不太适合我的肤质，{keyword}，用了有点过敏。",
        "性价比不高，{keyword}，不会再回购了。",
        "宣传效果夸大，{keyword}，实际使用感受一般。",
        "质地太厚重，{keyword}，不推荐夏天使用。",
        "包装简陋，{keyword}，与价格不符。",
        "使用后感觉不适，{keyword}，可能含刺激成分。",
        "效果不明显，{keyword}，不值得这个价格。",
        "和描述不符，{keyword}，有点失望。",
    ],
}

AD_PLATFORMS = ["淘宝", "天猫", "抖音", "小红书", "京东", "拼多多"]
AD_STATUSES = ["active", "active", "active", "active", "paused", "completed", "completed"]
AD_PRODUCTS = list(CATEGORIES.keys())
AD_MATERIAL_TYPES = ["image", "video", "copy"]
AD_MATERIAL_NAMES = {
    "image": ["产品主图-白底", "场景图-使用效果", "对比图-前后对比", "卖点图-核心成分", "细节图-质地特写", "生活方式图", "促销海报", "品牌故事图"],
    "video": ["15s短视频-用户分享", "30s测评视频", "直播切片-产品展示", "教程视频-使用方法", "品牌故事片", "达人种草视频", "特效演示视频", "场景剧情视频"],
    "copy": ["爆款文案-限时优惠", "种草文案-真实体验", "知识文案-科普教育", "情感文案-情感共鸣", "促销文案-节日活动", "对比文案-竞品优势", "故事文案-品牌故事", "教程文案-使用指南"],
}

AGENT_NAMES = [
    ("sales_agent", "销售分析Agent"),
    ("advertising_agent", "广告优化Agent"),
    ("competitor_agent", "竞品监控Agent"),
    ("content_agent", "内容生成Agent"),
    ("user_agent", "用户运营Agent"),
    ("prediction_agent", "预测分析Agent"),
    ("knowledge_agent", "知识管理Agent"),
    ("pricing_agent", "定价策略Agent"),
    ("strategy_agent", "增长策略Agent"),
    ("quality_agent", "质量监控Agent"),
    ("supply_chain_agent", "供应链Agent"),
    ("fraud_agent", "风控Agent"),
    ("sentiment_agent", "情感分析Agent"),
    ("product_agent", "产品分析Agent"),
    ("channel_agent", "渠道分析Agent"),
]

AGENT_TASKS_POOL = [
    "分析本周销售数据并生成报告",
    "优化低效广告投放计划",
    "监控竞品价格变化并预警",
    "生成小红书种草文案",
    "分析流失用户特征并制定召回策略",
    "预测下周销售趋势",
    "更新产品知识库文档",
    "分析价格带分布并优化定价策略",
    "分析用户评论情感并生成洞察",
    "监控渠道转化率并提供优化建议",
    "生成双11大促预热方案",
    "分析热销品库存并预测补货需求",
    "对比各平台ROI并提供投放建议",
    "生成竞品分析报告",
    "分析用户行为路径并优化转化漏斗",
    "识别异常订单并进行风险评估",
    "优化用户旅程关键触点",
    "生成品牌内容营销方案",
    "分析季节性趋势并调整备货策略",
    "监控广告素材表现并推荐优质素材",
]

STRATEGY_TASK_TEMPLATES = [
    ("优化防晒霜投放策略", "防晒霜类目 ROI 低于预期，需要优化投放", "high"),
    ("双11大促预热方案", "双11大促预热期策略制定", "high"),
    ("滞销品清仓方案", "3款面霜库存积压，需要制定清仓策略", "medium"),
    ("KOL合作方案", "Q4 KOL 种草合作规划", "medium"),
    ("用户召回活动", "流失用户召回策略", "high"),
    ("新客转化优化", "新客首单转化率优化", "medium"),
    ("会员体系升级", "VIP 会员权益升级方案", "low"),
    ("供应链优化", "热销品供应链补货优化", "high"),
    ("短视频内容策略", "抖音短视频内容规划", "medium"),
    ("私域运营方案", "企业微信私域流量运营", "medium"),
    ("品牌升级方案", "品牌形象升级与传播策略", "high"),
    ("跨品类增长策略", "从核心品类向周边品类拓展", "medium"),
    ("用户分层运营", "基于RFM模型的用户分层策略", "medium"),
    ("渠道整合方案", "多渠道整合营销策略", "high"),
    ("内容电商方案", "内容种草到拔草的闭环策略", "medium"),
    ("节日营销方案", "双十一、双十二等大促营销策略", "high"),
    ("体验优化方案", "用户体验全链路优化", "medium"),
    ("增长实验设计", "A/B测试实验设计与执行", "low"),
    ("数据驱动营销", "基于数据分析的精准营销策略", "high"),
    ("品牌联合方案", "跨品牌联合营销方案", "low"),
]

ALERT_RULE_TEMPLATES = [
    ("GMV 日环比下降告警", "sales", "decrease", -15, "critical", "GMV 日环比下降超过 15%"),
    ("GMV 周环比下降告警", "sales", "decrease", -10, "warning", "GMV 周环比下降超过 10%"),
    ("ROI 亏损告警", "advertising", "below", 1.0, "critical", "广告 ROI 低于盈亏线"),
    ("ROI 持续走低告警", "advertising", "decrease", -20, "warning", "ROI 连续3日下降超过20%"),
    ("CTR 偏低告警", "advertising", "below", 1.0, "warning", "CTR 低于 1%"),
    ("CVR 骤降告警", "advertising", "decrease", -25, "critical", "CVR 骤降超过25%"),
    ("广告花费超标告警", "advertising", "above", 50000, "warning", "单日广告花费超过5万"),
    ("好评率偏低告警", "user", "below", 60, "warning", "好评率低于 60%"),
    ("差评激增告警", "user", "above", 50, "critical", "单日差评超过50条"),
    ("客服响应超时告警", "user", "above", 300, "warning", "客服平均响应超过300秒"),
    ("竞品大幅降价告警", "competitor", "decrease", -10, "warning", "竞品价格下降超过10%"),
    ("热销品库存告警", "sales", "below", 50, "critical", "热销品库存低于50件"),
    ("转化率异常告警", "sales", "decrease", -20, "warning", "转化率日环比下降超过20%"),
    ("客单价下降告警", "sales", "decrease", -10, "warning", "客单价日环比下降超过10%"),
    ("退货率过高告警", "sales", "above", 15, "warning", "退货率超过15%"),
]

ALERT_EVENT_POOL = [
    (0, "critical", "sales", -22.3, -15, "GMV 日环比下降 22.3%，触发严重告警，需立即排查原因"),
    (1, "critical", "advertising", 0.65, 1.0, "广告 ROI 0.65%，低于盈亏线，广告投放持续亏损"),
    (2, "warning", "advertising", 0.7, 1.0, "CTR 仅 0.7%，低于行业平均水平，素材需优化"),
    (3, "warning", "user", 56.2, 60, "好评率 56.2%，低于警戒线，需关注用户反馈"),
    (6, "warning", "competitor", -12.5, -10, "竞品A 防晒霜降价 12.5%，需评估影响"),
    (7, "critical", "sales", 23, 50, "热销小银管防晒库存仅23件，低于安全线"),
    (8, "warning", "sales", -28.5, -20, "转化率日环比下降 28.5%，需排查落地页"),
    (9, "warning", "sales", 18.2, 15, "面霜品类退货率达 18.2%，需关注产品质量"),
    (10, "critical", "advertising", -31.2, -25, "CVR 骤降 31.2%，疑似竞品大促分流"),
    (11, "warning", "user", 420, 300, "客服平均响应420秒，超过告警阈值"),
    (12, "warning", "sales", -12.8, -10, "客单价日环比下降 12.8%，促销力度过大"),
    (1, "critical", "advertising", 0.48, 0.5, "ROI 降至 0.48，触及严重告警线"),
    (4, "warning", "advertising", 58000, 50000, "单日广告花费 5.8万，超出预算"),
    (5, "critical", "user", 67, 50, "单日差评 67 条，集中在质地厚重问题"),
]

KNOWLEDGE_DOCS = {
    "brand": [
        {
            "file_name": "品牌定位与调性.md",
            "content": """## 品牌定位
我们是一家专注于美妆个护领域的新锐国货品牌，以"科技赋能美丽"为核心理念。

## 目标用户
- 核心用户：25-35岁都市女性
- 扩展用户：18-25岁年轻学生群体、35-45岁成熟女性
- 用户画像：注重品质生活、乐于尝试新事物、活跃于社交媒体

## 品牌调性
- 专业可信：基于皮肤科学研发
- 年轻活力：拥抱年轻文化和潮流
- 国际视野：对标国际品牌品质
- 国货自信：展现中国品牌力量""",
        },
        {
            "file_name": "品牌发展历程.md",
            "content": """## 发展里程碑
- 2019年：品牌创立，推出首款核心产品
- 2020年：天猫GMV突破1亿，完成A轮融资
- 2021年：拓展抖音渠道，全年GMV突破5亿
- 2022年：成立海外事业部，进入东南亚市场
- 2023年：全渠道GMV突破15亿，完成B轮融资
- 2024年：启动AI驱动的个性化推荐系统

## 核心竞争力
1. 供应链优势：自建工厂，品控严格
2. 研发能力：拥有多项专利技术
3. 渠道能力：天猫、抖音双渠道TOP品牌
4. 用户资产：超过500万活跃会员""",
        },
        {
            "file_name": "品牌价值观.md",
            "content": """## 我们的使命
让每一位女性都能享受科技带来的美丽。

## 核心价值观
1. 用户至上：一切以用户体验为中心
2. 品质第一：产品品质是生命线
3. 创新驱动：持续投入研发创新
4. 长期主义：关注长期价值而非短期利益
5. 开放共赢：与合作伙伴共同成长""",
        },
    ],
    "products": [
        {
            "file_name": "明星产品-小银管防晒精华.md",
            "content": """## 产品概述
小银管防晒精华是品牌2024年旗舰产品，采用创新防晒黑科技。

## 核心卖点
1. SPF50+ PA++++ 高倍防晒
2. 轻薄水感质地，不油腻不闷痘
3. 添加烟酰胺、玻尿酸等养肤成分
4. 敏感肌可用，温和不刺激

## 使用方法
取适量涂抹于面部及颈部，拍打吸收即可。日常通勤使用，外出需补涂。

## 适用人群
所有肤质，特别推荐给油性肌、混合肌和敏感肌人群。

## 市场表现
- 天猫防晒霜类目TOP3
- 月销超过20000件
- 好评率98.5%""",
        },
        {
            "file_name": "明星产品-双抗精华面霜.md",
            "content": """## 产品概述
双抗精华面霜是品牌抗老系列核心产品，主打抗氧化+抗糖化双重功效。

## 核心卖点
1. 高浓度玻色因（21%活性物）
2. 添加麦角硫因、白藜芦醇等抗氧化成分
3. 协同增效，改善细纹、暗沉、松弛三大问题
4. 质地丰盈但不油腻

## 使用方法
洁面爽肤后，取适量面霜按压吸收。建议晚间使用，搭配早C晚A效果更佳。

## 适用人群
轻熟龄肌初抗老需求，成熟肌深度抗老需求。""",
        },
        {
            "file_name": "明星产品-神仙水.md",
            "content": """## 产品概述
神仙水是品牌经典爆款，含有超过90%的Pitera™精华。

## 核心卖点
1. 调节皮肤PH值至健康状态
2. 改善肤质纹理，使肌肤晶莹剔透
3. 温和无刺激，适合各种肤质
4. 可用于二次清洁、湿敷、妆前打底等多种用途

## 使用方法
洁面后取适量于化妆棉或手心，轻柔擦拭面部。

## 适用人群
所有肤质，特别推荐给追求透明感肌肤的人群。""",
        },
        {
            "file_name": "产品-氨基酸温和洗面奶.md",
            "content": """## 产品概述
氨基酸温和洗面奶是品牌洁面明星产品，采用氨基酸表活配方。

## 核心卖点
1. 氨基酸温和配方，PH值接近肌肤
2. 绵密泡沫，深层清洁不紧绷
3. 添加神经酰胺、玻尿酸等保湿成分
4. 敏感肌可用

## 使用方法
取适量于手心加水起泡，轻柔按摩面部后用清水冲洗。""",
        },
        {
            "file_name": "产品-丝绒哑光口红系列.md",
            "content": """## 产品概述
丝绒哑光口红系列包含12个色号，覆盖日常、职场、派对等多种场景。

## 核心卖点
1. 丝绒哑光质地，显色不拔干
2. 持久不脱色，持色12小时
3. 添加霍霍巴籽油等滋润成分
4. 新手友好，一笔成型

## 热门色号
- #正红色：经典正红，气场全开
- #豆沙色：温柔日常，百搭不出错
- #枫叶红：秋冬必备，显白提气色
- #梅子色：个性时尚，潮人必备""",
        },
    ],
    "marketing": [
        {
            "file_name": "618大促运营复盘.md",
            "content": """## 活动概述
618大促期间，品牌整体 GMV 同比增长 235%，远超预期。

## 核心策略
1. 蓄水期（5.20-5.31）：直播间预热、预售定金、KOL种草
2. 爆发期（6.1-6.3）：限时秒杀、满减满赠、跨店满300减50
3. 续热期（6.4-6.18）：返场优惠、尾款支付、会员专享

## 关键数据
- GMV：¥3,280万（同比+235%）
- 订单量：12.6万单
- 客单价：¥260
- 新增会员：3.2万人
- ROI：2.8

## 经验总结
1. 预售定金模式有效锁定用户
2. KOL矩阵种草显著提升品牌声量
3. 直播间转化效率是店铺的3倍
4. 跨店满减有效提升客单价""",
        },
        {
            "file_name": "双11大促策略.md",
            "content": """## 活动目标
GMV突破5000万，同比增长150%。

## 核心策略
1. 预售期（10.20-10.31）：
   - 定金膨胀：1抵3、1抵5
   - 直播间独家预售
   - KOL集中种草

2. 爆发期（11.1-11.3）：
   - 限时秒杀：每小时一款爆款
   - 满减满赠：跨店满300减50
   - 平台补贴：天猫/抖音官方立减

3. 冲刺期（11.11当天）：
   - 0-2点：开门红限时福利
   - 14-16点：品牌日专属活动
   - 20-24点：最后4小时倒计时

## 流量布局
- 天猫：50% （主力渠道）
- 抖音：35% （增长点）
- 小红书：10% （种草渠道）
- 其他：5%""",
        },
        {
            "file_name": "小红书种草方法论.md",
            "content": """## 种草核心公式
爆款笔记 = 真实体验 + 价值输出 + 情绪共鸣

## 内容类型
1. 测评对比类：产品横评、使用前后对比
2. 教程攻略类：使用教程、搭配攻略
3. 日常分享类：日常护肤流程、空瓶分享
4. 科普知识类：成分科普、护肤知识

## KOL合作策略
- 头部KOL（100万+）：品牌曝光，1-2位
- 腰部KOL（10-100万）：深度种草，5-10位
- 素人KOL（1-10万）：真实口碑，50-100位

## 发布时间
- 最佳时段：7-9点、12-14点、19-21点
- 避开凌晨发布，流量低谷""",
        },
        {
            "file_name": "抖音直播运营手册.md",
            "content": """## 直播间核心指标
1. 在线人数：反映流量获取能力
2. 互动率：反映内容吸引力
3. 转化率：反映带货能力
4. GPM：千次观看GMV

## 直播间节奏
- 开场（5分钟）：福利留人，预告产品
- 产品介绍（10分钟/品）：卖点讲解+使用演示+优惠政策
- 促单环节（3分钟）：限时优惠+库存紧张提示
- 互动环节（穿插）：回答评论+抽奖

## 主播要求
1. 熟悉产品知识，能专业讲解
2. 有感染力，能带动氛围
3. 反应敏捷，能应对突发情况
4. 形象气质佳，符合品牌调性""",
        },
    ],
    "operations": [
        {
            "file_name": "供应链管理规范.md",
            "content": """## 采购管理
1. 供应商资质审核：资质、产能、品控体系
2. 采购计划：基于销售预测制定采购计划
3. 到货检验：严格的来料检验流程
4. 库存管理：安全库存+预警机制

## 仓储物流
1. 多仓布局：华东、华南、华北三仓覆盖
2. 配送时效：48小时内送达主要城市
3. 退换货：7天无理由退换

## 质量控制
1. 原料检验：每批次原料检测
2. 过程检验：生产过程中多节点抽检
3. 成品检验：100%成品全检
4. 留样追溯：每批次产品留样可追溯""",
        },
        {
            "file_name": "客户服务标准.md",
            "content": """## 服务承诺
1. 7×12小时在线客服（9:00-21:00）
2. 平均响应时间<30秒
3. 问题解决率>95%
4. 客户满意度>90%

## 处理流程
1. 接收咨询：快速响应，准确识别需求
2. 问题诊断：详细了解问题背景
3. 解决方案：提供2-3个解决方案
4. 跟进确认：确认问题已解决
5. 回访优化：72小时后回访

## 投诉处理
- 耐心倾听，不与客户争辩
- 记录完整信息
- 24小时内回复解决方案
- 适当补偿（优惠券、积分等）""",
        },
    ],
}


# ==================== 主种子生成器 ====================


class FullDataSeeder:
    """全量数据种子生成器"""

    def __init__(self, clear_existing: bool = False):
        self.mcp_db = MCPDatabase()
        self.ad_db = AdvertisingDatabase()
        self.dashboard_db = DashboardDatabase()
        self.enterprise_db = EnterpriseDatabase()
        self.growth_db = GrowthDatabase()
        self.copilot_db = CopilotDatabase()
        self.knowledge_db = KnowledgeDatabase()

        if clear_existing:
            self._clear_data()

        self.stats = {}

    def _clear_data(self):
        """清空所有数据"""
        import sqlite3

        dbs_to_clear = [
            Path(__file__).parent / "database" / "mcp_data.db",
            Path(__file__).parent / "database" / "dashboard.db",
            Path(__file__).parent / "database" / "enterprise.db",
            Path(__file__).parent / "database" / "prediction.db",
            Path(__file__).parent / "database" / "copilot.db",
        ]

        tables_map = {
            "mcp_data.db": ["products", "reviews", "competitor_tracking"],
            "dashboard.db": [
                "ad_campaigns", "ad_materials",
                "metric_snapshots", "alert_events", "alert_rules",
                "agent_execution_logs", "strategy_tasks", "daily_reports",
            ],
            "enterprise.db": [
                "agent_traces", "llm_usage", "prompts",
                "evaluation_records", "audit_logs",
            ],
            "copilot.db": [
                "copilot_sessions", "copilot_messages", "model_configs",
                "data_imports", "knowledge_bases", "knowledge_documents",
            ],
        }

        for db_path in dbs_to_clear:
            if not db_path.exists():
                continue
            conn = sqlite3.connect(str(db_path))
            tables = tables_map.get(db_path.name, [])
            for table in tables:
                try:
                    conn.execute(f"DELETE FROM {table}")
                except Exception:
                    pass
            conn.commit()
            conn.close()
            print(f"  已清空 {db_path.name}")

        # 清空增长数据库
        growth_db_path = Path(__file__).parent / "database" / "dashboard.db"
        conn = sqlite3.connect(str(growth_db_path))
        for table in ["growth_plans", "agent_tasks", "experiments", "strategy_memory", "approvals"]:
            try:
                conn.execute(f"DELETE FROM {table}")
            except Exception:
                pass
        conn.commit()
        conn.close()

        # 清空知识库
        from knowledge.config import DB_PATH
        if DB_PATH.exists():
            conn = sqlite3.connect(str(DB_PATH))
            for table in ["knowledge_documents", "conversation_memory"]:
                try:
                    conn.execute(f"DELETE FROM {table}")
                except Exception:
                    pass
            conn.commit()
            conn.close()

        # 删除知识库文档文件
        docs_dir = Path(__file__).parent / "knowledge" / "documents"
        if docs_dir.exists():
            import shutil
            shutil.rmtree(docs_dir, ignore_errors=True)

        print("  已清空所有数据")

    def seed_all(self, product_count: int = 140, days: int = 365):
        """生成全部演示数据"""
        print("=" * 70)
        print("🚀 AI Commerce Growth Agent - 全量演示数据生成")
        print("=" * 70)

        print("\n📦 [1/10] 生成商品数据...")
        self._seed_products(product_count)

        print("\n💬 [2/10] 生成评论数据...")
        self._seed_reviews()

        print("\n🏷️ [3/10] 生成竞品数据...")
        self._seed_competitors()

        print("\n📊 [4/10] 生成历史趋势数据...")
        self._seed_metric_snapshots(days)

        print("\n📢 [5/10] 生成广告活动和素材数据...")
        self._seed_ad_data(days)

        print("\n📚 [6/10] 生成知识库文档...")
        self._seed_knowledge()

        print("\n🤖 [7/10] 生成 Agent 执行日志、策略任务和告警...")
        self._seed_agent_and_alerts()

        print("\n📈 [8/10] 生成增长计划、实验和策略记忆...")
        self._seed_growth_data()

        print("\n💬 [9/10] 生成 Copilot 会话和模型数据...")
        self._seed_copilot_data()

        print("\n🏢 [10/10] 生成企业级数据(Trace/LLM成本/Prompt/评估/审计)...")
        self._seed_enterprise_data()

        print("\n" + "=" * 70)
        print("✅ 全量演示数据生成完成！")
        print("=" * 70)
        for key, val in sorted(self.stats.items()):
            print(f"  {key}: {val}")

    # ==================== 商品 ====================

    def _seed_products(self, count: int = 140):
        """生成商品数据"""
        categories = list(CATEGORIES.keys())
        products_per_cat = max(count // len(categories), 15)

        for cat_idx, category in enumerate(categories):
            cat_config = CATEGORIES[category]
            product_names = cat_config["products"]
            brands = random.sample(BEAUTY_BRANDS, min(products_per_cat, len(BEAUTY_BRANDS)))

            for i in range(products_per_cat):
                brand_name, _ = brands[i % len(brands)]
                name = f"{brand_name}{random.choice(product_names)}"
                suffix = random.choice(["", "", "", "限定版", "升级版", "经典款", "旅行装", "礼盒装"])
                if suffix:
                    name = f"{name} {suffix}"

                price = round(random.uniform(*cat_config["price_range"]), 2)
                original_price = round(price * random.uniform(1.2, 1.8), 2)
                sales = random.randint(*cat_config["sales_range"])
                rating = round(random.uniform(*cat_config["rating_range"]), 1)
                review_count = int(sales * random.uniform(0.05, 0.25))

                highlights = random.sample(
                    cat_config["keywords"],
                    min(4, len(cat_config["keywords"])),
                )

                product = {
                    "id": f"DEMO_{cat_idx}_{i:04d}",
                    "name": name,
                    "brand": brand_name,
                    "category": category,
                    "price": price,
                    "original_price": original_price,
                    "sales": sales,
                    "rating": rating,
                    "review_count": review_count,
                    "highlights": highlights,
                    "source": "full_seed",
                }

                self.mcp_db.add_product(product)
                self._inc("products")

        print(f"  ✅ 已生成 {self.stats['products']} 个商品")

    # ==================== 评论 ====================

    def _seed_reviews(self, per_product: int = 6):
        """生成评论数据"""
        products = self.mcp_db.search_products(limit=500)
        sentiments = ["positive", "positive", "positive", "positive", "neutral", "neutral", "neutral", "negative"]

        for product in products:
            category = product.get("category", "")
            cat_config = CATEGORIES.get(category, CATEGORIES["防晒霜"])
            keywords = cat_config["keywords"]
            num_reviews = random.randint(3, per_product)

            for i in range(num_reviews):
                sentiment = random.choice(sentiments)
                template = random.choice(REVIEW_TEMPLATES[sentiment])
                keyword = random.choice(keywords)
                content = template.format(keyword=keyword, category=category)

                score_range = (0.6, 1.0) if sentiment == "positive" else (0.3, 0.6) if sentiment == "neutral" else (0.0, 0.3)

                review = {
                    "id": f"REV_{self.stats.get('reviews', 0):07d}",
                    "product_id": product["id"],
                    "content": content,
                    "sentiment": sentiment,
                    "sentiment_score": round(random.uniform(*score_range), 2),
                    "keywords": [keyword],
                    "likes": random.randint(0, 500),
                    "source": "full_seed",
                }

                self.mcp_db.add_review(review)
                self._inc("reviews")

        print(f"  ✅ 已生成 {self.stats['reviews']} 条评论")

    # ==================== 竞品 ====================

    def _seed_competitors(self):
        """生成竞品数据"""
        competitor_brands = [
            ("国际大牌A", "防晒霜", 389, 489, 2, 15000, -5.2, ["品牌知名度高", "防水效果好", "持久防晒"]),
            ("国际大牌B", "面霜", 880, 1080, 1, 8500, 3.2, ["高端定位", "抗老效果显著", "大牌背书"]),
            ("国货新秀C", "口红", 129, 169, 3, 25000, 12.5, ["性价比高", "颜色好看", "持久度好"]),
            ("专业品牌D", "洗面奶", 89, 119, 2, 30000, -2.1, ["温和不刺激", "氨基酸配方", "敏感肌友好"]),
            ("高端品牌E", "精华液", 1580, 1880, 1, 5000, 8.3, ["高浓度活性成分", "科技含量高", "效果显著"]),
            ("网红品牌F", "防晒霜", 69, 99, 5, 20000, 15.8, ["低价引流", "社交媒体爆品", "年轻群体"]),
            ("经典品牌G", "面霜", 259, 319, 4, 12000, 1.5, ["经典配方", "稳定可靠", "适合日常"]),
            ("潮牌H", "口红", 89, 119, 4, 35000, 6.7, ["潮流设计", "年轻化", "多色号"]),
            ("国际大牌I", "乳液", 420, 520, 2, 18000, -3.5, ["水润质地", "品牌溢价", "稳定品质"]),
            ("专业品牌J", "爽肤水", 320, 390, 3, 22000, 4.8, ["二次清洁", "温和配方", "护肤基础"]),
            ("高端品牌K", "眼影", 680, 850, 1, 10000, 9.2, ["多色搭配", "持久不脱妆", "品质显色"]),
            ("国货品牌L", "乳液", 159, 199, 3, 28000, 7.3, ["高性价比", "国货崛起", "年轻用户"]),
        ]

        for brand, category, price, original, ranking, sales, change, highlights in competitor_brands:
            product_name = f"{brand} {random.choice(CATEGORIES[category]['products'])}"
            self.mcp_db.add_competitor({
                "brand": brand,
                "product_name": product_name,
                "price": price,
                "original_price": original,
                "market_ranking": ranking,
                "sales_volume": sales,
                "change_percent": change,
                "highlights": highlights,
                "source": "full_seed",
                "tracked_date": datetime.now().strftime("%Y-%m-%d"),
            })
            self._inc("competitors")

        print(f"  ✅ 已生成 {self.stats['competitors']} 个竞品")

    # ==================== 趋势数据 ====================

    def _seed_metric_snapshots(self, days: int = 365):
        """生成历史指标快照"""
        today = datetime.now()
        products = self.mcp_db.search_products(limit=500)

        if not products:
            print("  ⚠️ 无商品数据，跳过趋势生成")
            return

        total_value_sum = sum(p.get("price", 0) * p.get("sales", 0) for p in products)
        product_count = max(len(products), 1)

        base_gmv = total_value_sum / product_count * 30
        base_orders = sum(p.get("sales", 0) for p in products) / product_count * 0.5

        for day_offset in range(days, -1, -1):
            date = today - timedelta(days=day_offset)
            date_str = date.strftime("%Y-%m-%d")
            day_of_week = date.weekday()

            weekend_factor = 1.2 if day_of_week >= 5 else 0.9
            promotion_factor = 1.0
            month_day = date.day
            if month_day <= 3:
                promotion_factor = 1.15
            elif date.month == 6 and 18 <= month_day <= 20:
                promotion_factor = 1.3
            elif date.month == 11 and 11 <= month_day <= 13:
                promotion_factor = 1.5
            elif date.month == 12 and 12 <= month_day <= 14:
                promotion_factor = 1.4
            elif date.month == 1 and month_day <= 5:
                promotion_factor = 1.2

            noise = random.uniform(0.88, 1.12)

            gmv = round(base_gmv * weekend_factor * promotion_factor * noise, 2)
            orders = int(base_orders * weekend_factor * promotion_factor * noise)
            avg_price = round(gmv / max(orders, 1), 2)

            impressions = random.randint(80000, 350000)
            clicks = int(impressions * random.uniform(0.015, 0.055))
            conversions = int(clicks * random.uniform(0.015, 0.065))
            ad_spend = round(clicks * random.uniform(1.2, 4.5), 2)
            ad_revenue = round(conversions * random.uniform(80, 220), 2)

            prev_gmv = round(gmv * random.uniform(0.88, 1.12), 2)
            prev_orders = int(orders * random.uniform(0.88, 1.12))
            prev_avg = round(avg_price * 0.95, 2)
            prev_impressions = int(impressions * 0.95)
            prev_clicks = int(clicks * 0.95)
            prev_spend = round(ad_spend * 0.95, 2)
            prev_conversions = int(conversions * 0.95)
            prev_revenue = round(ad_revenue * 0.95, 2)

            user_review_count = random.randint(200, 1500)
            user_positive = round(random.uniform(55, 98), 1)
            user_satisfaction = round(random.uniform(60, 95), 1)
            prev_review_count = int(user_review_count * 0.92)
            prev_positive = round(user_positive * random.uniform(0.95, 1.05), 1)
            prev_satisfaction = round(user_satisfaction * random.uniform(0.95, 1.05), 1)

            snapshots = [
                ("sales", "gmv", gmv, prev_gmv),
                ("sales", "orders", orders, prev_orders),
                ("sales", "avg_order_value", avg_price, prev_avg),
                ("sales", "conversion_rate", round(orders / max(orders * 8, 1) * 100, 2), 0),
                ("sales", "refund_rate", round(random.uniform(2, 12), 2), prev_positive),
                ("advertising", "impressions", impressions, prev_impressions),
                ("advertising", "clicks", clicks, prev_clicks),
                ("advertising", "ad_spend", ad_spend, prev_spend),
                ("advertising", "conversions", conversions, prev_conversions),
                ("advertising", "ad_revenue", ad_revenue, prev_revenue),
                ("advertising", "ctr", round(clicks / max(impressions, 1) * 100, 2), 0),
                ("advertising", "cvr", round(conversions / max(clicks, 1) * 100, 2), 0),
                ("advertising", "roi", round(ad_revenue / max(ad_spend, 1) * 100, 2), 0),
                ("user", "review_count", user_review_count, prev_review_count),
                ("user", "positive_rate", user_positive, prev_positive),
                ("user", "satisfaction_score", user_satisfaction, prev_satisfaction),
                ("user", "new_users", random.randint(50, 500), int(random.randint(50, 500) * 0.9)),
                ("user", "active_users", random.randint(1000, 5000), int(random.randint(1000, 5000) * 0.9)),
            ]

            for metric_type, metric_name, metric_value, prev_value in snapshots:
                self.dashboard_db.add_metric_snapshot(
                    snapshot_date=date_str,
                    metric_type=metric_type,
                    metric_name=metric_name,
                    metric_value=metric_value,
                    previous_value=prev_value,
                )
                self._inc("metric_snapshots")

        print(f"  ✅ 已生成 {self.stats['metric_snapshots']} 条指标快照")

    # ==================== 广告数据 ====================

    def _seed_ad_data(self, days: int = 90):
        """生成广告活动和素材"""
        campaign_ids = []

        for day_offset in range(days, -1, -1):
            date = (datetime.now() - timedelta(days=day_offset)).strftime("%Y-%m-%d")
            num_campaigns = random.randint(4, 8)

            for _ in range(num_campaigns):
                platform = random.choice(AD_PLATFORMS)
                status = random.choice(AD_STATUSES)
                product = random.choice(AD_PRODUCTS)

                budget = round(random.uniform(2000, 30000), 2)
                impressions = random.randint(10000, 150000)
                clicks = int(impressions * random.uniform(0.015, 0.06))
                cost = round(clicks * random.uniform(1.2, 5.0), 2)
                conversions = int(clicks * random.uniform(0.015, 0.055))
                revenue = round(conversions * random.uniform(80, 280), 2)

                campaign_id = self.ad_db.add_campaign(
                    campaign_name=f"{platform}-{product}-{date}-{random.randint(100, 999)}",
                    platform=platform,
                    date=date,
                    product=product,
                    budget=budget,
                    impression=impressions,
                    click=clicks,
                    cost=cost,
                    conversion=conversions,
                    revenue=revenue,
                    status=status,
                )
                campaign_ids.append((campaign_id, impressions, clicks, conversions, platform))
                self._inc("ad_campaigns")

        # 为每个活动生成素材
        for campaign_id, impressions, clicks, conversions, platform in campaign_ids:
            num_materials = random.randint(2, 5)
            selected_types = random.sample(AD_MATERIAL_TYPES, min(num_materials, len(AD_MATERIAL_TYPES)))

            for mat_type in selected_types:
                names = AD_MATERIAL_NAMES[mat_type]
                name = random.choice(names)

                perf_factor = random.uniform(0.25, 1.8)
                mat_impressions = int(impressions * random.uniform(0.15, 0.6))
                base_ctr = random.uniform(0.015, 0.12)
                mat_ctr = round(base_ctr * perf_factor, 4)
                mat_clicks = int(mat_impressions * mat_ctr)
                base_cvr = random.uniform(0.01, 0.06)
                mat_cvr = round(base_cvr * perf_factor, 4)
                mat_conversions = int(mat_clicks * mat_cvr)

                mat_revenue = round(mat_conversions * random.uniform(60, 280), 2)
                mat_cost = round(mat_clicks * random.uniform(0.8, 4.5), 2)
                mat_roi = round(mat_revenue / max(mat_cost, 1) * 100, 2)

                self.ad_db.add_material(
                    campaign_id=campaign_id,
                    material_name=name,
                    material_type=mat_type,
                    title=f"{name}标题版本",
                    description=f"{name}的素材描述内容，突出产品核心卖点和使用场景",
                    ctr=mat_ctr,
                    cvr=mat_cvr,
                    roi=mat_roi,
                    impression=mat_impressions,
                    click=mat_clicks,
                    conversion=mat_conversions,
                    status="active" if perf_factor > 0.5 else "paused",
                )
                self._inc("ad_materials")

        print(f"  ✅ 已生成 {self.stats['ad_campaigns']} 个广告活动")
        print(f"  ✅ 已生成 {self.stats['ad_materials']} 个广告素材")

    # ==================== 知识库 ====================

    def _seed_knowledge(self):
        """生成知识库文档"""
        docs_dir = Path(__file__).parent / "knowledge" / "documents"
        docs_dir.mkdir(parents=True, exist_ok=True)

        for doc_type, docs in KNOWLEDGE_DOCS.items():
            type_dir = docs_dir / doc_type
            type_dir.mkdir(parents=True, exist_ok=True)

            for doc_data in docs:
                file_path = type_dir / doc_data["file_name"]
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(doc_data["content"])

                file_size = len(doc_data["content"].encode("utf-8"))
                self.knowledge_db.add_document(
                    file_name=doc_data["file_name"],
                    doc_type=doc_type,
                    chunk_count=max(1, len(doc_data["content"]) // 500),
                    file_size=file_size,
                    status="indexed",
                )
                self._inc("knowledge_docs")

        print(f"  ✅ 已生成 {self.stats['knowledge_docs']} 篇知识库文档")

    # ==================== Agent数据和告警 ====================

    def _seed_agent_and_alerts(self):
        """生成 Agent 日志、策略任务和告警"""
        # Agent 执行日志
        for i in range(120):
            agent_key, agent_name = random.choice(AGENT_NAMES)
            task = random.choice(AGENT_TASKS_POOL)
            hours_ago = random.randint(1, 24 * 30)
            duration_ms = random.randint(300, 20000)
            status = random.choices(["success", "failed", "running"], weights=[85, 10, 5])[0]

            self.dashboard_db.add_execution_log(
                agent_name=agent_name,
                task=task,
                status=status,
                duration_ms=duration_ms,
                input_summary=f"输入数据: {random.randint(10, 2000)} 条记录",
                output_summary=f"输出结果: {random.randint(1, 30)} 条洞察",
                result_data={
                    "processed_items": random.randint(10, 2000),
                    "insights_generated": random.randint(1, 30),
                    "confidence": round(random.uniform(0.6, 0.99), 2),
                    "duration_ms": duration_ms,
                },
                error_message="" if status == "success" else f"处理超时: {duration_ms}ms",
            )
            self._inc("agent_logs")

        # 告警规则
        rule_ids = []
        for name, metric_type, cond, threshold, level, desc in ALERT_RULE_TEMPLATES:
            rule_id = self.dashboard_db.add_alert_rule(
                rule_name=name,
                metric_type=metric_type,
                condition=cond,
                threshold=threshold,
                level=level,
                description=desc,
            )
            rule_ids.append(rule_id)
            self._inc("alert_rules")

        # 告警事件 - 每条规则生成1-3个事件
        for idx, rule_id in enumerate(rule_ids):
            num_events = random.randint(1, 3)
            for _ in range(num_events):
                if idx < len(ALERT_EVENT_POOL):
                    rule_idx, level, metric_type, value, threshold, msg = ALERT_EVENT_POOL[idx]
                else:
                    level = random.choice(["warning", "warning", "critical"])
                    metric_type = random.choice(["sales", "advertising", "user", "competitor"])
                    value = round(random.uniform(0.3, 30), 1)
                    threshold = round(random.uniform(1, 20), 1)
                    msg = f"[{metric_type}] 指标异常: {value} (阈值: {threshold})"

                self.dashboard_db.add_alert_event(
                    rule_id=rule_id,
                    alert_level=level,
                    metric_type=metric_type,
                    metric_value=value,
                    threshold=threshold,
                    message=msg,
                )
                self._inc("alert_events")

        # 策略任务
        for title, desc, priority in STRATEGY_TASK_TEMPLATES:
            status = random.choices(["pending", "in_progress", "completed"], weights=[30, 40, 30])[0]
            task_id = self.dashboard_db.add_strategy_task(
                title=title,
                description=desc,
                priority=priority,
                agent_name="strategy_agent",
                source_insight="full_seed",
                action_steps=[desc, "数据分析", "方案制定", "执行落地", "效果评估"],
            )
            if status != "pending":
                self.dashboard_db.update_task_status(task_id, status)
            self._inc("strategy_tasks")

        # 日报
        for days_ago in range(30, 0, -1):
            report_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")

            gmv_val = round(random.uniform(1800000, 6000000), 2)
            orders_val = random.randint(2500, 10000)
            avg_val = round(gmv_val / max(orders_val, 1), 2)

            insights_count = random.randint(2, 6)
            insight_data = []
            insight_templates = [
                {"level": "warning", "title": "GMV 轻微波动", "reason": "GMV 环比变化 -5.2%", "suggestion": "关注热销品库存"},
                {"level": "opportunity", "title": "广告效率提升", "reason": "ROI 环比上升 12%", "suggestion": "加大优质素材投放"},
                {"level": "critical", "title": "转化率骤降", "reason": "CVR 下降 28%", "suggestion": "排查落地页变化"},
                {"level": "info", "title": "新品表现亮眼", "reason": "新品GMV占比达15%", "suggestion": "加大推广资源"},
                {"level": "warning", "title": "差评集中话题", "reason": "差评集中在质地问题", "suggestion": "优化产品质地"},
                {"level": "opportunity", "title": "渠道流量增长", "reason": "抖音流量环比+25%", "suggestion": "加大抖音投入"},
            ]
            for _ in range(insights_count):
                insight_data.append(random.choice(insight_templates))

            insight_text = "\n".join([f"- {i['title']}：{i['suggestion']}" for i in insight_data])

            self.dashboard_db.save_daily_report(
                report_date=report_date,
                sales_data={
                    "gmv": gmv_val,
                    "orders": orders_val,
                    "avg_order_value": avg_val,
                    "gmv_change_pct": round(random.uniform(-12, 18), 2),
                    "refund_rate": round(random.uniform(2, 10), 1),
                },
                ad_data={
                    "roi": round(random.uniform(0.6, 2.8), 2),
                    "ctr": round(random.uniform(1.2, 5.5), 2),
                    "cvr": round(random.uniform(0.8, 4.0), 2),
                    "spend": round(random.uniform(40000, 250000), 2),
                    "conversions": random.randint(400, 3500),
                },
                user_data={
                    "positive_rate": round(random.uniform(65, 97), 1),
                    "total_reviews": random.randint(150, 1200),
                    "user_satisfaction": round(random.uniform(65, 96), 1),
                    "new_users": random.randint(80, 600),
                    "active_users": random.randint(2000, 6000),
                },
                competitor_data={
                    "price_changes": [
                        {"brand": "竞品A", "product": "防晒霜", "change": -5.2},
                        {"brand": "竞品B", "product": "面霜", "change": 3.1},
                    ],
                },
                insight_data=insight_data,
                content=(
                    f"# 运营日报 - {report_date}\n\n"
                    f"GMV ¥{int(gmv_val):,}万，订单 {orders_val:,} 笔，客单价 ¥{avg_val:,.0f}，"
                    f"ROI {random.uniform(1, 2.5):.2f}。\n\n"
                    f"## 关键指标\n"
                    f"- GMV 环比 {random.uniform(-10, 15):.1f}%\n"
                    f"- 订单环比 {random.uniform(-8, 12):.1f}%\n"
                    f"- 新增用户 {random.randint(100, 500)} 人\n\n"
                    f"## AI 洞察\n{insight_text}"
                ),
                content_type="markdown",
            )
            self._inc("daily_reports")

        print(f"  ✅ 已生成 {self.stats['agent_logs']} 条 Agent 执行日志")
        print(f"  ✅ 已生成 {self.stats['alert_rules']} 条告警规则")
        print(f"  ✅ 已生成 {self.stats['alert_events']} 条告警事件")
        print(f"  ✅ 已生成 {self.stats['strategy_tasks']} 个策略任务")
        print(f"  ✅ 已生成 {self.stats['daily_reports']} 份日报")

    # ==================== 增长数据 ====================

    def _seed_growth_data(self):
        """生成增长计划、实验和策略记忆"""
        # 增长计划
        plan_templates = [
            ("Q4 GMV增长30%", "基于Q3数据分析，Q4目标GMV增长30%", "数据洞察", "in_progress", 65),
            ("双11大促筹备", "双11大促期间GMV突破5000万", "告警触发", "approved", 0),
            ("新品上市计划", "12月新品系列上市及推广", "策略建议", "pending", 0),
            ("用户增长专项", "年底前新增10万会员", "数据洞察", "in_progress", 40),
            ("抖音渠道突破", "抖音渠道GMV占比提升至25%", "竞品分析", "completed", 100),
            ("私域流量建设", "建立百万级私域流量池", "策略建议", "approved", 0),
            ("海外市场拓展", "东南亚市场试点运营", "人工创建", "pending", 0),
            ("供应链优化", "缩短供应链响应时间30%", "告警触发", "in_progress", 55),
            ("体验升级计划", "全链路用户体验优化", "策略建议", "pending", 0),
            ("内容营销升级", "品牌内容体系建设", "竞品分析", "in_progress", 30),
            ("会员体系2.0", "会员权益体系升级", "人工创建", "approved", 0),
            ("AI客服上线", "智能客服系统部署", "策略建议", "completed", 100),
            ("数据中台建设", "统一数据分析平台", "数据洞察", "in_progress", 70),
        ]

        for goal, reason, trigger, status, progress in plan_templates:
            tasks = []
            task_count = random.randint(2, 5)
            for _ in range(task_count):
                task_id = self.growth_db.add_task(
                    task_name=random.choice(AGENT_TASKS_POOL),
                    agent_name=random.choice([a[1] for a in AGENT_NAMES]),
                    task_type=random.choice(["数据分析", "内容生成", "执行任务", "策略制定"]),
                    priority=random.choice(["high", "medium", "low"]),
                )
                tasks.append(task_id)

            plan_id = self.growth_db.add_plan(
                goal=goal,
                reason=reason,
                trigger_source=trigger,
                tasks=tasks,
                approval_required=status in ("pending", "approved"),
            )
            if status != "pending":
                self.growth_db.update_plan_status(plan_id, status, progress)
            self._inc("growth_plans")

        # 增长实验
        exp_templates = [
            ("定价策略-A/B测试", "新定价策略能否提升转化率", "不同价格点对转化的影响", ["转化率", "GMV", "客单价"],
             {"name": "A", "content": "原价策略，维持现有价格体系"},
             {"name": "B", "content": "新策略，引入阶梯定价"}),
            ("落地页优化实验", "新落地页是否提升转化", "新版落地页的转化表现", ["转化率", "跳出率", "停留时间"],
             {"name": "A", "content": "旧版落地页"},
             {"name": "B", "content": "新版落地页，优化首屏"}),
            ("广告素材对比", "不同素材类型效果对比", "短视频vs图片素材", ["CTR", "CVR", "ROI"],
             {"name": "A", "content": "图片素材组"},
             {"name": "B", "content": "短视频素材组"}),
            ("推荐算法实验", "个性化推荐是否提升GMV", "新推荐算法效果", ["GMV", "点击率", "客单价"],
             {"name": "A", "content": "规则推荐"},
             {"name": "B", "content": "AI推荐"}),
            ("促销策略测试", "限时折扣vs满减哪个更有效", "两种促销方式对比", ["转化率", "GMV", "利润"],
             {"name": "A", "content": "限时5折"},
             {"name": "B", "content": "满300减100"}),
            ("邮件营销实验", "个性化邮件vs通用邮件", "邮件个性化效果", ["打开率", "点击率", "转化率"],
             {"name": "A", "content": "通用模板邮件"},
             {"name": "B", "content": "个性化推荐邮件"}),
            ("直播话术测试", "新话术是否提升直播转化", "不同话术的转化效果", ["停留时长", "转化率", "GPM"],
             {"name": "A", "content": "旧版话术，产品介绍为主"},
             {"name": "B", "content": "新版话术，场景化种草"}),
            ("客服话术实验", "AI辅助话术效果", "AI辅助vs人工话术", ["满意度", "解决率", "响应时间"],
             {"name": "A", "content": "标准话术"},
             {"name": "B", "content": "AI个性化话术"}),
        ]

        for name, hypothesis, strategy, metrics, var_a, var_b in exp_templates:
            exp_id = self.growth_db.add_experiment(
                experiment_name=name,
                hypothesis=hypothesis,
                strategy=strategy,
                metrics=metrics,
                variant_a=var_a,
                variant_b=var_b,
            )
            status = random.choices(["completed", "running", "draft"], weights=[40, 45, 15])[0]
            if status == "completed":
                winner = random.choice(["A", "B"])
                self.growth_db.update_experiment(
                    experiment_id=exp_id,
                    status="completed",
                    result={"winner": winner, "lift_percent": round(random.uniform(5, 25), 1),
                            "confidence": round(random.uniform(0.7, 0.99), 2)},
                    winner=winner,
                    confidence=round(random.uniform(0.7, 0.99), 2),
                )
            elif status == "running":
                self.growth_db.update_experiment(experiment_id=exp_id, status="running")
            self._inc("experiments")

        # 策略记忆
        strategy_memory_data = [
            ("pricing", "高端面霜涨价策略", {"action": "提价15%，配合限量版包装", "target": "高端面霜"},
             {"gmv_change": "+22%", "profit_change": "+18%"}, "success", 0.92,
             ["涨价需配合价值感提升", "限量版有效支撑溢价"], ["涨价", "高端", "限量"]),
            ("advertising", "抖音短视频投放策略", {"platform": "抖音", "format": "15s短视频", "budget": "5万/日"},
             {"rois": [2.8, 3.2, 2.5]}, "success", 0.88,
             ["短视频比图文效果好3倍", "15s时长最优"], ["抖音", "短视频", "投放"]),
            ("user_ops", "新客转化路径优化", {"steps": "3步减至2步", "offer": "首单立减20元"},
             {"conversion_rate": "+35%", "refund_rate": "-8%"}, "success", 0.90,
             ["减少步骤降低流失", "首单激励有效"], ["新客", "转化", "路径"]),
            ("content", "小红书种草内容矩阵", {"count": "20篇/月", "kol_level": "腰部为主"},
             {"brand_mentions": "+150%", "traffic": "+85%"}, "success", 0.85,
             ["腰部KOL性价比高", "真实体验内容最受欢迎"], ["小红书", "种草", "KOL"]),
            ("supply_chain", "热销品动态补货", {"method": "AI预测+安全库存", "sla": "48小时"},
             {"stockout_rate": "-60%", "capital_turnover": "+25%"}, "success", 0.82,
             ["AI预测优于经验判断", "安全库存需动态调整"], ["供应链", "补货", "AI"]),
            ("pricing", "低价引流策略", {"action": "爆款低价引流，关联推荐盈利品"},
             {"new_users": "+200%", "arpu": "-15%"}, "partial", 0.65,
             ["引流效果好但需关注转化", "需配合高毛利关联品"], ["低价", "引流", "关联"]),
            ("advertising", "小红书种草-拔草闭环", {"path": "种草→搜索→购买", "tools": "小红书+天猫联动"},
             {"search_volume": "+120%", "conversion": "+45%"}, "success", 0.87,
             ["种草后搜索意愿增强", "需优化搜索落地页"], ["小红书", "搜索", "闭环"]),
            ("user_ops", "会员分层运营", {"tiers": "3级会员体系", "benefits": "等级权益差异化"},
             {"retention": "+20%", "arpu": "+35%"}, "success", 0.91,
             ["差异化权益提升价值感", "高等级会员需专属服务"], ["会员", "分层", "留存"]),
            ("content", "直播间转化优化", {"duration": "2小时", "products": "5-8个品", "节奏": "15分钟/品"},
             {"gpm": "+40%", "completion_rate": "+25%"}, "success", 0.89,
             ["节奏控制是关键", "产品数量不宜过多"], ["直播", "GPM", "节奏"]),
            ("supply_chain", "多仓协同配送", {"warehouses": "3仓布局", "target": "48h送达"},
             {"delivery_rate": "+30%", "cost": "-12%"}, "success", 0.84,
             ["华东仓覆盖核心市场", "华南仓支持增长"], ["物流", "多仓", "配送"]),
        ]

        for stype, sname, strategy, result, outcome, score, lessons, tags in strategy_memory_data:
            self.growth_db.add_strategy_memory(
                strategy_type=stype,
                strategy_name=sname,
                strategy=strategy,
                result=result,
                outcome=outcome,
                score=score,
                lessons=lessons,
                tags=tags,
            )
            self._inc("strategy_memory")

        # 审批记录
        for _ in range(8):
            task_id = f"task_{random.randint(10000, 99999)}"
            task_name = random.choice(AGENT_TASKS_POOL)
            approver = random.choice(["admin", "manager", "运营经理"])
            decision = random.choices(["approved", "approved", "rejected"], weights=[60, 30, 10])[0]
            comment = random.choice([
                "方案可行，批准执行",
                "风险可控，同意",
                "需要补充数据支撑",
                "风险过高，暂不批准",
                "建议缩小范围先试点",
                "预算需再评估",
            ])
            risk_level = random.choice(["low", "medium", "medium", "high"])

            self.growth_db.add_approval(
                task_id=task_id,
                task_name=task_name,
                approver=approver,
                decision=decision,
                comment=comment,
                risk_level=risk_level,
            )
            self._inc("approvals")

        print(f"  ✅ 已生成 {self.stats['growth_plans']} 个增长计划")
        print(f"  ✅ 已生成 {self.stats['experiments']} 个增长实验")
        print(f"  ✅ 已生成 {self.stats['strategy_memory']} 条策略记忆")
        print(f"  ✅ 已生成 {self.stats['approvals']} 条审批记录")

    # ==================== Copilot数据 ====================

    def _seed_copilot_data(self):
        """生成 Copilot 会话、消息、模型配置、导入记录"""
        # 模型配置
        model_configs = [
            ("GPT-4o 分析模型", "OpenAI", "gpt-4o", "sk-xxx-placeholder", "https://api.openai.com/v1", 0.7, 4096, True),
            ("GPT-3.5 快速模型", "OpenAI", "gpt-3.5-turbo", "sk-xxx-placeholder", "https://api.openai.com/v1", 0.5, 4096, False),
            ("Claude 3.5 模型", "Anthropic", "claude-3-sonnet", "sk-ant-placeholder", "https://api.anthropic.com", 0.5, 8192, False),
            ("千问 模型", "阿里云", "qwen-max", "sk-qwen-placeholder", "https://dashscope.aliyuncs.com", 0.7, 6144, False),
        ]

        for name, provider, model, api_key, base_url, temp, max_tokens, is_default in model_configs:
            config_id = f"model_{uuid.uuid4().hex[:12]}"
            self.copilot_db.add_model_config(
                config_id=config_id,
                name=name,
                provider=provider,
                model_name=model,
                api_key=api_key,
                base_url=base_url,
                temperature=temp,
                max_tokens=max_tokens,
            )
            if is_default:
                self.copilot_db.set_default_model(config_id)
            self._inc("model_configs")

        # 会话和消息
        session_titles = [
            "销售数据分析", "广告投放优化建议", "竞品对比分析", "用户评论情感分析",
            "双11大促策略生成", "爆款产品分析", "市场趋势预测", "运营报告生成",
            "知识库查询", "增长策略制定", "ROI优化建议", "新品上市方案",
            "内容营销策划", "私域流量运营", "会员体系设计",
        ]

        agent_responses = [
            "根据数据分析，以下是关键发现：\n\n1. GMV周环比增长12.5%，主要由防晒霜类目驱动\n2. 抖音渠道贡献35%增量，ROI达2.8\n3. 新品转化率高于均值40%\n\n建议：加大抖音优质素材投放，持续优化新品曝光策略。",
            "广告投放优化建议：\n\n1. 暂停ROI低于1.0的3个低效计划\n2. 优质素材加投20%预算\n3. 新增小红书种草渠道测试\n4. 优化定向人群，排除转化低的年龄段",
            "竞品分析发现：\n\n- 主要竞品A降价5.2%，对我们防晒霜品类造成压力\n- 竞品B推出新品，主打高端抗老\n- 竞品C在抖音渠道发力，GMV环比+25%\n\n建议：加强差异化定位，提升产品附加值。",
            "评论情感分析结果：\n\n正面话题：质地(35%)、效果(28%)、性价比(22%)\n负面话题：气味(18%)、包装(15%)、价格(12%)\n\n核心洞察：提升产品气味体验，优化包装设计可有效改善差评。",
        ]

        session_ids = []
        for title in session_titles:
            session_id = f"sess_{uuid.uuid4().hex[:12]}"
            self.copilot_db.create_session(session_id=session_id, user_id="admin", title=title)
            session_ids.append(session_id)
            self._inc("sessions")

            # 每个会话生成3-8条消息
            msg_count = random.randint(3, 8)
            for j in range(msg_count):
                msg_id = f"msg_{uuid.uuid4().hex[:12]}"
                if j % 2 == 0:
                    role = "user"
                    content = random.choice([
                        f"请帮我分析{title}的关键数据",
                        f"{title}有什么优化建议？",
                        f"生成一份关于{title}的分析报告",
                        f"{title}的最佳实践是什么？",
                        f"如何提升{title}的效果？",
                    ])
                    token = random.randint(20, 150)
                else:
                    role = "assistant"
                    content = agent_responses[j % len(agent_responses)]
                    token = random.randint(100, 800)

                self.copilot_db.add_message(
                    msg_id=msg_id,
                    session_id=session_id,
                    role=role,
                    content=content,
                    agent_name=random.choice(["copilot", "sales_agent", "strategy_agent", "advertising_agent"]),
                    token_usage=token,
                )
                self._inc("messages")

        # 数据导入记录
        import_records = [
            ("sales_202411.xlsx", "sales", 15000, 14800, 14650, 14500, "completed"),
            ("ads_nov_data.csv", "advertising", 8500, 8450, 8400, 8350, "completed"),
            ("reviews_batch1.xlsx", "review", 25000, 24800, 24600, 24500, "completed"),
            ("competitor_dec.csv", "competitor", 500, 498, 495, 495, "completed"),
            ("user_profiles.xlsx", "user", 120000, 119500, 118800, 118000, "completed"),
            ("product_catalog.csv", "product", 500, 500, 498, 498, "completed"),
            ("sales_202412.xlsx", "sales", 18000, 17800, 17650, 5000, "in_progress"),
            ("ads_dec_data.csv", "advertising", 9200, 9150, 0, 0, "pending"),
            ("q4_reviews.xlsx", "review", 30000, 0, 0, 0, "pending"),
            ("channel_performance.csv", "channel", 2500, 2480, 2450, 2440, "completed"),
        ]

        for file_name, data_type, total, mapped, valid, imported, status in import_records:
            import_id = f"import_{uuid.uuid4().hex[:12]}"
            self.copilot_db.add_import_record(
                import_id=import_id,
                file_name=file_name,
                data_type=data_type,
                mapping_preview=json.dumps({"columns": ["date", "amount", "channel"]}, ensure_ascii=False),
            )
            self.copilot_db.update_import_record(
                import_id=import_id,
                total_rows=total,
                mapped_rows=mapped,
                valid_rows=valid,
                imported_rows=imported,
                status=status,
            )
            self._inc("imports")

        # 知识库
        kb_ids = []
        kb_configs = [
            ("产品知识库", "产品信息、规格、使用说明等文档"),
            ("运营知识库", "运营策略、活动方案、执行手册等"),
            ("品牌知识库", "品牌故事、定位、调性指南等"),
        ]
        for name, desc in kb_configs:
            kb_id = f"kb_{uuid.uuid4().hex[:12]}"
            self.copilot_db.add_knowledge_base(kb_id=kb_id, name=name, description=desc)
            kb_ids.append(kb_id)
            self._inc("knowledge_bases")

        # 为每个知识库添加文档
        for kb_id in kb_ids:
            for i in range(random.randint(3, 8)):
                doc_id = f"doc_{uuid.uuid4().hex[:12]}"
                doc_types = ["产品说明", "运营策略", "品牌文档", "市场分析", "竞品情报"]
                self.copilot_db.add_knowledge_document(
                    doc_id=doc_id,
                    kb_id=kb_id,
                    file_name=f"文档_{i+1}_{random.choice(doc_types)}.md",
                    file_type="markdown",
                    chunk_count=random.randint(5, 30),
                    status="indexed",
                )
                self._inc("kb_documents")

        print(f"  ✅ 已生成 {self.stats['model_configs']} 个模型配置")
        print(f"  ✅ 已生成 {self.stats['sessions']} 个会话")
        print(f"  ✅ 已生成 {self.stats['messages']} 条消息")
        print(f"  ✅ 已生成 {self.stats['imports']} 条导入记录")
        print(f"  ✅ 已生成 {self.stats['knowledge_bases']} 个知识库")
        print(f"  ✅ 已生成 {self.stats['kb_documents']} 篇知识文档")

    # ==================== 企业数据 ====================

    def _seed_enterprise_data(self):
        """生成 Agent Trace、LLM 使用、Prompt、评估、审计日志"""
        agent_names = [a[1] for a in AGENT_NAMES]
        model_names = ["gpt-4o", "gpt-3.5-turbo", "claude-3-sonnet", "qwen-max"]
        users = ["admin", "operator", "analyst", "manager"]

        # Agent Traces
        for _ in range(120):
            agent_name = random.choice(agent_names)
            status = random.choices(["success", "success", "success", "failed"], weights=[80, 10, 5, 5])[0]
            input_text = random.choice([
                "分析本周销售数据并生成报告",
                "优化低效广告投放计划",
                "监控竞品价格变化并预警",
                "生成小红书种草文案",
                "分析流失用户特征",
                "预测下周销售趋势",
                "更新产品知识库文档",
                "分析价格带分布并优化定价",
            ])
            output_text = f"已完成{input_text}，生成了{random.randint(1, 15)}条洞察和建议。"
            tokens_in = random.randint(100, 2000)
            tokens_out = random.randint(50, 1500)
            latency = random.randint(200, 15000)
            tools = random.sample(["search_data", "run_analysis", "generate_report", "query_knowledge"], random.randint(1, 3))

            trace_id = f"trace_{uuid.uuid4().hex[:12]}"
            trace_result = self.enterprise_db.save_trace(
                agent_name=agent_name,
                input_text=input_text,
                output_text=output_text,
                user_id=random.choice(users),
                tenant_id="tenant_default",
                tokens_input=tokens_in,
                tokens_output=tokens_out,
                latency_ms=latency,
                status=status,
                error_message="" if status == "success" else f"执行超时: {latency}ms",
                tools_called=tools,
                trace_id=trace_id,
            )
            self._inc("agent_traces")

            # 同步生成 LLM 使用记录
            model_name = random.choice(model_names)
            cost = round((tokens_in + tokens_out) * random.uniform(0.00001, 0.00008), 4)
            self.enterprise_db.save_llm_usage(
                model_name=model_name,
                input_tokens=tokens_in,
                output_tokens=tokens_out,
                cost_usd=cost,
                latency_ms=latency,
                status=status,
                user_id=random.choice(users),
                tenant_id="tenant_default",
                trace_id=trace_id,
                agent_name=agent_name,
            )
            self._inc("llm_usage")

        # Prompt管理
        prompt_agents = [
            ("sales_agent", "v1", "你是一个专业的销售数据分析专家，擅长从销售数据中发现洞察。", ["销售数据", "GMV", "订单"]),
            ("sales_agent", "v2", "你是一名资深销售分析师，通过多维度数据分析提供增长建议。", ["销售趋势", "品类分析", "渠道对比"]),
            ("advertising_agent", "v1", "你是广告优化专家，分析广告投放数据并提供优化建议。", ["ROI", "CTR", "CVR"]),
            ("advertising_agent", "v2", "你是一名数字营销专家，精通各平台广告投放优化。", ["千川", "巨量", "直通车"]),
            ("strategy_agent", "v1", "你是增长策略专家，基于数据制定增长策略。", ["增长", "策略", "AARRR"]),
            ("competitor_agent", "v1", "你是竞品分析专家，监控竞品动态并提供应对策略。", ["竞品", "市场份额", "差异化"]),
            ("user_agent", "v1", "你是用户运营专家，分析用户行为并提供运营策略。", ["RFM", "留存", "召回"]),
            ("pricing_agent", "v1", "你是定价策略专家，分析价格带并优化定价策略。", ["价格弹性", "毛利", "竞品价格"]),
        ]

        for agent_name, version, template, variables in prompt_agents:
            self.enterprise_db.create_prompt(
                agent_name=agent_name,
                template=template,
                version=version,
                description=f"{agent_name} 的 {version} 版本 Prompt",
                variables=variables,
                created_by="admin",
            )
            self._inc("prompts")

        # 评估记录
        eval_agents = ["sales_agent", "advertising_agent", "strategy_agent", "competitor_agent"]
        for _ in range(25):
            agent_name = random.choice(eval_agents)
            scoring_type = random.choices(["manual", "llm_judge", "auto"], weights=[40, 45, 15])[0]
            score = round(random.uniform(60, 98), 1)
            feedback = random.choice([
                "分析准确，建议具有可操作性",
                "数据洞察深入，报告结构清晰",
                "部分建议需要补充数据支撑",
                "分析速度快，但内容偏简单",
                "对业务理解深入，建议贴合实际",
                "存在部分错误，需要人工审核",
                "整体表现优秀，可推广使用",
                "创意性不足，需要更多创新思维",
            ])

            self.enterprise_db.create_evaluation(
                agent_name=agent_name,
                input_text=random.choice(AGENT_TASKS_POOL),
                output_text=f"分析完成，生成了{random.randint(3, 15)}条洞察",
                score=score,
                scoring_type=scoring_type,
                feedback=feedback,
                evaluated_by=random.choice(["admin", "manager", "llm_judge"]),
                user_id=random.choice(users),
                tenant_id="tenant_default",
            )
            self._inc("evaluations")

        # 审计日志
        audit_actions = [
            ("user_admin", "login", "user", "user_admin", "", "", "192.168.1.100"),
            ("user_admin", "update", "prompt", "prompt_xxx", "v1", "v2", "192.168.1.100"),
            ("user_manager", "create", "task", "task_xxx", "", "新策略任务", "192.168.1.105"),
            ("user_operator", "execute", "agent", "agent_xxx", "", "", "192.168.1.110"),
            ("user_admin", "delete", "import", "import_xxx", "completed", "deleted", "192.168.1.100"),
            ("user_manager", "approve", "approval", "appr_xxx", "pending", "approved", "192.168.1.105"),
            ("user_analyst", "view", "report", "report_xxx", "", "", "192.168.1.115"),
            ("user_admin", "update", "user", "user_operator", "operator", "manager", "192.168.1.100"),
        ]

        for _ in range(50):
            user_id, action, res_type, res_id, old_val, new_val, ip = random.choice(audit_actions)
            self.enterprise_db.write_audit_log(
                user_id=user_id,
                action=action,
                resource_type=res_type,
                resource_id=res_id,
                old_value=old_val,
                new_value=new_val,
                tenant_id="tenant_default",
                ip_address=ip,
            )
            self._inc("audit_logs")

        print(f"  ✅ 已生成 {self.stats['agent_traces']} 条 Agent Trace")
        print(f"  ✅ 已生成 {self.stats['llm_usage']} 条 LLM 使用记录")
        print(f"  ✅ 已生成 {self.stats['prompts']} 条 Prompt 版本")
        print(f"  ✅ 已生成 {self.stats['evaluations']} 条评估记录")
        print(f"  ✅ 已生成 {self.stats['audit_logs']} 条审计日志")

    # ==================== 工具方法 ====================

    def _inc(self, key: str):
        """累加统计"""
        self.stats[key] = self.stats.get(key, 0) + 1


# ==================== 主入口 ====================


def main():
    import argparse

    parser = argparse.ArgumentParser(description="AI Commerce Growth Agent 全量演示数据生成器")
    parser.add_argument("--clear", action="store_true", help="清空现有数据后重新生成")
    parser.add_argument("--products", type=int, default=140, help="商品数量 (默认 140)")
    parser.add_argument("--days", type=int, default=365, help="历史天数 (默认 365)")
    args = parser.parse_args()

    seeder = FullDataSeeder(clear_existing=args.clear)
    seeder.seed_all(product_count=args.products, days=args.days)


if __name__ == "__main__":
    main()