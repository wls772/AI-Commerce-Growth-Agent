"""
平台连接器目录
==============

每个连接器负责：
1. 平台 API 封装
2. OAuth 认证
3. 数据格式映射
4. 错误处理与重试
"""

from .taobao.api_client import TaobaoAPIClient
from .taobao.mapper import TaobaoMapper
from .jd.api_client import JDAPIClient
from .jd.mapper import JDMapper

__all__ = [
    "TaobaoAPIClient",
    "TaobaoMapper",
    "JDAPIClient",
    "JDMapper",
]