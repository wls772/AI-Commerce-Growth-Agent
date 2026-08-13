#!/usr/bin/env python3
"""
MCP Server 启动脚本
启动独立的 MCP 服务，为 AI Agent 提供数据接口
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from mcp.server import MCPServer, MCPToolCall, BaseMCPTool
from mcp.database import MCPDatabase
from app.logger import logger


# ==================== 初始化 ====================

# 创建 FastAPI 应用
app = FastAPI(
    title="Commerce MCP Server",
    description="电商数据智能接入层 - 统一数据接口服务",
    version="0.1.0",
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化 MCP Server
mcp_server = MCPServer()

# 初始化数据库
mcp_db = MCPDatabase()


# ==================== 注册工具 ====================

class HealthCheckTool(BaseMCPTool):
    """健康检查工具"""
    name = "health_check"
    description = "检查 MCP Server 健康状态"
    category = "system"
    
    def execute(self, **kwargs) -> dict:
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "database": mcp_db.get_data_summary(),
            "server": mcp_server.get_server_status(),
        }


# 注册系统工具
mcp_server.register_tool(HealthCheckTool())


# ==================== API 路由 ====================

class ToolCallRequest(BaseModel):
    """工具调用请求"""
    tool_name: str
    arguments: dict = {}
    session_id: Optional[str] = None


class ToolCallResponse(BaseModel):
    """工具调用响应"""
    success: bool
    tool_name: str
    result: Optional[dict] = None
    error: Optional[str] = None
    execution_time_ms: int


@app.get("/health", summary="健康检查")
async def health_check():
    """获取服务器健康状态"""
    return mcp_server.get_server_status()


@app.get("/tools", summary="获取可用工具列表")
async def list_tools():
    """获取所有可用工具"""
    tools = mcp_server.get_available_tools()
    return {
        "total": len(tools),
        "tools": [tool.model_dump() for tool in tools],
    }


@app.post("/tools/call", summary="调用工具")
async def call_tool(request: ToolCallRequest):
    """执行工具调用"""
    mcp_request = MCPToolCall(
        tool_name=request.tool_name,
        arguments=request.arguments,
        session_id=request.session_id,
    )
    result = mcp_server.call_tool(mcp_request)
    
    return ToolCallResponse(
        success=result.success,
        tool_name=result.tool_name,
        result=result.result,
        error=result.error,
        execution_time_ms=result.execution_time_ms,
    )


@app.get("/database/summary", summary="获取数据汇总")
async def get_database_summary():
    """获取数据库数据汇总"""
    return mcp_db.get_data_summary()


@app.get("/sync/logs", summary="获取同步日志")
async def get_sync_logs(source: str = "", limit: int = 20):
    """获取数据同步日志"""
    return {
        "logs": mcp_db.get_sync_logs(source=source, limit=limit),
    }


# ==================== 启动事件 ====================

@app.on_event("startup")
async def startup_event():
    """服务器启动事件"""
    logger.info("=" * 50)
    logger.info("Commerce MCP Server 启动")
    logger.info(f"服务器状态: {mcp_server.get_server_status()}")
    logger.info("=" * 50)


@app.on_event("shutdown")
async def shutdown_event():
    """服务器关闭事件"""
    logger.info("Commerce MCP Server 关闭")


# ==================== 运行 ====================

if __name__ == "__main__":
    import uvicorn
    from datetime import datetime
    
    logger.info("启动 MCP Server...")
    logger.info("API 文档: http://localhost:8001/docs")
    
    uvicorn.run(
        "mcp.server:app",
        host="0.0.0.0",
        port=8001,
        reload=False,
    )
