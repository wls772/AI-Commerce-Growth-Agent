"""
演示数据种子脚本 - seed_data.py

生成完整的演示数据，包括：
1. 60+ 商品（5大美妆品类，真实品牌）
2. 300+ 评论（带情感分析）
3. 90 天历史趋势数据（GMV/订单/广告等）
4. 广告投放活动（4大平台）
5. 竞品跟踪数据
6. 知识库文档（写入文件并注册）
7. Agent 执行日志
8. 策略任务和日报

使用：python seed_data.py [--clear] [--products N] [--days N]
"""

import json
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from database.dashboard_models import DashboardDatabase
from database.advertising_models import AdvertisingDatabase
from database.enterprise_models import EnterpriseDatabase
from mcp.database import MCPDatabase
from knowledge.database import KnowledgeDatabase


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
]

CATEGORIES = {
    "防晒霜": {
        "price_range": (89, 359),
        "sales_range": (200, 8000),
        "rating_range": (3.8, 5.0),
        "keywords": ["SPF50+", "防水防汗", "轻薄透气", "不闷痘", "防晒黑", "敏感肌可用", "清爽不油腻", "质地轻盈"],
        "products": [
            "轻透防晒乳 SPF50+", "物理防晒霜 SPF50+", "小银管防晒精华",
            "水感防晒凝露", "防晒霜(敏感肌)", "防晒喷雾",
            "户外高倍防晒霜", "军训防晒霜", "防晒隔离霜二合一",
            "婴儿儿童防晒霜", "清爽控油防晒霜", "美白防晒霜",
        ],
    },
    "面霜": {
        "price_range": (120, 680),
        "sales_range": (150, 6000),
        "rating_range": (3.9, 5.0),
        "keywords": ["保湿补水", "美白淡斑", "紧致抗皱", "舒缓修复", "控油保湿", "滋润修护", "提亮肤色", "修护屏障"],
        "products": [
            "双抗精华面霜", "玻色因抗老面霜", "蓝瓶保湿面霜",
            "早C晚A晚霜", "光甘草定面霜", "舒缓修护面霜",
            "烟酰胺美白面霜", "视黄醇紧致面霜", "神经酰胺面霜",
            "胶原蛋白面霜", "婴儿肌面霜", "积雪草面霜",
        ],
    },
    "口红": {
        "price_range": (79, 450),
        "sales_range": (300, 12000),
        "rating_range": (3.7, 5.0),
        "keywords": ["持久不脱色", "丝绒质地", "显色度高", "滋润不拔干", "哑光雾面", "唇釉质地", "日常百搭", "显白气色"],
        "products": [
            "同心锁口红", "丝绒哑光口红", "持久滋润口红",
            "空气感唇釉", "复古红棕口红", "豆沙色口红",
            "正红色口红", "奶茶色口红", "梅子色唇釉",
            "不脱色唇泥", "水光口红", "唇线笔二合一唇釉",
        ],
    },
    "洗面奶": {
        "price_range": (49, 220),
        "sales_range": (500, 15000),
        "rating_range": (3.6, 5.0),
        "keywords": ["深层清洁", "温和氨基酸", "控油保湿", "敏感肌适用", "绵密泡沫", "卸妆洁面二合一", "温和不紧绷", "平衡水油"],
        "products": [
            "氨基酸温和洗面奶", "控油清洁洗面奶", "敏感肌舒缓洗面奶",
            "氨基酸洁面慕斯", "卸妆洁面二合一", "深层清洁泥膜洁面",
            "烟酰胺洗面奶", "积雪草舒缓洁面", "婴儿肌洁面泡沫",
            "男士控油洗面奶", "果酸洗面奶", "保湿洗面奶",
        ],
    },
    "精华液": {
        "price_range": (199, 1200),
        "sales_range": (100, 4000),
        "rating_range": (3.9, 5.0),
        "keywords": ["高浓度活性", "快速吸收", "多效合一", "淡化细纹", "提亮肤色", "修复屏障", "抗炎舒缓", "抗氧化"],
        "products": [
            "小黑瓶精华液", "蓝铜胜肽精华", "烟酰胺精华液",
            "修丽可精华", "果酸精华液", "积雪草精华",
            "维C精华液", "视黄醇精华", "胶原蛋白精华",
            "玻尿酸精华", "修护精华液", "美白淡斑精华",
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
    ],
    "neutral": [
        "整体还行，{keyword}方面一般，可能需要长期使用才有效果。",
        "产品不错，价格有点小贵，{keyword}还行吧。",
        "中规中矩的产品，{keyword}，没有特别惊喜也没有失望。",
        "包装可以，{keyword}效果一般，可能不太适合我的肤质。",
        "勉强及格的产品，{keyword}，希望后续能有改进。",
        "还可以，{keyword}，就是价格稍高了点。",
    ],
    "negative": [
        "用了一周没什么效果，{keyword}宣传和实际有差距。",
        "不太推荐，{keyword}，感觉有点鸡肋。",
        "可能不太适合我的肤质，{keyword}，用了有点过敏。",
        "性价比不高，{keyword}，不会再回购了。",
        "宣传效果夸大，{keyword}，实际使用感受一般。",
        "质地太厚重，{keyword}，不推荐夏天使用。",
    ],
}

COMPETITOR_DATA = [
    {"brand": "国际大牌A", "category": "防晒霜", "price": 389, "original_price": 489, "market_ranking": 2, "sales_volume": 15000, "change_percent": -5.2, "highlights": ["品牌知名度高", "防水效果好", "持久防晒"]},
    {"brand": "国际大牌B", "category": "面霜", "price": 880, "original_price": 1080, "market_ranking": 1, "sales_volume": 8500, "change_percent": 3.2, "highlights": ["高端定位", "抗老效果显著", "大牌背书"]},
    {"brand": "国货新秀C", "category": "口红", "price": 129, "original_price": 169, "market_ranking": 3, "sales_volume": 25000, "change_percent": 12.5, "highlights": ["性价比高", "颜色好看", "持久度好"]},
    {"brand": "专业品牌D", "category": "洗面奶", "price": 89, "original_price": 119, "market_ranking": 2, "sales_volume": 30000, "change_percent": -2.1, "highlights": ["温和不刺激", "氨基酸配方", "敏感肌友好"]},
    {"brand": "高端品牌E", "category": "精华液", "price": 1580, "original_price": 1880, "market_ranking": 1, "sales_volume": 5000, "change_percent": 8.3, "highlights": ["高浓度活性成分", "科技含量高", "效果显著"]},
    {"brand": "网红品牌F", "category": "防晒霜", "price": 69, "original_price": 99, "market_ranking": 5, "sales_volume": 20000, "change_percent": 15.8, "highlights": ["低价引流", "社交媒体爆品", "年轻群体"]},
    {"brand": "经典品牌G", "category": "面霜", "price": 259, "original_price": 319, "market_ranking": 4, "sales_volume": 12000, "change_percent": 1.5, "highlights": ["经典配方", "稳定可靠", "适合日常"]},
    {"brand": "潮牌H", "category": "口红", "price": 89, "original_price": 119, "market_ranking": 4, "sales_volume": 35000, "change_percent": 6.7, "highlights": ["潮流设计", "年轻化", "多色号"]},
]

AD_PLATFORMS = ["淘宝", "天猫", "抖音", "小红书"]
AD_STATUSES = ["active", "active", "active", "paused", "completed"]
AD_PRODUCTS = ["防晒霜", "面霜", "口红", "洗面奶", "精华液"]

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
所有肤质，特别推荐给油性肌、混合肌和敏感肌人群。""",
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
    ],
}


# ==================== 种子生成器 ====================


class DemoDataSeeder:
    """演示数据种子生成器"""

    def __init__(self, clear_existing: bool = False):
        self.mcp_db = MCPDatabase()
        self.ad_db = AdvertisingDatabase()
        self.dashboard_db = DashboardDatabase()
        self.enterprise_db = EnterpriseDatabase()
        self.knowledge_db = KnowledgeDatabase()

        if clear_existing:
            self._clear_data()

        self.stats = {
            "products": 0,
            "reviews": 0,
            "competitors": 0,
            "ad_campaigns": 0,
            "snapshots": 0,
            "knowledge_docs": 0,
            "agent_logs": 0,
            "strategy_tasks": 0,
            "daily_reports": 0,
        }

    def _clear_data(self):
        """清空现有数据"""
        from knowledge.config import DB_PATH

        import sqlite3

        # 清空 MCP 数据
        mcp_db_path = Path(__file__).parent / "database" / "mcp_data.db"
        if mcp_db_path.exists():
            conn = sqlite3.connect(str(mcp_db_path))
            for table in ["products", "reviews", "competitor_tracking", "data_sync_logs"]:
                conn.execute(f"DELETE FROM {table}")
            conn.commit()
            conn.close()
            print("  已清空 MCP 数据")

        # 清空 Dashboard/广告/知识库 数据
        if DB_PATH.exists():
            conn = sqlite3.connect(str(DB_PATH))
            for table in [
                "ad_campaigns", "ad_materials",
                "metric_snapshots", "alert_events", "alert_rules",
                "agent_execution_logs", "strategy_tasks", "daily_reports",
                "knowledge_documents",
            ]:
                try:
                    conn.execute(f"DELETE FROM {table}")
                except Exception:
                    pass
            conn.commit()
            conn.close()
            print("  已清空核心数据")

    def seed_all(self, product_count: int = 60, days: int = 90):
        """生成全部演示数据"""
        print("=" * 60)
        print("🚀 AI Commerce Growth Agent - 演示数据生成")
        print("=" * 60)

        print("\n📦 [1/8] 生成商品数据...")
        self._seed_products(product_count)

        print("\n💬 [2/8] 生成评论数据...")
        self._seed_reviews()

        print("\n🏷️ [3/8] 生成竞品数据...")
        self._seed_competitors()

        print("\n📊 [4/8] 生成历史趋势数据...")
        self._seed_metric_snapshots(days)

        print("\n📢 [5/8] 生成广告活动数据...")
        self._seed_ad_campaigns(days)

        print("\n📚 [6/8] 生成知识库文档...")
        self._seed_knowledge()

        print("\n🤖 [7/8] 生成 Agent 执行日志和策略任务...")
        self._seed_agent_data()

        print("\n📋 [8/8] 生成日报和告警...")
        self._seed_reports_and_alerts()

        print("\n" + "=" * 60)
        print("✅ 演示数据生成完成！")
        print("=" * 60)
        for key, val in self.stats.items():
            print(f"  {key}: {val}")

    # ==================== 商品 ====================

    def _seed_products(self, count: int = 60):
        """生成商品数据"""
        categories = list(CATEGORIES.keys())
        products_per_cat = max(count // len(categories), 10)

        for cat_idx, category in enumerate(categories):
            cat_config = CATEGORIES[category]
            product_names = cat_config["products"]

            for i in range(products_per_cat):
                brand_name, _ = random.choice(BEAUTY_BRANDS)
                name = f"{brand_name}{random.choice(product_names)}"

                price = round(random.uniform(*cat_config["price_range"]), 2)
                original_price = round(price * random.uniform(1.2, 1.5), 2)
                sales = random.randint(*cat_config["sales_range"])
                rating = round(random.uniform(*cat_config["rating_range"]), 1)
                review_count = int(sales * random.uniform(0.05, 0.2))

                highlights = random.sample(
                    cat_config["keywords"],
                    min(3, len(cat_config["keywords"])),
                )

                product = {
                    "id": f"DEMO_{cat_idx}_{i:03d}",
                    "name": name,
                    "brand": brand_name,
                    "category": category,
                    "price": price,
                    "original_price": original_price,
                    "sales": sales,
                    "rating": rating,
                    "review_count": review_count,
                    "highlights": highlights,
                    "source": "demo_seed",
                }

                self.mcp_db.add_product(product)
                self.stats["products"] += 1

        print(f"  ✅ 已生成 {self.stats['products']} 个商品")

    # ==================== 评论 ====================

    def _seed_reviews(self, per_product: int = 5):
        """生成评论数据"""
        products = self.mcp_db.search_products(limit=100)
        sentiments = ["positive", "positive", "positive", "neutral", "neutral", "negative"]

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

                review = {
                    "id": f"REV_{self.stats['reviews']:06d}",
                    "product_id": product["id"],
                    "content": content,
                    "sentiment": sentiment,
                    "sentiment_score": round(
                        random.uniform(0.6, 1.0)
                        if sentiment == "positive"
                        else random.uniform(0.3, 0.6)
                        if sentiment == "neutral"
                        else random.uniform(0.0, 0.3),
                        2,
                    ),
                    "keywords": [keyword],
                    "likes": random.randint(0, 200),
                    "source": "demo_seed",
                }

                self.mcp_db.add_review(review)
                self.stats["reviews"] += 1

        print(f"  ✅ 已生成 {self.stats['reviews']} 条评论")

    # ==================== 竞品 ====================

    def _seed_competitors(self):
        """生成竞品数据"""
        for comp in COMPETITOR_DATA:
            competitor = {
                "brand": comp["brand"],
                "product_name": f"{comp['brand']} {random.choice(CATEGORIES[comp['category']]['products'])}",
                "price": comp["price"],
                "original_price": comp["original_price"],
                "market_ranking": comp["market_ranking"],
                "sales_volume": comp["sales_volume"],
                "change_percent": comp["change_percent"],
                "highlights": comp["highlights"],
                "source": "demo_seed",
                "tracked_date": datetime.now().strftime("%Y-%m-%d"),
            }
            self.mcp_db.add_competitor(competitor)
            self.stats["competitors"] += 1

        print(f"  ✅ 已生成 {self.stats['competitors']} 个竞品")

    # ==================== 趋势数据 ====================

    def _seed_metric_snapshots(self, days: int = 90):
        """生成历史指标快照"""
        today = datetime.now()
        products = self.mcp_db.search_products(limit=100)

        if not products:
            print("  ⚠️ 无商品数据，跳过趋势生成")
            return

        base_gmv = sum(p.get("price", 0) * p.get("sales", 0) for p in products) / max(len(products), 1) * 30
        base_orders = sum(p.get("sales", 0) for p in products) / max(len(products), 1) * 0.5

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

            noise = random.uniform(0.9, 1.1)

            gmv = round(base_gmv * weekend_factor * promotion_factor * noise, 2)
            orders = int(base_orders * weekend_factor * promotion_factor * noise)
            avg_price = round(gmv / max(orders, 1), 2)

            impressions = random.randint(80000, 200000)
            clicks = int(impressions * random.uniform(0.02, 0.05))
            conversions = int(clicks * random.uniform(0.02, 0.06))
            ad_spend = round(clicks * random.uniform(1.5, 4.0), 2)
            ad_revenue = round(conversions * random.uniform(80, 200), 2)

            prev_gmv = round(gmv * random.uniform(0.9, 1.1), 2)
            prev_orders = int(orders * random.uniform(0.9, 1.1))
            prev_avg = round(avg_price * 0.95, 2)
            prev_impressions = int(impressions * 0.95)
            prev_clicks = int(clicks * 0.95)
            prev_spend = round(ad_spend * 0.95, 2)
            prev_conversions = int(conversions * 0.95)
            prev_revenue = round(ad_revenue * 0.95, 2)

            snapshots = [
                ("sales", "gmv", gmv, prev_gmv),
                ("sales", "orders", orders, prev_orders),
                ("sales", "avg_order_value", avg_price, prev_avg),
                ("sales", "conversion_rate", round(orders / max(orders * 8, 1) * 100, 2), 0),
                ("advertising", "impressions", impressions, prev_impressions),
                ("advertising", "clicks", clicks, prev_clicks),
                ("advertising", "ad_spend", ad_spend, prev_spend),
                ("advertising", "conversions", conversions, prev_conversions),
                ("advertising", "ad_revenue", ad_revenue, prev_revenue),
                ("advertising", "ctr", round(clicks / max(impressions, 1) * 100, 2), 0),
                ("advertising", "cvr", round(conversions / max(clicks, 1) * 100, 2), 0),
                ("advertising", "roi", round(ad_revenue / max(ad_spend, 1) * 100, 2), 0),
            ]

            for metric_type, metric_name, metric_value, prev_value in snapshots:
                self.dashboard_db.add_metric_snapshot(
                    snapshot_date=date_str,
                    metric_type=metric_type,
                    metric_name=metric_name,
                    metric_value=metric_value,
                    previous_value=prev_value,
                )
                self.stats["snapshots"] += 1

        print(f"  ✅ 已生成 {self.stats['snapshots']} 条指标快照")

    # ==================== 广告活动 ====================

    def _seed_ad_campaigns(self, days: int = 30):
        """生成广告活动数据"""
        for day_offset in range(days, -1, -1):
            date = (datetime.now() - timedelta(days=day_offset)).strftime("%Y-%m-%d")

            num_campaigns = random.randint(3, 6)
            for _ in range(num_campaigns):
                platform = random.choice(AD_PLATFORMS)
                status = random.choice(AD_STATUSES)
                product = random.choice(AD_PRODUCTS)

                budget = round(random.uniform(2000, 20000), 2)
                impressions = random.randint(10000, 100000)
                clicks = int(impressions * random.uniform(0.02, 0.06))
                cost = round(clicks * random.uniform(1.5, 4.5), 2)
                conversions = int(clicks * random.uniform(0.015, 0.05))
                revenue = round(conversions * random.uniform(80, 250), 2)

                self.ad_db.add_campaign(
                    campaign_name=f"{platform}-{product}-{date}",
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
                self.stats["ad_campaigns"] += 1

        print(f"  ✅ 已生成 {self.stats['ad_campaigns']} 个广告活动")

    # ==================== 知识库 ====================

    def _seed_knowledge(self):
        """生成知识库文档（写入文件并注册）"""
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
                    chunk_count=len(doc_data["content"]) // 500,
                    file_size=file_size,
                    status="indexed",
                )
                self.stats["knowledge_docs"] += 1

        print(f"  ✅ 已生成 {self.stats['knowledge_docs']} 篇知识库文档")

    # ==================== Agent 数据 ====================

    def _seed_agent_data(self):
        """生成 Agent 执行日志和策略任务"""
        agent_tasks = [
            ("销售分析Agent", "分析本周销售数据并生成报告", "completed"),
            ("广告优化Agent", "优化低效广告投放计划", "completed"),
            ("竞品监控Agent", "监控竞品价格变化并预警", "completed"),
            ("内容生成Agent", "生成小红书种草文案", "completed"),
            ("用户运营Agent", "分析流失用户特征并制定召回策略", "completed"),
            ("预测Agent", "预测下周销售趋势", "completed"),
            ("知识Agent", "更新产品知识库文档", "completed"),
            ("定价Agent", "分析价格带分布并优化定价策略", "completed"),
        ]

        for i in range(30):
            agent_name, task, _ = random.choice(agent_tasks)

            hours_ago = random.randint(1, 72)
            duration_ms = random.randint(500, 15000)

            self.dashboard_db.add_execution_log(
                agent_name=agent_name,
                task=task,
                status="success",
                duration_ms=duration_ms,
                input_summary=f"输入数据: {random.randint(10, 1000)} 条记录",
                output_summary=f"输出结果: {random.randint(1, 20)} 条洞察",
                result_data={
                    "processed_items": random.randint(10, 1000),
                    "insights_generated": random.randint(1, 20),
                    "confidence": round(random.uniform(0.7, 0.98), 2),
                },
                error_message="",
            )
            self.stats["agent_logs"] += 1

        # 策略任务
        task_templates = [
            ("优化防晒霜投放策略", "防晒霜类目 ROI 低于预期，需要优化投放", "high"),
            ("双11大促预热方案", "双11大促预热期策略制定", "high"),
            ("滞销品清仓方案", "3款面霜库存积压，需要制定清仓策略", "medium"),
            ("KOL合作方案", "Q4 KOL 种草合作规划", "medium"),
            ("用户召回活动", "流失用户召回策略", "high"),
            ("新客转化优化", "新客首单转化率优化", "medium"),
            ("会员体系升级", "VIP 会员权益升级方案", "low"),
            ("供应链优化", "热销品供应链补货优化", "high"),
        ]

        for title, desc, priority in task_templates:
            self.dashboard_db.add_strategy_task(
                title=title,
                description=desc,
                priority=priority,
                agent_name="strategy_agent",
                source_insight="seed_data",
                action_steps=[desc],
            )
            self.stats["strategy_tasks"] += 1

        print(f"  ✅ 已生成 {self.stats['agent_logs']} 条执行日志")
        print(f"  ✅ 已生成 {self.stats['strategy_tasks']} 个策略任务")

    # ==================== 报告和告警 ====================

    def _seed_reports_and_alerts(self):
        """生成告警规则、告警事件和日报"""
        # 告警规则
        alert_rules = [
            ("GMV 日环比下降告警", "sales", "decrease", -15, "warning", "GMV 日环比下降超过 15%"),
            ("ROI 亏损告警", "advertising", "below", 1.0, "critical", "广告 ROI 低于盈亏线"),
            ("CTR 偏低告警", "advertising", "below", 1.0, "warning", "CTR 低于 1%"),
            ("好评率偏低告警", "user", "below", 60, "warning", "好评率低于 60%"),
        ]

        rule_ids = []
        for name, metric_type, cond, threshold, level, desc in alert_rules:
            rule_id = self.dashboard_db.add_alert_rule(
                rule_name=name,
                metric_type=metric_type,
                condition=cond,
                threshold=threshold,
                level=level,
                description=desc,
            )
            rule_ids.append(rule_id)

        # 告警事件
        alert_events = [
            (0, "critical", "sales", -18.5, -15, "GMV 日环比下降 18.5%，触发严重告警"),
            (1, "critical", "advertising", 0.72, 1.0, "广告 ROI 0.72%，低于盈亏线"),
            (2, "warning", "advertising", 0.8, 1.0, "CTR 仅 0.8%，低于行业平均水平"),
            (3, "warning", "user", 58.5, 60, "好评率 58.5%，低于警戒线"),
        ]

        for rule_idx, level, metric_type, value, threshold, msg in alert_events:
            self.dashboard_db.add_alert_event(
                rule_id=rule_ids[rule_idx],
                alert_level=level,
                metric_type=metric_type,
                metric_value=value,
                threshold=threshold,
                message=msg,
            )

        # 生成最近 7 天的日报
        for days_ago in range(7, 0, -1):
            report_date = (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d")

            gmv_val = round(random.uniform(2000000, 5000000), 2)
            orders_val = random.randint(3000, 8000)
            avg_val = round(gmv_val / max(orders_val, 1), 2)

            self.dashboard_db.save_daily_report(
                report_date=report_date,
                sales_data={
                    "gmv": gmv_val,
                    "orders": orders_val,
                    "avg_order_value": avg_val,
                    "gmv_change_pct": round(random.uniform(-10, 15), 2),
                },
                ad_data={
                    "roi": round(random.uniform(0.8, 2.5), 2),
                    "ctr": round(random.uniform(1.5, 4.5), 2),
                    "cvr": round(random.uniform(1.0, 3.5), 2),
                    "spend": round(random.uniform(50000, 200000), 2),
                    "conversions": random.randint(500, 3000),
                },
                user_data={
                    "positive_rate": round(random.uniform(70, 95), 1),
                    "total_reviews": random.randint(200, 800),
                    "user_satisfaction": round(random.uniform(70, 95), 1),
                },
                competitor_data={},
                insight_data=[
                    {"level": "warning", "title": "GMV 轻微波动", "reason": "GMV 环比变化 -5.2%", "suggestion": "关注热销品库存"},
                    {"level": "opportunity", "title": "广告效率提升", "reason": "ROI 环比上升 12%", "suggestion": "加大优质素材投放"},
                ],
                content=f"# 运营日报 - {report_date}\n\nGMV ¥{int(gmv_val):,}万，订单 {orders_val:,} 笔，ROI {random.uniform(1, 2.5):.1f}%。",
                content_type="markdown",
            )
            self.stats["daily_reports"] += 1

        print(f"  ✅ 已生成 {len(rule_ids)} 条告警规则")
        print(f"  ✅ 已生成 {len(alert_events)} 条告警事件")
        print(f"  ✅ 已生成 {self.stats['daily_reports']} 份日报")


# ==================== 主入口 ====================

def main():
    import argparse

    parser = argparse.ArgumentParser(description="AI Commerce Growth Agent 演示数据生成器")
    parser.add_argument("--clear", action="store_true", help="清空现有数据后重新生成")
    parser.add_argument("--products", type=int, default=60, help="商品数量 (默认 60)")
    parser.add_argument("--days", type=int, default=90, help="历史天数 (默认 90)")
    args = parser.parse_args()

    seeder = DemoDataSeeder(clear_existing=args.clear)
    seeder.seed_all(product_count=args.products, days=args.days)


if __name__ == "__main__":
    main()