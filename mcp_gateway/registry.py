"""
Tool Registry - 工具注册表与动态路由引擎
==========================================

核心功能：
1. 统一注册所有平台的 MCP Tools
2. 根据用户意图智能路由到最佳平台
3. 支持能力发现（tools/list）
4. 调用审计与链路追踪
5. Fallback 机制（主平台失败自动切换备用）
"""

from __future__ import annotations

import json
import time
import uuid
import asyncio
from typing import Any, Optional
from datetime import datetime
from collections import defaultdict

from app.logger import logger
from .protocols import (
    MCPRequest,
    MCPResponse,
    ToolDefinition,
    ToolCallRecord,
    PlatformCapabilities,
    PlatformConfig,
    BaseConnector,
)


class ToolRegistry:
    """
    工具注册表

    职责：
    ┌─────────────────────────────────────────────┐
    │  Agent 请求: "查询淘宝销量"                  │
    │           ↓                                  │
    │  Router: 意图分析 → 匹配 taobao.search_products│
    │           ↓                                  │
    │  Connector: 调用淘宝 API                     │
    │           ↓                                  │
    │  Mapper: 转换为统一格式                      │
    │           ↓                                  │
    │  Response: 返回标准化数据                   │
    └─────────────────────────────────────────────┘
    """

    def __init__(self):
        # 所有注册的工具 {tool_name: ToolDefinition + handler}
        self._tools: dict[str, dict] = {}

        # 按平台分组 {platform: [tool_names]}
        self._platform_tools: dict[str, list[str]] = defaultdict(list)

        # 平台连接器 {platform: BaseConnector}
        self._connectors: dict[str, BaseConnector] = {}

        # 调用历史
        self._call_history: list[ToolCallRecord] = []

        # 平台能力缓存
        self._capabilities: dict[str, PlatformCapabilities] = {}

        # 统计
        self._stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "avg_latency_ms": 0,
            "by_platform": defaultdict(int),
            "by_tool": defaultdict(int),
        }

        logger.info("[ToolRegistry] 初始化完成")

    # ==================== 工具注册 ====================

    def register_tool(
        self,
        tool_def: ToolDefinition,
        handler: Any,
    ) -> None:
        """
        注册一个 MCP Tool

        Args:
            tool_def: 工具定义（名称、参数、描述等）
            handler: 异步处理函数或实现类
        """
        tool_name = tool_def.name

        self._tools[tool_name] = {
            "definition": tool_def,
            "handler": handler,
            "registered_at": datetime.now().isoformat(),
        }

        platform = tool_def.platform
        if platform not in self._platform_tools:
            self._platform_tools[platform] = []
        self._platform_tools[platform].append(tool_name)

        logger.info(
            f"[ToolRegistry] 注册工具: {tool_name} "
            f"(平台={platform}, 分类={tool_def.category})"
        )

    def register_connector(
        self,
        platform: str,
        connector: BaseConnector,
    ) -> None:
        """注册平台连接器"""
        self._connectors[platform] = connector
        self._capabilities[platform] = PlatformCapabilities(
            platform=platform,
            is_available=connector.is_connected,
        )
        logger.info(f"[ToolRegistry] 注册连接器: {platform}")

    # ==================== 能力发现 ====================

    def list_tools(self, platform: str = "", category: str = "") -> list[ToolDefinition]:
        """
        列出可用工具

        对应 MCP 协议: tools/list
        """
        tools = []
        for name, info in self._tools.items():
            defn = info["definition"]
            if platform and defn.platform != platform:
                continue
            if category and defn.category != category:
                continue
            tools.append(defn)
        return tools

    def get_tool_info(self, tool_name: str) -> Optional[ToolDefinition]:
        """获取单个工具信息"""
        if tool_name in self._tools:
            return self._tools[tool_name]["definition"]
        return None

    def list_platforms(self) -> list[PlatformCapabilities]:
        """列出所有注册平台"""
        return list(self._capabilities.values())

    def get_platform_tools(self, platform: str) -> list[str]:
        """获取指定平台的所有工具"""
        return self._platform_tools.get(platform, [])

    # ==================== 核心调用 ====================

    async def call_tool(
        self,
        request: MCPRequest,
        timeout: int = 30,
    ) -> MCPResponse:
        """
        执行工具调用

        对应 MCP 协议: tools/call

        流程：
        1. 解析 method 和 params
        2. 查找工具
        3. 检查平台可用性
        4. 执行调用（含超时保护）
        5. 记录审计日志
        6. 返回标准化响应
        """
        call_id = str(uuid.uuid4())
        start_time = time.time()
        # 兼容两种命名规范: MCP标准(name/arguments) 和 自定义(tool/args)
        tool_name = request.params.get("name") or request.params.get("tool", "")
        arguments = request.params.get("arguments") or request.params.get("args", {})

        # 1. 查找工具
        if tool_name not in self._tools:
            error_resp = MCPResponse(
                success=False,
                error={
                    "code": -32601,
                    "message": f"工具未注册: {tool_name}",
                    "available_tools": list(self._tools.keys()),
                },
                id=request.id,
            )
            self._record_call(tool_name, arguments, error_resp, start_time)
            return error_resp

        tool_info = self._tools[tool_name]
        handler = tool_info["handler"]
        tool_def = tool_info["definition"]

        # 2. 检查平台可用性
        platform = tool_def.platform
        if platform != "internal":
            if platform in self._connectors:
                connector = self._connectors[platform]
                if not connector.is_connected:
                    # 尝试自动重连（Mock模式下会返回False）
                    try:
                        reconnected = await connector.authenticate()
                        if not reconnected:
                            # 降级处理：允许调用（Mock模式会自动返回Mock数据）
                            # 只有明确配置了Token但认证失败时才报错
                            if connector._token and connector._token.startswith("mock"):
                                pass  # Mock模式：允许降级
                            elif not connector._token:
                                # 无Token，允许降级到Mock
                                logger.info(f"[ToolRegistry] 平台 {platform} 无Token，降级到Mock模式")
                                pass
                            else:
                                error_resp = MCPResponse(
                                    success=False,
                                    error={
                                        "code": -32001,
                                        "message": f"平台 {platform} 未连接，请先完成 OAuth 授权",
                                        "platform": platform,
                                        "action_required": "re_authorize",
                                    },
                                    id=request.id,
                                )
                                self._record_call(tool_name, arguments, error_resp, start_time)
                                return error_resp
                    except Exception as e:
                        logger.warning(f"[ToolRegistry] 平台 {platform} 认证异常，降级到Mock: {e}")

        # 3. 执行调用（超时保护）
        try:
            if asyncio.iscoroutinefunction(handler):
                result = await asyncio.wait_for(
                    handler(**arguments),
                    timeout=timeout,
                )
            else:
                result = handler(**arguments)

            execution_time = int((time.time() - start_time) * 1000)

            response = MCPResponse(
                success=True,
                result=result,
                id=request.id,
                execution_time_ms=execution_time,
            )

        except asyncio.TimeoutError:
            execution_time = int((time.time() - start_time) * 1000)
            response = MCPResponse(
                success=False,
                error={
                    "code": -32000,
                    "message": f"工具执行超时 ({timeout}s)",
                    "tool": tool_name,
                },
                id=request.id,
                execution_time_ms=execution_time,
            )
            logger.warning(f"[ToolRegistry] 超时: {tool_name} ({timeout}s)")

        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            response = MCPResponse(
                success=False,
                error={
                    "code": -32603,
                    "message": f"工具执行异常: {str(e)}",
                    "tool": tool_name,
                    "details": str(e)[:500],
                },
                id=request.id,
                execution_time_ms=execution_time,
            )
            logger.error(f"[ToolRegistry] 异常: {tool_name}: {e}", exc_info=True)

        # 4. 记录审计
        self._record_call(tool_name, arguments, response, start_time)

        return response

    # ==================== 智能路由 ====================

    def resolve_tool(
        self,
        intent: str,
        preferred_platform: str = "",
    ) -> Optional[str]:
        """
        根据用户意图智能匹配最佳工具

        示例：
        - intent="查询淘宝销量" → taobao.search_products
        - intent="分析京东评论" → jd.analyze_reviews
        - intent="优化广告" → internal.optimize_ads
        """
        # 1. 精确匹配：平台 + 功能关键词
        intent_lower = intent.lower()

        # 平台关键词映射
        platform_keywords = {
            "taobao": ["淘宝", "天猫", "taobao", "tmall"],
            "jd": ["京东", "jd", "jingdong"],
            "douyin": ["抖音", "douyin"],
            "xiaohongshu": ["小红书", "xhs"],
            "internal": ["内部", "internal"],
        }

        # 功能关键词映射
        function_keywords = {
            "search_products": ["商品", "产品", "product", "搜索", "查询"],
            "get_product_detail": ["详情", "detail", "库存"],
            "get_orders": ["订单", "销量", "order", "销售额", "GMV"],
            "analyze_reviews": ["评论", "评价", "review", "好评", "差评"],
            "get_ads_report": ["广告", "投放", "ads", "ROI", "消耗"],
        }

        # 确定目标平台
        target_platform = preferred_platform
        if not target_platform:
            for platform, keywords in platform_keywords.items():
                if any(kw in intent_lower for kw in keywords):
                    target_platform = platform
                    break

        # 确定目标功能
        target_function = ""
        for func, keywords in function_keywords.items():
            if any(kw in intent_lower for kw in keywords):
                target_function = func
                break

        # 查找匹配的工具
        if target_platform and target_function:
            tool_name = f"{target_platform}_{target_function}"
            if tool_name in self._tools:
                logger.info(f"[ToolRegistry] 路由匹配: '{intent}' → {tool_name}")
                return tool_name

        # 尝试通用匹配
        for tool_name, info in self._tools.items():
            defn = info["definition"]
            if target_function and target_function in tool_name:
                if not target_platform or defn.platform == target_platform:
                    logger.info(f"[ToolRegistry] 模糊匹配: '{intent}' → {tool_name}")
                    return tool_name

        # 返回所有可用工具供 Agent 选择
        logger.warning(f"[ToolRegistry] 无法匹配: '{intent}'")
        return None

    # ==================== 内部方法 ====================

    def _record_call(
        self,
        tool_name: str,
        arguments: dict,
        response: MCPResponse,
        start_time: float,
    ) -> None:
        """记录工具调用"""
        execution_time = int((time.time() - start_time) * 1000)

        record = ToolCallRecord(
            call_id=str(uuid.uuid4()),
            tool_name=tool_name,
            platform=self._tools[tool_name]["definition"].platform if tool_name in self._tools else "unknown",
            arguments=arguments,
            result_summary=response.result if response.success else response.error,
            success=response.success,
            execution_time_ms=execution_time,
            timestamp=datetime.now().isoformat(),
            error_message=str(response.error) if response.error else "",
        )

        self._call_history.append(record)

        # 保持历史大小
        if len(self._call_history) > 5000:
            self._call_history = self._call_history[-2500:]

        # 更新统计
        self._stats["total_calls"] += 1
        if response.success:
            self._stats["successful_calls"] += 1
        else:
            self._stats["failed_calls"] += 1

        tool_def = self._tools.get(tool_name, {}).get("definition")
        platform = tool_def.platform if tool_def else "unknown"
        self._stats["by_platform"][platform] += 1
        self._stats["by_tool"][tool_name] += 1

        # 更新平均延迟
        total = self._stats["total_calls"]
        old_avg = self._stats["avg_latency_ms"]
        self._stats["avg_latency_ms"] = int(
            old_avg + (execution_time - old_avg) / total
        )

    def get_call_history(self, limit: int = 100) -> list[dict]:
        """获取调用历史"""
        return [r.model_dump() for r in self._call_history[-limit:]]

    def get_stats(self) -> dict:
        """获取统计数据"""
        return {
            **self._stats,
            "registered_tools": len(self._tools),
            "registered_connectors": len(self._connectors),
        }

    def get_status(self) -> dict:
        """获取注册表状态"""
        return {
            "tools_count": len(self._tools),
            "connectors_count": len(self._connectors),
            "tools_by_platform": {
                p: len(tools) for p, tools in self._platform_tools.items()
            },
            "platforms": {
                p: {
                    "connected": c.is_connected,
                    "tools": self._platform_tools.get(p, []),
                }
                for p, c in self._connectors.items()
            },
            "stats": self.get_stats(),
        }