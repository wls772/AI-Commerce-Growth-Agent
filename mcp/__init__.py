"""
MCP (Model Context Protocol) Server
电商数据智能接入层 - 统一数据接口
"""

from mcp.server import MCPServer, MCPToolCall, MCPToolResult, BaseMCPTool
from mcp.database import MCPDatabase
from mcp.tool_calling import AgentToolCallingManager, agent_tool_calling
from mcp.rag_connector import RealTimeDataRAG, realtime_data_rag, import_realtime_data, get_rag_status

__all__ = [
    "MCPServer",
    "MCPToolCall",
    "MCPToolResult",
    "BaseMCPTool",
    "MCPDatabase",
    "AgentToolCallingManager",
    "agent_tool_calling",
    "RealTimeDataRAG",
    "realtime_data_rag",
    "import_realtime_data",
    "get_rag_status",
]
