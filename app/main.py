"""
AI Commerce Growth Agent - 应用入口
多Agent协作的智能电商增长分析系统
Sprint 10: 企业级 AI Agent 平台
"""

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
import os
import time
import uuid
from collections import defaultdict
from datetime import datetime

from app.config import settings
from app.logger import logger, get_context_logger
from api.upload import router as upload_router
from api.chat import router as chat_router
from api.mcp_api import router as mcp_router
from api.dashboard_api import router as dashboard_router
from api.growth_api import router as growth_router
from api.auth_api import router as auth_router
from api.agent_api import router as agent_router
from api.prediction_api import router as prediction_router
from api.llm_api import router as llm_router
from api.copilot_api import router as copilot_router
from api.data_center_api import router as data_center_router
from api.model_center_api import router as model_center_router
from api.knowledge_api import router as knowledge_router


class RateLimitMiddleware(BaseHTTPMiddleware):
    """简单的内存限流中间件（生产环境建议使用Redis）"""

    def __init__(self, app, rate_limit_per_minute: int = 60):
        super().__init__(app)
        self.rate_limit_per_minute = rate_limit_per_minute
        self.request_counts = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        # 动态检查是否启用限流（支持测试环境禁用）
        if os.getenv("ENABLE_RATE_LIMIT", "true").lower() not in ("true", "1", "yes"):
            return await call_next(request)
        if os.getenv("APP_ENV", "") == "testing":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        # 清理1分钟前的请求记录
        if client_ip in self.request_counts:
            self.request_counts[client_ip] = [
                t for t in self.request_counts[client_ip] if now - t < 60
            ]

        # 检查限流
        if len(self.request_counts[client_ip]) >= self.rate_limit_per_minute:
            logger.warning(f"[RateLimit] IP {client_ip} 超过限流 {self.rate_limit_per_minute}/min")
            return Response(
                content='{"detail":"请求过于频繁，请稍后重试"}',
                status_code=429,
                media_type="application/json",
            )

        self.request_counts[client_ip].append(now)
        response = await call_next(request)
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """安全响应头中间件"""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # 添加安全头
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        if settings.app_env == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response


