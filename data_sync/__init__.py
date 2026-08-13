"""
数据同步服务
===========

使用 APScheduler 定时从电商平台同步数据：
- 商品数据同步
- 订单数据同步
- 评价数据同步
- 广告数据同步
"""

from .sync_service import DataSyncService

__all__ = ["DataSyncService"]