"""
评论工具 - analyze_reviews
"""
from __future__ import annotations

import random
from typing import Any
from collections import Counter


class ReviewTools:
    """评论分析 MCP Tools"""

    def __init__(self, connector: Any = None):
        self.connector = connector

    async def analyze_reviews(
        self,
        product_id: str = "",
        sentiment: str = "",
        limit: int = 50,
        platform: str = "",
        **kwargs: Any,
    ) -> dict:
        """
        获取用户评价并分析

        Returns:
            {
                "reviews": [...],
                "analysis": {
                    "positive_keywords": [...],
                    "negative_keywords": [...],
                    "user_pain_points": [...],
                    "sentiment_distribution": {...}
                }
            }
        """
        # Mock 实现
        positive_words = ["质地好", "效果明显", "性价比高", "温和不刺激", "包装精美", "味道好闻", "吸收快", "值得回购"]
        negative_words = ["太油腻", "味道不好", "没效果", "包装简陋", "过敏", "难推开", "量太少", "价格偏高"]

        reviews = []
        for i in range(min(limit, 30)):
            pos = sentiment == "positive" or (not sentiment and random.random() > 0.3)
            word_pool = positive_words if pos else negative_words
            words = random.sample(word_pool, random.randint(1, 3))
            reviews.append({
                "review_id": f"R{10000 + i}",
                "product_id": product_id or f"P{1000 + random.randint(0, 9)}",
                "content": f"这款产品{words[0]}，{words[1] if len(words) > 1 else '整体还可以'}。",
                "rating": 5 if pos else random.randint(1, 3),
                "sentiment": "positive" if pos else "negative",
                "sentiment_score": round(random.uniform(0.6, 0.95) if pos else random.uniform(0.1, 0.4), 2),
                "keywords": words,
                "created_time": f"2026-08-{random.randint(1, 2):02d}",
            })

        # 分析
        all_positive = [w for r in reviews if r["sentiment"] == "positive" for w in r["keywords"]]
        all_negative = [w for r in reviews if r["sentiment"] == "negative" for w in r["keywords"]]

        return {
            "reviews": reviews,
            "analysis": {
                "total_reviews": len(reviews),
                "positive_count": len([r for r in reviews if r["sentiment"] == "positive"]),
                "negative_count": len([r for r in reviews if r["sentiment"] == "negative"]),
                "positive_rate": round(len([r for r in reviews if r["sentiment"] == "positive"]) / max(len(reviews), 1) * 100, 1),
                "positive_keywords": Counter(all_positive).most_common(10),
                "negative_keywords": Counter(all_negative).most_common(10),
                "user_pain_points": [
                    "希望改善质地，减少油腻感",
                    "建议增加产品容量",
                    "优化包装设计",
                    "提升性价比",
                ] if all_negative else [],
                "platform": platform or "internal",
            },
        }