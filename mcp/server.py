"""
MCP Server - 核心服务实现
提供统一的工具注册、路由、执行能力

设计思路：
1. 轻量 MCP 协议：自定义 JSON-RPC 风格的工具调用协议
2. Tool Registry：集中管理所有工具，支持动态注册
3. 会话管理：每个会话独立执行上下文
4. 错误处理：统一的错误响应格式
"""

import json
import time
import uuid
from typing import Any, Callable, Optional
from datetime import datetime

from pydantic import BaseModel, Field

from app.logger import logger


# ==================== 数据模型 ====================

class MCPToolCall(BaseModel):
    """工具调用请求"""
    tool_name: str = Field(..., description="工具名称")
    arguments: dict = Field(default_factory=dict, description="工具参数")
    session_id: Optional[str] = Field(default=None, description="会话ID")


class MCPToolResult(BaseModel):
    """工具调用结果"""
    success: bool = Field(default=True, description="是否成功")
    tool_name: str = Field(..., description="工具名称")
    result: Any = Field(default=None, description="工具执行结果")
    error: Optional[str] = Field(default=None, description="错误信息")
    execution_time_ms: int = Field(default=0, description="执行耗时")
    tool_id: str = Field(default="", description="工具调用ID")


class MCPToolInfo(BaseModel):
    """工具元信息"""
    name: str = Field(..., description="工具名称")
    description: str = Field(..., description="工具描述")
    parameters: dict = Field(default_factory=dict, description="参数定义")
    return_type: str = Field(default="dict", description="返回类型")
    category: str = Field(default="general", description="工具分类")


# ==================== 工具基类 ====================

class BaseMCPTool:
    """MCP 工具基类"""
    
    name: str = "base_tool"
    description: str = "基础工具"
    category: str = "general"
    
    @classmethod
    def get_tool_info(cls) -> MCPToolInfo:
        """获取工具元信息"""
        return MCPToolInfo(
            name=cls.name,
            description=cls.description,
            parameters=cls.get_parameters(),
            category=cls.category,
        )
    
    @classmethod
    def get_parameters(cls) -> dict:
        """获取参数定义（JSON Schema）"""
        return {
            "type": "object",
            "properties": {},
            "required": [],
        }
    
    def execute(self, **kwargs) -> Any:
        """执行工具（子类实现）"""
        raise NotImplementedError
    
    def __call__(self, **kwargs) -> Any:
        """调用工具"""
        return self.execute(**kwargs)


# ==================== MCP Server ====================

class MCPServer:
    """
    MCP Server 实现
    
    功能：
    1. 工具注册与发现
    2. 统一调用入口
    3. 执行日志记录
    4. 会话上下文管理
    """
    
    def __init__(self):
        self._tools: dict[str, BaseMCPTool] = {}
        self._tool_info: dict[str, MCPToolInfo] = {}
        self._execution_log: list[dict] = []
        
        # 注册内置工具
        self._register_builtin_tools()
        
        logger.info(f"[MCPServer] 初始化完成，已注册 {len(self._tools)} 个工具")
    
    def _register_builtin_tools(self):
        """注册内置工具"""
        # 延迟导入避免循环依赖
        pass
    
    def register_tool(self, tool: BaseMCPTool):
        """注册工具"""
        info = tool.get_tool_info()
        self._tools[tool.name] = tool
        self._tool_info[tool.name] = info
        logger.info(f"[MCPServer] 注册工具: {tool.name} ({info.category})")
    
    def get_available_tools(self) -> list[MCPToolInfo]:
        """获取所有可用工具"""
        return list(self._tool_info.values())
    
    def get_tool_info(self, tool_name: str) -> Optional[MCPToolInfo]:
        """获取工具信息"""
        return self._tool_info.get(tool_name)
    
    def call_tool(self, request: MCPToolCall) -> MCPToolResult:
        """
        调用工具
        
        Args:
            request: 工具调用请求
            
        Returns:
            工具调用结果
        """
        tool_id = str(uuid.uuid4())
        start_time = time.time()
        
        # 检查工具是否存在
        if request.tool_name not in self._tools:
            error_msg = f"工具不存在: {request.tool_name}"
            logger.warning(f"[MCPServer] {error_msg}")
            
            return MCPToolResult(
                success=False,
                tool_name=request.tool_name,
                error=error_msg,
                execution_time_ms=int((time.time() - start_time) * 1000),
                tool_id=tool_id,
            )
        
        # 执行工具
        try:
            tool = self._tools[request.tool_name]
            logger.info(f"[MCPServer] 执行工具: {request.tool_name}, 参数: {json.dumps(request.arguments, ensure_ascii=False)[:100]}")
            
            result = tool.execute(**request.arguments)
            
            execution_time = int((time.time() - start_time) * 1000)
            
            # 记录执行日志
            self._log_execution(request, result, execution_time)
            
            return MCPToolResult(
                success=True,
                tool_name=request.tool_name,
                result=result,
                execution_time_ms=execution_time,
                tool_id=tool_id,
            )
            
        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            error_msg = f"工具执行异常: {str(e)}"
            logger.error(f"[MCPServer] {error_msg}", exc_info=True)
            
            return MCPToolResult(
                success=False,
                tool_name=request.tool_name,
                error=error_msg,
                execution_time_ms=execution_time,
                tool_id=tool_id,
            )
    
    def _log_execution(self, request: MCPToolCall, result: Any, execution_time: int):
        """记录执行日志"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "tool_name": request.tool_name,
            "arguments": request.arguments,
            "session_id": request.session_id,
            "execution_time_ms": execution_time,
            "success": True,
        }
        self._execution_log.append(log_entry)
        
        # 保持日志大小限制
        if len(self._execution_log) > 1000:
            self._execution_log = self._execution_log[-500:]
    
    def get_execution_log(self, limit: int = 50) -> list[dict]:
        """获取执行日志"""
        return self._execution_log[-limit:]
    
    def get_server_status(self) -> dict:
        """获取服务器状态"""
        return {
            "status": "running",
            "total_tools": len(self._tools),
            "tools": [
                {
                    "name": info.name,
                    "description": info.description,
                    "category": info.category,
                }
                for info in self._tool_info.values()
            ],
            "total_executions": len(self._execution_log),
        }


# ==================== 全局实例 ====================

mcp_server = MCPServer()
