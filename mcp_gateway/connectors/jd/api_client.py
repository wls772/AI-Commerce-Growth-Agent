"""
京东开放平台 API Client
=======================
"""

from __future__ import annotations

import hashlib
from typing import Any

from app.logger import logger
from ...protocols import BaseConnector, PlatformConfig


class JDAPIClient(BaseConnector):
    """
    京东 API 客户端

    使用方式与淘宝一致：
    ```python
    config = PlatformConfig(platform="jd", app_key="xxx", app_secret="xxx")
    client = JDAPIClient(config)
    await client.authenticate()
    ```
    """

    platform_name = "jd"
    display_name = "京东"
    API_BASE = "https://api.jd.com/routerjson"

    def __init__(self, config: PlatformConfig):
        super().__init__(config)
        self._token = config.access_token

    async def authenticate(self) -> bool:
        """OAuth 认证"""
        if self._token:
            self.config.is_connected = True
            return True
        logger.warning("[JD] 未配置 Access Token，使用 Mock 数据")
        return False

    async def refresh_token(self) -> bool:
        return False

    async def search_products(self, keyword: str = "", category: str = "", limit: int = 20) -> dict:
        """查询商品"""
        return self._mock_search(keyword, category, limit)

    async def get_product_detail(self, product_id: str) -> dict:
        return {"product_id": product_id, "name": f"商品_{product_id}", "price": 199.0}

    async def get_orders(self, start_date: str = "", end_date: str = "", status: str = "") -> dict:
        return {"orders": [], "summary": {"order_count": 0, "gmv": 0}}

    async def analyze_reviews(self, product_id: str = "", limit: int = 50) -> dict:
        return {"reviews": [], "analysis": {}}

    async def get_ads_report(self, start_date: str = "", end_date: str = "", campaign_id: str = "") -> dict:
        return {"campaigns": [], "summary": {}}

    async def request(self, endpoint: str, params: dict = None) -> dict:
        return {"error": "Not implemented"}

    def _sign(self, params: dict) -> str:
        """京东签名"""
        sorted_params = sorted(params.items())
        query_str = "".join(f"{k}{v}" for k, v in sorted_params)
        raw = self.config.app_secret + query_str + self.config.app_secret
        return hashlib.md5(raw.encode("utf-8")).hexdigest().upper()

    def _mock_search(self, keyword: str, category: str, limit: int) -> dict:
        import random
        products = []
        for i in range(min(limit, 10)):
            products.append({
                "product_id": f"JD_{20000 + i}",
                "name": f"{keyword or '热销'}面霜 {i+1}号",
                "price": round(100 + i * 25, 2),
                "sales": 8000 + i * 400,
                "rating": round(4.4 + random.random() * 0.5, 1),
                "platform": "jd",
            })
        return {
            "products": products,
            "total": len(products),
            "platform": "jd",
            "source": "jd_mock",
        }