def create_app() -> FastAPI:
    """
    创建并配置 FastAPI 应用

    Returns:
        配置好的 FastAPI 实例
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="企业级 AI Commerce Growth Agent - 多Agent协作平台",
        debug=settings.debug,
    )

    # ==================== 中间件配置 ====================

    # CORS (开发环境开启，生产环境关闭或限制)
    if settings.app_env != "production":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    else:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost", "http://frontend:80"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # 限流中间件（通过环境变量控制，testing环境或ENABLE_RATE_LIMIT=false时禁用）
    _rate_limit_enabled = (
        settings.app_env != "testing"
        and os.getenv("ENABLE_RATE_LIMIT", "true").lower() in ("true", "1", "yes")
    )
    if _rate_limit_enabled:
        app.add_middleware(
            RateLimitMiddleware,
            rate_limit_per_minute=settings.rate_limit_per_minute,
        )

    # 安全头中间件
    app.add_middleware(SecurityHeadersMiddleware)

    # 请求追踪中间件 - 记录 request_id, user_id, latency
    @app.middleware("http")
    async def request_tracing_middleware(request: Request, call_next):
        start_time = time.time()
        request_id = f"req_{int(start_time * 1000)}_{uuid.uuid4().hex[:6]}"

        # 从 Authorization 提取用户ID
        user_id = "anonymous"
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                from services.auth_service import AuthService
                payload = AuthService.decode_token(auth_header[7:])
                if payload:
                    user_id = payload.get("sub", "unknown")
            except Exception:
                pass

        # 记录请求开始
        ctx_logger = get_context_logger(request_id=request_id, user_id=user_id)
        ctx_logger.info(
            f"[Request] {request.method} {request.url.path}",
            method=request.method,
            path=request.url.path,
            query=str(request.query_params),
        )

        response = await call_next(request)

        # 计算耗时
        duration_ms = (time.time() - start_time) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration_ms:.0f}ms"

        # 记录响应
        ctx_logger.info(
            f"[Response] {request.method} {request.url.path} -> {response.status_code} ({duration_ms:.0f}ms)",
            status_code=response.status_code,
            latency_ms=round(duration_ms),
        )

        # 慢请求警告 (>1s)
        if duration_ms > 1000:
            ctx_logger.warning(
                f"[Slow Request] {request.method} {request.url.path} took {duration_ms:.0f}ms",
                latency_ms=round(duration_ms),
            )

        # 错误请求日志
        if response.status_code >= 400:
            ctx_logger.error(
                f"[Error] {request.method} {request.url.path} -> {response.status_code}",
                status_code=response.status_code,
            )

        return response

    # ==================== 路由注册 ====================

    # 认证与用户管理接口
    app.include_router(
        auth_router,
        prefix="/api",
        tags=["认证与用户管理"]
    )

    # Agent监控与成本管理接口
    app.include_router(
        agent_router,
        prefix="/api",
        tags=["Agent监控与成本"]
    )

    # 文件上传分析接口
    app.include_router(
        upload_router,
        prefix="/api",
        tags=["文件分析"]
    )

    # 智能对话分析接口
    app.include_router(
        chat_router,
        prefix="/api",
        tags=["智能分析"]
    )

    # MCP 数据集成接口
    app.include_router(
        mcp_router,
        prefix="/api",
        tags=["MCP数据集成"]
    )

    # Dashboard 仪表盘接口
    app.include_router(
        dashboard_router,
        prefix="/api",
        tags=["Dashboard 仪表盘"]
    )

    # Growth 自主增长接口
    app.include_router(
        growth_router,
        prefix="/api",
        tags=["Growth 自主增长"]
    )

    # Prediction Engine 预测引擎接口
    app.include_router(
        prediction_router,
        prefix="/api",
        tags=["Prediction Engine"]
    )

    # LLM 增强服务接口
    app.include_router(
        llm_router,
        prefix="/api",
        tags=["LLM 增强服务"]
    )

    # Copilot AI 助手接口
    app.include_router(
        copilot_router,
        prefix="/api",
        tags=["Copilot AI 助手"]
    )

    # 数据中心接口
    app.include_router(
        data_center_router,
        prefix="/api",
        tags=["数据中心"]
    )

    # 模型中心接口
    app.include_router(
        model_center_router,
        prefix="/api",
        tags=["模型中心"]
    )

    # 知识库接口
    app.include_router(
        knowledge_router,
        prefix="/api",
        tags=["知识库"]
    )

    # ==================== MCP Gateway 集成 ====================
    from mcp_gateway.server import registry as mcp_registry, app as mcp_app
    from mcp_gateway.security import verify_api_key, rate_limiter, audit_logger
    
    # 注册 MCP 路由到主应用（替代 mount 以避免 SPA 路由冲突）
    @app.get("/mcp/health")
    async def mcp_health():
        """MCP Gateway 健康检查"""
        return {
            "status": "healthy",
            "service": "Commerce MCP Gateway",
            "version": "1.0.0",
            "timestamp": datetime.now().isoformat(),
            "registry": mcp_registry.get_status(),
        }
    
    @app.get("/mcp/status")
    async def mcp_status():
        """MCP Gateway 状态"""
        return {
            "status": "running",
            "version": "1.0.0",
            "registry": mcp_registry.get_status(),
            "stats": mcp_registry.get_stats(),
        }
    
    @app.get("/mcp/tools")
    async def mcp_tools_list(platform: str = "", category: str = ""):
        """列出 MCP 工具"""
        tools = mcp_registry.list_tools(platform=platform, category=category)
        return {"tools": [t.model_dump() for t in tools], "total": len(tools)}
    
    @app.post("/mcp")
    async def mcp_endpoint(request: Request):
        """MCP JSON-RPC 入口"""
        try:
            body = await request.json()
            from mcp_gateway.protocols import MCPRequest
            mcp_request = MCPRequest(**body)
        except Exception as e:
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=400,
                content={
                    "jsonrpc": "2.0",
                    "success": False,
                    "error": {"code": -32700, "message": f"解析错误: {str(e)}"},
                },
            )
        
        if mcp_request.method == "tools/list":
            tools = mcp_registry.list_tools(
                platform=mcp_request.params.get("platform", ""),
                category=mcp_request.params.get("category", ""),
            )
            from mcp_gateway.protocols import MCPResponse
            return MCPResponse(
                success=True,
                result={"tools": [t.model_dump() for t in tools]},
                id=mcp_request.id,
            ).model_dump()
        
        elif mcp_request.method == "tools/call":
            response = await mcp_registry.call_tool(mcp_request)
            return response.model_dump()
        
        elif mcp_request.method == "tools/discover":
            intent = mcp_request.params.get("intent", "")
            platform = mcp_request.params.get("platform", "")
            tool_name = mcp_registry.resolve_tool(intent, platform)
            from mcp_gateway.protocols import MCPResponse
            return MCPResponse(
                success=True,
                result={"matched_tool": tool_name, "intent": intent},
                id=mcp_request.id,
            ).model_dump()
        
        elif mcp_request.method == "ping":
            from mcp_gateway.protocols import MCPResponse
            return MCPResponse(success=True, result="pong", id=mcp_request.id).model_dump()
        
        else:
            from fastapi.responses import JSONResponse
            from mcp_gateway.protocols import MCPResponse
            return JSONResponse(
                status_code=400,
                content=MCPResponse(
                    success=False,
                    error={"code": -32601, "message": f"未知方法: {mcp_request.method}"},
                    id=mcp_request.id,
                ).model_dump(),
            )
    
    @app.post("/mcp/route")
    async def mcp_route(request: Request):
        """智能路由"""
        try:
            body = await request.json()
            intent = body.get("intent", "")
            preferred_platform = body.get("preferred_platform", "")
            tool_name = mcp_registry.resolve_tool(intent, preferred_platform)
            if tool_name:
                tool_info = mcp_registry.get_tool_info(tool_name)
                return {
                    "success": True,
                    "matched_tool": tool_name,
                    "tool_info": tool_info.model_dump() if tool_info else None,
                    "next_step": "call_tool",
                }
            return {"success": False, "matched_tool": None, "message": "未找到匹配工具"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @app.post("/mcp/auth")
    async def mcp_auth(request: Request):
        """平台授权"""
        try:
            body = await request.json()
            platform = body.get("platform", "")
            app_key = body.get("app_key", "")
            app_secret = body.get("app_secret", "")
            
            audit_logger.log_event(
                event_type="platform_auth",
                action="configure",
                user="api_client",
                platform=platform,
                details={"app_key_hash": app_key[:4] + "****" if app_key else ""},
                status="success",
            )
            return {"status": "pending", "platform": platform, "message": "授权配置已接收"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    @app.post("/mcp/sync")
    async def mcp_sync(request: Request):
        """数据同步"""
        try:
            body = await request.json()
            platform = body.get("platform", "")
            return {"status": "pending", "platform": platform, "message": "同步任务已触发"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    logger.info("[MCP Gateway] 路由已注册到主应用")

    # MCP Gateway API 路由（前端调用的简化版本）
    @app.get("/api/mcp/status")
    async def mcp_gateway_status():
        """MCP Gateway 状态"""
        try:
            platform_list = [p.to_dict() for p in mcp_registry.list_platforms()]
            return {
                "status": "running",
                "tools": len(mcp_registry.list_tools()),
                "platforms": platform_list,
                "stats": mcp_registry.get_stats(),
            }
        except Exception as e:
            logger.error(f"MCP status error: {e}")
            return {"status": "error", "message": str(e)}

    @app.get("/api/mcp/tools")
    async def mcp_gateway_tools(platform: str = "", category: str = ""):
        """列出MCP工具"""
        try:
            tools = mcp_registry.list_tools(platform=platform, category=category)
            return {"tools": [t.model_dump() for t in tools], "total": len(tools)}
        except Exception as e:
            return {"error": str(e)}

    # ==================== 前端 Dashboard 集成 ====================
    FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")

    # ==================== 健康检查（放在前端通配路由之前） ====================
    @app.get("/health")
    async def health_check():
        """健康检查接口"""
        return {
            "status": "healthy",
            "app_name": settings.app_name,
            "version": settings.app_version,
            "architecture": "multi-agent",
            "edition": "enterprise",
            "env": settings.app_env,
            "agents": [
                "supervisor",
                "sales_agent",
                "user_agent",
                "competitive_agent",
                "content_agent",
                "advertising_agent",
                "strategy_agent",
                "insight_agent",
                "report_generator",
                "planner_agent",
                "executor_agent",
                "evaluator_agent",
            ],
            "enterprise_features": {
                "rbac": True,
                "multi_tenant": True,
                "agent_trace": True,
                "llm_cost_tracking": True,
                "prompt_management": True,
                "evaluation_system": True,
                "audit_logging": True,
                "rate_limit": getattr(settings, "enable_rate_limit", True),
            },
            "timestamp": datetime.now().isoformat(),
        }

    if os.path.isdir(FRONTEND_DIST):
        # 挂载静态资源
        app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

        @app.get("/")
        async def serve_frontend():
            """返回前端 index.html"""
            return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))

        @app.get("/{full_path:path}")
        async def spa_fallback(full_path: str):
            """SPA 路由回退 - 前端路由返回 index.html"""
            # API、MCP 和文档路由不在此处理（已在上方注册）
            if full_path.startswith("api/") or full_path.startswith("mcp/") or full_path in ("health", "docs", "redoc", "openapi.json", "docs/oauth2-redirect", "favicon.svg", "icons.svg"):
                from fastapi import HTTPException
                raise HTTPException(status_code=404, detail="Not Found")
            # 检查是否为静态文件请求
            file_path = os.path.join(FRONTEND_DIST, full_path)
            if os.path.isfile(file_path):
                return FileResponse(file_path)
            # SPA fallback - 返回 index.html
            return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
    else:
        # 前端未构建时的临时页面
        @app.get("/")
        async def root():
            return HTMLResponse(content="<html><body><h1>AI Commerce Growth Agent</h1><p>前端未构建。请运行: cd frontend && npm run build</p><p>API文档: <a href='/docs'>/docs</a></p></body></html>")

    # ==================== 启动事件 ====================
    @app.on_event("startup")
    async def startup_event():
        """应用启动时执行"""
        logger.info(f"{settings.app_name} v{settings.app_version} (企业版) 启动成功",
                    event="app_startup",
                    env=settings.app_env,
                    debug=settings.debug)
        logger.info("架构: Multi-Agent Collaboration + Enterprise Platform",
                    architecture="multi-agent+enterprise")
        logger.info("企业级能力: RBAC | 多租户 | Trace | 成本 | Prompt | 评估",
                    enterprise_features="full")
        logger.info("默认账号: admin/admin123, operator/operator123, analyst/analyst123",
                    default_credentials="admin/admin123, operator/operator123")

    @app.on_event("shutdown")
    async def shutdown_event():
        """应用关闭时执行"""
        logger.info("应用正在关闭...", event="app_shutdown")

    return app


# 创建应用实例
app = create_app()
