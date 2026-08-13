"""
MCP Gateway - 统一电商数据访问层
===================================

本模块提供：
- 统一 MCP 协议处理
- 多平台工具注册与路由
- OAuth 认证管理
- 数据同步调度
- 安全与审计

子模块：
- protocols.py: 核心协议与数据模型
- registry.py: 工具注册表与动态路由
- server.py: MCP HTTP Server
- connectors/: 各平台连接器
- tools/: MCP Tool 实现
- auth/: OAuth 认证
- sync/: 数据同步服务
"""

from .protocols import (
    MCPRequest,
    MCPResponse,
    ToolParameter,
    ToolDefinition,
    PlatformConfig,
    ToolCallRecord,
    CommerceTool,
    BaseConnector,
    BaseSyncService,
    PlatformCapabilities,
    GatewayStatus,
)

__all__ = [
    "MCPRequest",
    "MCPResponse",
    "ToolParameter",
    "ToolDefinition",
    "PlatformConfig",
    "ToolCallRecord",
    "CommerceTool",
    "BaseConnector",
    "BaseSyncService",
    "PlatformCapabilities",
    "GatewayStatus",
]