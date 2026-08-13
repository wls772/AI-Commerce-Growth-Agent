"""
淘宝/天猫连接器
==============

封装淘宝开放平台 API：
- 商品查询：taobao.items.onsale.get
- 订单查询：taobao.trades.sold.get
- 评价查询：taobao.traderates.get
- 营销数据：taobao.kefu.seller.stat.get
"""

from .api_client import TaobaoAPIClient
from .mapper import TaobaoMapper

__all__ = ["TaobaoAPIClient", "TaobaoMapper"]