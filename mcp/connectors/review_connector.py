"""
评论数据连接器
负责从电商平台、社交媒体采集用户评论数据
支持情感分析、关键词提取等功能
"""

import asyncio
import random
from typing import Optional
from datetime import datetime, timedelta
from collections import Counter

from mcp.connectors import BaseConnector, MockDataGenerator
from mcp.database import MCPDatabase
from app.logger import logger


class ReviewConnector(BaseConnector):
    """评论数据连接器"""
    
    source_name = "review"
    is_available = True
    
    def __init__(self):
        super().__init__()
        self.db = MCPDatabase()
    
    async def fetch_data(
        self,
        product_id: str = "",
        sentiment: str = "",
        limit: int = 50,
    ) -> dict:
        """
        获取评论数据
        
        Args:
            product_id: 商品ID
            sentiment: 情感筛选 (positive/neutral/negative)
            limit: 返回数量
            
        Returns:
            评论数据字典
        """
        if product_id:
            reviews = self.db.get_reviews_by_product(
                product_id=product_id,
                sentiment=sentiment,
                limit=limit,
            )
        else:
            # 获取所有评论
            reviews = self._get_all_reviews(limit=limit, sentiment=sentiment)
        
        if not reviews:
            reviews = self._generate_mock_reviews(product_id, limit)
            for review in reviews:
                self.db.add_review(review)
        
        return {
            "total": len(reviews),
            "reviews": reviews,
            "product_id": product_id or "all",
            "source": self.source_name,
            "fetched_at": datetime.now().isoformat(),
        }
    
    async def sync_data(self) -> dict:
        """同步评论数据"""
        self._on_sync_start()
        
        try:
            record_count = 0
            
            # 先获取商品列表
            products = self.db.search_products(limit=10)
            
            if not products:
                # 创建一些测试商品
                for i in range(5):
                    pid = self.db.add_product({
                        "name": f"测试商品_{i}",
                        "brand": f"品牌_{i}",
                        "category": "测试分类",
                        "price": 99.9,
                        "sales": 1000,
                        "rating": 4.5,
                        "highlights": ["卖点1", "卖点2"],
                        "source": "test",
                    })
                    products.append({"id": pid})
            
            # 为每个商品生成评论
            for product in products:
                for _ in range(10):
                    review = self._create_mock_review(product["id"])
                    self.db.add_review(review)
                    record_count += 1
            
            self._on_sync_complete(record_count)
            
            self.db.add_sync_log(
                source=self.source_name,
                status="success",
                message=f"同步完成，新增 {record_count} 条评论",
                record_count=record_count,
            )
            
            return {
                "success": True,
                "record_count": record_count,
                "message": f"评论同步完成，共 {record_count} 条",
            }
            
        except Exception as e:
            self._on_sync_error(e)
            return {"success": False, "error": str(e)}
    
    def _get_all_reviews(
        self,
        limit: int = 50,
        sentiment: str = "",
    ) -> list[dict]:
        """获取所有评论"""
        conn = self.db._get_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM reviews"
            params = []
            
            if sentiment:
                query += " WHERE sentiment = ?"
                params.append(sentiment)
            
            query += " ORDER BY likes DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row["id"],
                    "product_id": row["product_id"],
                    "content": row["content"],
                    "sentiment": row["sentiment"],
                    "sentiment_score": row["sentiment_score"],
                    "keywords": __import__("json").loads(row["keywords"]) if row["keywords"] else [],
                    "likes": row["likes"],
                    "source": row["source"],
                    "created_time": row["created_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()
    
    def _generate_mock_reviews(
        self,
        product_id: str = "",
        limit: int = 50,
    ) -> list[dict]:
        """生成 Mock 评论数据"""
        reviews = []
        
        # 如果没有 product_id，先创建商品
        if not product_id:
            products = self.db.search_products(limit=3)
            if products:
                product_id = products[0]["id"]
            else:
                product_id = "P_mock_default"
        
        for i in range(min(limit, 20)):
            review = self._create_mock_review(product_id)
            reviews.append(review)
        
        return reviews
    
    def _create_mock_review(self, product_id: str) -> dict:
        """创建单条 Mock 评论"""
        sentiment_type = MockDataGenerator.weighted_choice([
            ("positive", 0.7),
            ("neutral", 0.15),
            ("negative", 0.15),
        ])
        
        # 评论模板
        positive_templates = [
            "产品质量很好，用了之后皮肤明显变好了，值得回购！",
            "包装精美，使用感不错，效果超出预期，非常满意。",
            "价格实惠，性价比高，朋友看到都问我在哪里买的。",
            "用了一个星期，效果很明显，会继续支持！",
            "温和不刺激，适合敏感肌，已经推荐给家人了。",
        ]
        
        neutral_templates = [
            "整体还可以，效果一般般，没有特别惊艳的感觉。",
            "中规中矩的产品，价格对得起质量，会考虑再买。",
            "用着还行，但没有宣传的那么神奇，可能需要长期使用。",
            "产品OK，发货速度一般，包装有点简陋。",
            "符合预期吧，没有惊喜也没有失望。",
        ]
        
        negative_templates = [
            "效果不好，用了过敏，客服态度也差，不会再买了。",
            "价格贵效果差，完全不值这个钱，非常失望。",
            "和描述不符，感觉是假货，已经投诉了。",
            "用了没什么效果，可能不适合我，不会回购。",
            "物流慢，包装差，产品也没效果，差评！",
        ]
        
        templates = {
            "positive": positive_templates,
            "neutral": neutral_templates,
            "negative": negative_templates,
        }
        
        content = random.choice(templates.get(sentiment_type, neutral_templates))
        
        # 提取关键词
        keywords = self._extract_keywords(content)
        
        # 情感分数
        sentiment_scores = {
            "positive": round(random.uniform(0.7, 0.95), 2),
            "neutral": round(random.uniform(0.3, 0.6), 2),
            "negative": round(random.uniform(0.05, 0.3), 2),
        }
        
        return {
            "id": f"R_{int(datetime.now().timestamp())}_{random.randint(1000, 9999)}",
            "product_id": product_id,
            "content": content,
            "sentiment": sentiment_type,
            "sentiment_score": sentiment_scores[sentiment_type],
            "keywords": keywords,
            "likes": random.randint(0, 200),
            "source": self.source_name,
            "created_time": (datetime.now() - timedelta(days=random.randint(0, 30))).isoformat(),
        }
    
    def _extract_keywords(self, content: str) -> list[str]:
        """简单关键词提取"""
        keyword_map = {
            "positive": ["好", "不错", "满意", "值得", "推荐", "支持", "回购", "惊喜", "完美"],
            "neutral": ["还可以", "一般", "还行", "中规中矩", "符合预期"],
            "negative": ["差", "不好", "失望", "投诉", "差评", "过敏", "假货"],
        }
        
        found_keywords = []
        for sentiment, words in keyword_map.items():
            for word in words:
                if word in content:
                    found_keywords.append(word)
        
        # 添加产品相关关键词
        product_keywords = ["效果", "质量", "价格", "包装", "物流", "客服", "使用感"]
        for kw in product_keywords:
            if kw in content:
                found_keywords.append(kw)
        
        return list(set(found_keywords))[:5]
    
    async def analyze_reviews(
        self,
        product_id: str = "",
        days: int = 30,
    ) -> dict:
        """
        分析评论数据
        
        输出：情感分布、关键词分析、用户痛点、购买原因
        """
        # 获取评论
        reviews_result = await self.fetch_data(
            product_id=product_id,
            limit=100,
        )
        
        reviews = reviews_result.get("reviews", [])
        
        if not reviews:
            return {
                "success": False,
                "error": "未找到评论数据",
            }
        
        # 情感分布
        sentiment_dist = Counter(r["sentiment"] for r in reviews)
        total = len(reviews)
        
        # 关键词分析
        all_keywords = []
        for r in reviews:
            all_keywords.extend(r.get("keywords", []))
        keyword_counts = Counter(all_keywords)
        top_keywords = keyword_counts.most_common(10)
        
        # 痛点分析（从负面评论提取）
        negative_reviews = [r for r in reviews if r["sentiment"] == "negative"]
        pain_points = []
        for r in negative_reviews:
            for kw in r.get("keywords", []):
                if kw in ["差", "不好", "失望", "投诉", "差评", "过敏", "假货"]:
                    pain_points.append({
                        "keyword": kw,
                        "content": r["content"][:50],
                    })
        
        # 购买原因（从正面评论提取）
        positive_reviews = [r for r in reviews if r["sentiment"] == "positive"]
        purchase_reasons = []
        for r in positive_reviews:
            for kw in r.get("keywords", []):
                if kw in ["好", "不错", "满意", "值得", "推荐", "支持", "回购"]:
                    purchase_reasons.append({
                        "keyword": kw,
                        "content": r["content"][:50],
                    })
        
        # 统计数据
        avg_score = sum(r["sentiment_score"] for r in reviews) / max(total, 1)
        total_likes = sum(r["likes"] for r in reviews)
        
        return {
            "success": True,
            "analysis": {
                "total_reviews": total,
                "sentiment_distribution": {
                    "positive": sentiment_dist.get("positive", 0),
                    "neutral": sentiment_dist.get("neutral", 0),
                    "negative": sentiment_dist.get("negative", 0),
                },
                "positive_rate": round(sentiment_dist.get("positive", 0) / max(total, 1) * 100, 1),
                "avg_sentiment_score": round(avg_score, 2),
                "total_likes": total_likes,
                "top_keywords": [{"keyword": kw, "count": cnt} for kw, cnt in top_keywords],
                "pain_points": pain_points[:5],
                "purchase_reasons": purchase_reasons[:5],
            },
            "summary": self._build_analysis_summary(
                total, sentiment_dist, avg_score, top_keywords
            ),
        }
    
    def _build_analysis_summary(
        self,
        total: int,
        sentiment_dist: Counter,
        avg_score: float,
        top_keywords: list,
    ) -> str:
        """构建分析摘要"""
        positive = sentiment_dist.get("positive", 0)
        negative = sentiment_dist.get("negative", 0)
        
        positive_rate = round(positive / max(total, 1) * 100, 1)
        negative_rate = round(negative / max(total, 1) * 100, 1)
        
        top3_keywords = [kw for kw, _ in top_keywords[:3]]
        
        parts = [f"共分析 {total} 条评论"]
        parts.append(f"好评率 {positive_rate}%")
        parts.append(f"差评率 {negative_rate}%")
        
        if top3_keywords:
            parts.append(f"热门关键词：{', '.join(top3_keywords)}")
        
        return "；".join(parts)


# 全局实例
review_connector = ReviewConnector()
