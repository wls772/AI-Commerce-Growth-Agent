"""
MCP Tools - 统一工具实现
========================

所有平台的工具实现遵循统一协议：
- search_products:   商品搜索
- get_product_detail: 商品详情
- get_orders:        订单查询
- analyze_reviews:   评价分析
- get_ads_report:    广告报表
"""

from .product_tools import ProductTools
from .order_tools import OrderTools
from .review_tools import ReviewTools
from .ads_tools import AdsTools

__all__ = [
    "ProductTools",
    "OrderTools",
    "ReviewTools",
    "AdsTools",
]