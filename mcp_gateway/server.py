"""
MCP Gateway Server - FastAPI HTTP Server
==========================================

提供标准 MCP JSON-RPC over HTTP 接口：
- POST /mcp/          MCP 工具调用
- GET  /mcp/tools     列出可用工具
- GET  /mcp/status    网关状态
- POST /mcp/auth      OAuth 认证
- POST /mcp/sync      触发数据同步

设计：
- FastAPI + async 全异步处理
- 请求/响应符合 MCP JSON-RPC 2.0 规范
- JWT Token 认证
- CORS 跨域支持
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.logger import logger
from .protocols import MCPRequest, MCPResponse, PlatformConfig
from .registry import ToolRegistry
from .security import (
    rate_limiter,
    verify_api_key,
    audit_logger,
    token_encryption,
    hash_sensitive_data,
)


# ==================== 应用实例 ====================

registry = ToolRegistry()

app = FastAPI(
    title="Commerce MCP Gateway",
    description="统一电商数据访问层 - MCP 协议网关",
    version="1.0.0",
    docs_url="/mcp/docs",
    redoc_url="/mcp/redoc",
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 安全中间件 ====================
@app.middleware("http")
async def security_middleware(request: Request, call_next):
    """
    安全中间件：
    1. API Key 验证（可选，根据 X-API-Key header）
    2. Rate Limiting
    3. 审计日志
    """
    # 跳过健康检查和文档
    if request.url.path in ("/mcp/health", "/mcp/docs", "/mcp/redoc", "/mcp/openapi.json"):
        return await call_next(request)

    # API Key 验证
    api_key = request.headers.get("X-API-Key", "")
    if api_key and not verify_api_key(api_key):
        return JSONResponse(
            status_code=401,
            content={"success": False, "error": "Invalid API Key"},
        )

    # Rate Limiting
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{request.url.path}"
    if not rate_limiter.is_allowed(rate_key):
        audit_logger.log_event(
            event_type="rate_limit",
            action="blocked",
            user=client_ip,
            platform=request.url.path,
            status="blocked",
        )
        return JSONResponse(
            status_code=429,
            content={"success": False, "error": "Rate limit exceeded"},
        )

    # 审计日志
    audit_logger.log_event(
        event_type="mcp_request",
        action=f"{request.method} {request.url.path}",
        user=client_ip,
        platform="",
        details={"method": request.method, "path": request.url.path},
        status="success",
    )

    response = await call_next(request)
    return response

# 注意: 工具注册在文件末尾的 _init_tools() 中调用
# 避免函数定义顺序问题


# ==================== 请求/响应模型 ====================

class AuthRequest(BaseModel):
    platform: str
    app_key: str = ""
    app_secret: str = ""
    access_token: str = ""


class SyncRequest(BaseModel):
    platform: str = ""
    days: int = 7
    data_types: list[str] = ["products", "orders", "reviews", "ads"]


class RoutingRequest(BaseModel):
    intent: str
    preferred_platform: str = ""


# ==================== 路由 ====================

@app.get("/mcp/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "Commerce MCP Gateway",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "registry": registry.get_status(),
    }


@app.get("/mcp/status")
async def gateway_status():
    """网关状态"""
    return {
        "status": "running",
        "version": "1.0.0",
        "uptime_start": "TBD",
        "registry": registry.get_status(),
        "stats": registry.get_stats(),
    }


@app.get("/mcp/tools")
async def list_tools(platform: str = "", category: str = ""):
    """
    列出可用 MCP 工具

    对应 MCP 协议: tools/list
    """
    tools = registry.list_tools(platform=platform, category=category)
    return {
        "tools": [t.model_dump() for t in tools],
        "total": len(tools),
    }


@app.post("/mcp")
async def mcp_endpoint(request: Request):
    """
    MCP 主入口 - JSON-RPC over HTTP

    支持方法：
    - tools/list:    列出工具
    - tools/call:    调用工具
    - resources/list: 列出资源
    """
    try:
        body = await request.json()
        mcp_request = MCPRequest(**body)
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={
                "jsonrpc": "2.0",
                "success": False,
                "error": {"code": -32700, "message": f"解析错误: {str(e)}"},
            },
        )

    # 路由处理
    if mcp_request.method == "tools/list":
        tools = registry.list_tools(
            platform=mcp_request.params.get("platform", ""),
            category=mcp_request.params.get("category", ""),
        )
        return MCPResponse(
            success=True,
            result={"tools": [t.model_dump() for t in tools]},
            id=mcp_request.id,
        ).model_dump()

    elif mcp_request.method == "tools/call":
        response = await registry.call_tool(mcp_request)
        return response.model_dump()

    elif mcp_request.method == "tools/discover":
        # 智能路由发现
        intent = mcp_request.params.get("intent", "")
        platform = mcp_request.params.get("platform", "")
        tool_name = registry.resolve_tool(intent, platform)
        return MCPResponse(
            success=True,
            result={"matched_tool": tool_name, "intent": intent},
            id=mcp_request.id,
        ).model_dump()

    elif mcp_request.method == "ping":
        return MCPResponse(
            success=True,
            result="pong",
            id=mcp_request.id,
        ).model_dump()

    else:
        return JSONResponse(
            status_code=400,
            content=MCPResponse(
                success=False,
                error={
                    "code": -32601,
                    "message": f"未知方法: {mcp_request.method}",
                    "supported_methods": [
                        "tools/list",
                        "tools/call",
                        "tools/discover",
                        "ping",
                    ],
                },
                id=mcp_request.id,
            ).model_dump(),
        )


@app.post("/mcp/auth")
async def authenticate_platform(req: AuthRequest):
    """
    OAuth 认证端点

    支持：
    - taobao: 淘宝开放平台 OAuth
    - jd:    京东开放平台 OAuth
    
    安全措施：
    - App Secret 使用 Fernet 加密存储
    - 审计日志记录认证操作
    """
    # 记录认证操作
    audit_logger.log_event(
        event_type="platform_auth",
        action="configure",
        user="api_client",
        platform=req.platform,
        details={
            "app_key_hash": hash_sensitive_data(req.app_key) if req.app_key else "",
        },
        status="success",
    )

    # 加密存储敏感数据
    encrypted_secret = ""
    if req.app_secret:
        encrypted_secret = token_encryption.encrypt(req.app_secret)

    return {
        "status": "pending",
        "message": f"平台 {req.platform} 认证接口待实现",
        "config_received": {
            "platform": req.platform,
            "app_key": "***" if req.app_key else "",
            "secret_encrypted": bool(encrypted_secret),
        },
    }


@app.post("/mcp/sync")
async def trigger_sync(req: SyncRequest):
    """
    触发数据同步

    支持：
    - 指定平台/指定类型同步
    - 全量同步
    """
    # TODO: Step 6 实现数据同步调度
    return {
        "status": "pending",
        "message": f"数据同步服务待实现",
        "params": req.model_dump(),
    }


@app.post("/mcp/route")
async def intelligent_route(req: RoutingRequest):
    """
    智能路由接口

    根据用户意图推荐最佳工具
    """
    tool_name = registry.resolve_tool(req.intent, req.preferred_platform)
    if tool_name:
        tool_info = registry.get_tool_info(tool_name)
        return {
            "success": True,
            "matched_tool": tool_name,
            "tool_info": tool_info.model_dump() if tool_info else None,
            "next_step": "call_tool",
        }
    else:
        return {
            "success": False,
            "matched_tool": None,
            "available_tools": [t.name for t in registry.list_tools()],
            "suggestion": "请提供更多上下文信息",
        }


@app.get("/mcp/calls")
async def get_call_history(limit: int = 100):
    """获取工具调用历史"""
    return {
        "calls": registry.get_call_history(limit),
        "stats": registry.get_stats(),
    }


def create_app() -> FastAPI:
    """工厂函数：创建并配置 FastAPI 应用"""
    return app


def _register_mock_tools():
    """注册 Mock 工具（演示用）- 所有5个核心工具"""
    from .protocols import ToolDefinition, ToolParameter
    from .tools.product_tools import ProductTools
    from .tools.order_tools import OrderTools
    from .tools.review_tools import ReviewTools
    from .tools.ads_tools import AdsTools

    product_tools = ProductTools()
    order_tools = OrderTools()
    review_tools = ReviewTools()
    ads_tools = AdsTools()

    # 1. search_products
    registry.register_tool(
        ToolDefinition(
            name="internal_search_products",
            description="搜索商品 - 根据关键词查找商品列表（Mock数据）",
            category="product",
            platform="internal",
            parameters=[
                ToolParameter(name="keyword", description="搜索关键词"),
                ToolParameter(name="category", description="商品分类"),
                ToolParameter(name="limit", type="integer", description="返回数量"),
            ],
        ),
        product_tools.search_products,
    )

    # 2. get_product_detail
    registry.register_tool(
        ToolDefinition(
            name="internal_get_product_detail",
            description="获取商品详情 - 包括价格/库存/销量/评价（Mock数据）",
            category="product",
            platform="internal",
            parameters=[
                ToolParameter(name="product_id", description="商品ID"),
            ],
        ),
        product_tools.get_product_detail,
    )

    # 3. get_orders
    registry.register_tool(
        ToolDefinition(
            name="internal_get_orders",
            description="获取订单数据 - 订单量/GMV/商品销售情况（Mock数据）",
            category="order",
            platform="internal",
            parameters=[
                ToolParameter(name="start_date", description="开始日期"),
                ToolParameter(name="end_date", description="结束日期"),
                ToolParameter(name="status", description="订单状态"),
            ],
        ),
        order_tools.get_orders,
    )

    # 4. analyze_reviews
    registry.register_tool(
        ToolDefinition(
            name="internal_analyze_reviews",
            description="分析用户评价 - 好评/差评关键词、用户痛点（Mock数据）",
            category="review",
            platform="internal",
            parameters=[
                ToolParameter(name="product_id", description="商品ID"),
                ToolParameter(name="sentiment", description="情感倾向 positive/negative"),
                ToolParameter(name="limit", type="integer", description="返回数量"),
            ],
        ),
        review_tools.analyze_reviews,
    )

    # 5. get_ads_report
    registry.register_tool(
        ToolDefinition(
            name="internal_get_ads_report",
            description="获取广告数据 - 曝光/点击/消耗/成交/ROI（Mock数据）",
            category="ads",
            platform="internal",
            parameters=[
                ToolParameter(name="start_date", description="开始日期"),
                ToolParameter(name="end_date", description="结束日期"),
                ToolParameter(name="campaign_id", description="广告活动ID"),
            ],
        ),
        ads_tools.get_ads_report,
    )

    logger.info(f"[Gateway] Mock 工具注册完成 (5个核心工具)")


def _register_platform_tools():
    """注册平台连接器与工具（Taobao/JD）"""
    from .protocols import ToolDefinition, ToolParameter, PlatformConfig
    from .connectors.taobao.api_client import TaobaoAPIClient
    from .connectors.jd.api_client import JDAPIClient

    # 淘宝连接器（Mock模式）
    taobao_config = PlatformConfig(
        platform="taobao",
        app_key="demo_taobao_key",
        app_secret="demo_taobao_secret",
    )
    taobao_client = TaobaoAPIClient(taobao_config)
    registry.register_connector("taobao", taobao_client)

    # 京东连接器（Mock模式）
    jd_config = PlatformConfig(
        platform="jd",
        app_key="demo_jd_key",
        app_secret="demo_jd_secret",
    )
    jd_client = JDAPIClient(jd_config)
    registry.register_connector("jd", jd_client)

    # 注册淘宝工具
    registry.register_tool(
        ToolDefinition(
            name="taobao_search_products",
            description="淘宝商品搜索",
            category="product",
            platform="taobao",
            parameters=[
                ToolParameter(name="keyword", description="搜索关键词"),
                ToolParameter(name="category", description="商品分类"),
                ToolParameter(name="limit", type="integer", description="返回数量"),
            ],
        ),
        taobao_client.search_products,
    )

    registry.register_tool(
        ToolDefinition(
            name="taobao_get_orders",
            description="淘宝订单查询",
            category="order",
            platform="taobao",
            parameters=[
                ToolParameter(name="start_date", description="开始日期"),
                ToolParameter(name="end_date", description="结束日期"),
            ],
        ),
        taobao_client.get_orders,
    )

    registry.register_tool(
        ToolDefinition(
            name="taobao_analyze_reviews",
            description="淘宝评价分析",
            category="review",
            platform="taobao",
            parameters=[
                ToolParameter(name="product_id", description="商品ID"),
                ToolParameter(name="limit", type="integer", description="返回数量"),
            ],
        ),
        taobao_client.analyze_reviews,
    )

    # 注册京东工具
    registry.register_tool(
        ToolDefinition(
            name="jd_search_products",
            description="京东商品搜索",
            category="product",
            platform="jd",
            parameters=[
                ToolParameter(name="keyword", description="搜索关键词"),
                ToolParameter(name="category", description="商品分类"),
                ToolParameter(name="limit", type="integer", description="返回数量"),
            ],
        ),
        jd_client.search_products,
    )

    registry.register_tool(
        ToolDefinition(
            name="jd_get_orders",
            description="京东订单查询",
            category="order",
            platform="jd",
            parameters=[
                ToolParameter(name="start_date", description="开始日期"),
                ToolParameter(name="end_date", description="结束日期"),
            ],
        ),
        jd_client.get_orders,
    )

    registry.register_tool(
        ToolDefinition(
            name="jd_analyze_reviews",
            description="京东评价分析",
            category="review",
            platform="jd",
            parameters=[
                ToolParameter(name="product_id", description="商品ID"),
                ToolParameter(name="limit", type="integer", description="返回数量"),
            ],
        ),
        jd_client.analyze_reviews,
    )

    logger.info("[Gateway] 平台工具注册完成 (淘宝+京东)")


def _init_tools():
    """初始化所有工具（在函数定义完成后调用）"""
    _register_mock_tools()
    _register_platform_tools()
    logger.info("[Gateway] 所有 MCP Tools 初始化完成")


# 自动初始化
_init_tools()