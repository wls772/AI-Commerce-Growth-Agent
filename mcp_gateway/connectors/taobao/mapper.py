"""
淘宝数据格式映射器
==================

将淘宝原始 API 响应转换为统一内部格式。
"""

from __future__ import annotations

from typing import Any


class TaobaoMapper:
    """淘宝数据 → 内部格式"""

    @staticmethod
    def to_products(raw: dict) -> list[dict]:
        """商品列表映射"""
        items = raw.get("items_onsale_get_response", {}).get("items", {}).get("item", [])
        if not isinstance(items, list):
            items = [items]

        return [
            {
                "product_id": str(item.get("num_iid", "")),
                "name": item.get("title", ""),
                "price": float(item.get("price", 0)),
                "sales": int(item.get("sales", 0)),
                "rating": float(item.get("rating", 0)),
                "category": item.get("cid", ""),
                "platform": "taobao",
                "raw": item,
            }
            for item in items
        ]

    @staticmethod
    def to_orders(raw: dict) -> list[dict]:
        """订单列表映射"""
        trades = raw.get("trades_sold_get_response", {}).get("trades", {}).get("trade", [])
        if not isinstance(trades, list):
            trades = [trades]

        return [
            {
                "order_id": str(t.get("tid", "")),
                "product_id": str(t.get("num_iid", "")),
                "amount": float(t.get("total_fee", 0)),
                "status": t.get("status", ""),
                "created_time": t.get("created", ""),
                "platform": "taobao",
            }
            for t in trades
        ]

    @staticmethod
    def to_reviews(raw: dict) -> list[dict]:
        """评价列表映射"""
        rates = raw.get("traderates_get_response", {}).get("traderates", {}).get("traderate", [])
        if not isinstance(rates, list):
            rates = [rates]

        return [
            {
                "review_id": str(r.get("tid", "")),
                "product_id": str(r.get("num_iid", "")),
                "content": r.get("content", ""),
                "rating": int(r.get("rate", 0)),
                "created_time": r.get("created", ""),
                "platform": "taobao",
            }
            for r in rates
        ]