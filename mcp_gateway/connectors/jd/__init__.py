"""
京东连接器
==========

封装京东开放平台 API：
- 商品查询：jingdong.ware.product.list.get
- 订单查询：jingdong.order.ware.list.get
- 评价查询：jingdong.comment.product.get
- 广告数据：jingdong.ad.report.get
"""

from .api_client import JDAPIClient
from .mapper import JDMapper

__all__ = ["JDAPIClient", "JDMapper"]