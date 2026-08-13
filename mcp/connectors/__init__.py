"""
数据连接器基类
定义统一的数据采集接口，支持：
- Mock 数据降级
- 真实 API 调用
- 数据清洗与标准化
"""

import time
import random
from typing import Any, Optional
from datetime import datetime, timedelta
from abc import ABC, abstractmethod

from app.logger import logger


class BaseConnector(ABC):
    """数据连接器基类"""
    
    source_name: str = "base"
    is_available: bool = False
    
    def __init__(self):
        self._last_sync: Optional[datetime] = None
        self._sync_count: int = 0
        self._error_count: int = 0
    
    @abstractmethod
    async def fetch_data(self, **kwargs) -> dict[str, Any]:
        """获取数据（子类实现）"""
        pass
    
    @abstractmethod
    async def sync_data(self) -> dict[str, Any]:
        """同步数据（子类实现）"""
        pass
    
    def get_status(self) -> dict:
        """获取连接器状态"""
        return {
            "source": self.source_name,
            "available": self.is_available,
            "last_sync": self._last_sync.isoformat() if self._last_sync else None,
            "sync_count": self._sync_count,
            "error_count": self._error_count,
        }
    
    def _on_sync_start(self):
        """同步开始回调"""
        logger.info(f"[Connector:{self.source_name}] 开始同步数据...")
    
    def _on_sync_complete(self, record_count: int):
        """同步完成回调"""
        self._last_sync = datetime.now()
        self._sync_count += 1
        logger.info(f"[Connector:{self.source_name}] 同步完成，共 {record_count} 条记录")
    
    def _on_sync_error(self, error: Exception):
        """同步错误回调"""
        self._error_count += 1
        logger.error(f"[Connector:{self.source_name}] 同步失败: {str(error)}")


class MockDataGenerator:
    """Mock 数据生成器 - 用于开发和测试"""
    
    @staticmethod
    def random_price(min_price: float = 10.0, max_price: float = 500.0) -> float:
        """生成随机价格"""
        return round(random.uniform(min_price, max_price), 2)
    
    @staticmethod
    def random_sales(min_sales: int = 10, max_sales: int = 5000) -> int:
        """生成随机销量"""
        return random.randint(min_sales, max_sales)
    
    @staticmethod
    def random_rating(min_rating: float = 3.5, max_rating: float = 5.0) -> float:
        """生成随机评分"""
        return round(random.uniform(min_rating, max_rating), 1)
    
    @staticmethod
    def random_date(days_back: int = 30) -> str:
        """生成随机日期"""
        delta = timedelta(days=random.randint(0, days_back))
        date = datetime.now() - delta
        return date.strftime("%Y-%m-%d")
    
    @staticmethod
    def random_id(prefix: str = "ID") -> str:
        """生成随机ID"""
        return f"{prefix}_{random.randint(10000, 99999)}"
    
    @staticmethod
    def weighted_choice(choices: list[tuple[str, float]]) -> str:
        """加权随机选择"""
        options = [c[0] for c in choices]
        weights = [c[1] for c in choices]
        return random.choices(options, weights=weights, k=1)[0]


# 常用 Mock 数据常量
PRODUCT_CATEGORIES = [
    ("防晒霜", 0.3),
    ("面霜", 0.25),
    ("口红", 0.2),
    ("洗面奶", 0.15),
    ("精华液", 0.1),
]

SENTIMENT_DISTRIBUTION = [
    ("positive", 0.7),
    ("neutral", 0.15),
    ("negative", 0.15),
]

COMMON_PAIN_POINTS = [
    "价格偏高",
    "使用感一般",
    "效果不明显",
    "包装简陋",
    "物流慢",
    "客服态度差",
    "与描述不符",
]

COMMON_PURCHASE_REASONS = [
    "朋友推荐",
    "网红种草",
    "促销活动",
    "性价比高",
    "品牌信赖",
    "好评如潮",
    "刚需产品",
]
