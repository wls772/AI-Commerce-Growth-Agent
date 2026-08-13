"""
京东数据格式映射器
"""

from typing import Any


class JDMapper:
    """京东数据 → 内部格式"""

    @staticmethod
    def to_products(raw: dict) -> list[dict]:
        """商品列表映射"""
        data = raw.get("ware_product_list_get_response", {}).get("data", {}).get("ware_info", [])
        if not isinstance(data, list):
            data = [data]

        return [
            {
                "product_id": str(w.get("ware_id", "")),
                "name": w.get("ware_name", ""),
                "price": float(w.get("price", 0)),
                "sales": int(w.get("sale_num", 0)),
                "rating": float(w.get("average_score", 0)),
                "platform": "jd",
                "raw": w,
            }
            for w in data
        ]

    @staticmethod
    def to_orders(raw: dict) -> list[dict]:
        """订单列表映射"""
        data = raw.get("order_ware_list_get_response", {}).get("data", {}).get("order", [])
        if not isinstance(data, list):
            data = [data]

        return [
            {
                "order_id": str(o.get("order_id", "")),
                "product_id": str(o.get("ware_id", "")),
                "amount": float(o.get("order_price", 0)),
                "status": o.get("order_status", ""),
                "created_time": o.get("order_created", ""),
                "platform": "jd",
            }
            for o in data
        ]

    @staticmethod
    def to_reviews(raw: dict) -> list[dict]:
        """评价列表映射"""
        data = raw.get("comment_product_get_response", {}).get("data", {}).get("comment_info", [])
        if not isinstance(data, list):
            data = [data]

        return [
            {
                "review_id": str(c.get("comment_id", "")),
                "product_id": str(c.get("ware_id", "")),
                "content": c.get("comment_content", ""),
                "rating": int(c.get("score", 0)),
                "created_time": c.get("comment_time", ""),
                "platform": "jd",
            }
            for c in data
        ]