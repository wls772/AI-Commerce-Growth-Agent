"""
商品工具 - search_products / get_product_detail
"""
from __future__ import annotations

from typing import Any


class ProductTools:
    """商品相关 MCP Tools"""

    def __init__(self, connector: Any = None):
        self.connector = connector

    async def search_products(
        self,
        keyword: str = "",
        category: str = "",
        platform: str = "",
        limit: int = 20,
        **kwargs: Any,
    ) -> dict:
        """
        搜索商品

        Args:
            keyword: 搜索关键词
            category: 商品分类
            platform: 指定平台（留空=全部）
            limit: 返回数量

        Returns:
            {
                "products": [{"name": "", "price": "", "sales": "", "rating": ""}],
                "total": N,
                "platform": "taobao/jd/internal"
            }
        """
        # TODO: Step 4/5 接入真实平台 API
        if self.connector:
            return await self.connector.search_products(
                keyword=keyword, category=category, limit=limit
            )

        # Mock 实现
        mock_data = self._mock_search(keyword, category, limit)
        return {
            "products": mock_data,
            "total": len(mock_data),
            "platform": platform or "internal",
            "source": "mock",
        }

    async def get_product_detail(
        self,
        product_id: str = "",
        platform: str = "",
        **kwargs: Any,
    ) -> dict:
        """
        获取商品详情

        Returns:
            {
                "product": {
                    "id": "", "name": "", "price": "", "stock": "",
                    "sales": "", "rating": "", "reviews_count": ""
                },
                "platform": "taobao/jd/internal"
            }
        """
        # Mock 实现
        return {
            "product": {
                "id": product_id or "P001",
                "name": f"商品-{product_id or '示例'}",
                "price": 199.0,
                "stock": 500,
                "sales": 2340,
                "rating": 4.6,
                "reviews_count": 580,
                "images": ["img1.jpg", "img2.jpg", "img3.jpg"],
                "specifications": {"颜色": "红色", "尺寸": "100ml"},
            },
            "platform": platform or "internal",
            "source": "mock",
        }

    def _mock_search(self, keyword: str, category: str, limit: int) -> list:
        """Mock 商品搜索"""
        categories = ["护肤品", "彩妆", "身体护理", "香水", "美发"]
        products = []
        for i in range(min(limit, 10)):
            cat = category or categories[i % len(categories)]
            products.append({
                "id": f"P{1000 + i}",
                "name": f"{keyword or '爆款'}{cat} {i+1}号",
                "price": round(50 + i * 30, 2),
                "sales": 5000 + i * 800,
                "rating": round(4.2 + (i % 5) * 0.1, 1),
                "category": cat,
                "image_url": f"https://example.com/img_{i}.jpg",
            })
        return products