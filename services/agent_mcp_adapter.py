"""
Agent MCP 工具调用适配器
========================

将 Agent 的工具调用请求转换为 MCP 协议调用。
支持 Supervisor Agent 通过此适配器调用 MCP Gateway 工具。
"""

from __future__ import annotations

import asyncio
from typing import Any, Optional
from datetime import datetime

from app.logger import logger


class AgentMCPAdapter:
    """
    Agent → MCP 适配器

    让 LangGraph Agent 可以像调用普通工具一样调用 MCP 工具。
    
    使用方式（在 Agent graph 中）:
        from services.agent_mcp_adapter import AgentMCPAdapter
        
        adapter = AgentMCPAdapter()
        
        # 作为工具调用
        result = await adapter.run_tool(
            tool_name="taobao_search_products",
            arguments={"keyword": "口红", "limit": 10}
        )
    """

    def __init__(self):
        self._mcp_service = None
        self._tool_cache: dict[str, dict] = {}

    def _ensure_service(self):
        if self._mcp_service is None:
            from services.mcp_integration import get_mcp_service
            self._mcp_service = get_mcp_service()

    @property
    def available_tools(self) -> list[str]:
        """获取所有可用工具名称"""
        self._ensure_service()
        if not self._mcp_service or not self._mcp_service.is_available:
            return []
        try:
            from mcp_gateway.server import registry
            return [t.name for t in registry.list_tools()]
        except Exception:
            return []

    async def run_tool(
        self,
        tool_name: str,
        arguments: dict = None,
        **kwargs: Any,
    ) -> dict:
        """
        执行 MCP 工具调用

        Args:
            tool_name: MCP 工具名
            arguments: 工具参数
            **kwargs: 额外参数

        Returns:
            {
                "success": bool,
                "tool": str,
                "result": Any,
                "error": str,
                "execution_time_ms": int
            }
        """
        self._ensure_service()

        if not self._mcp_service or not self._mcp_service.is_available:
            return {
                "success": False,
                "tool": tool_name,
                "error": "MCP Gateway 未连接",
                "result": None,
            }

        return await self._mcp_service.call_tool(tool_name, arguments or {})

    async def run_sales_analysis(
        self,
        platform: str = "internal",
        days: int = 7,
    ) -> dict:
        """
        便捷方法: 销量分析（Agent 直接调用）
        """
        self._ensure_service()
        if not self._mcp_service:
            return {"success": False, "error": "MCP 未连接"}
        return await self._mcp_service.analyze_sales_decline(platform=platform, days=days)

    async def run_competitor_analysis(
        self,
        keyword: str = "",
    ) -> dict:
        """
        便捷方法: 竞品分析
        """
        self._ensure_service()
        if not self._mcp_service:
            return {"success": False, "error": "MCP 未连接"}
        return await self._mcp_service.analyze_competitor_prices(keyword=keyword)

    async def run_ad_optimization(
        self,
        platform: str = "internal",
    ) -> dict:
        """
        便捷方法: 广告优化
        """
        self._ensure_service()
        if not self._mcp_service:
            return {"success": False, "error": "MCP 未连接"}
        return await self._mcp_service.optimize_ad_budget(platform=platform)

    async def smart_route(
        self,
        user_query: str,
        platform: str = "",
    ) -> dict:
        """
        智能路由: 根据用户查询自动选择分析场景
        """
        self._ensure_service()
        if not self._mcp_service:
            return {"success": False, "error": "MCP 未连接"}
        return await self._mcp_service.route_intent(user_query, platform)


# 全局适配器
_agent_mcp_adapter: Optional[AgentMCPAdapter] = None


def get_agent_mcp_adapter() -> AgentMCPAdapter:
    """获取 Agent MCP 适配器单例"""
    global _agent_mcp_adapter
    if _agent_mcp_adapter is None:
        _agent_mcp_adapter = AgentMCPAdapter()
    return _agent_mcp_adapter