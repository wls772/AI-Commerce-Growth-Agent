"""
Agent Tool Calling 服务
为现有 Agent 提供 MCP 工具调用能力

功能：
1. 智能路由：根据任务类型自动选择 MCP 工具
2. 批量调用：支持一次调用多个工具
3. 结果整合：合并多个工具结果
"""

from typing import Any, Optional
from datetime import datetime

from mcp.server import MCPServer, MCPToolCall
from mcp.tools.product_tool import register_product_tools
from mcp.tools.competitor_tool import register_competitor_tools
from mcp.tools.review_tool import register_review_tools
from mcp.tools.ads_tool import register_ads_tools
from app.logger import logger


# ==================== 初始化 MCP Server ====================

def create_agent_mcp_server() -> MCPServer:
    """创建并注册所有工具的 MCP Server"""
    server = MCPServer()
    
    # 注册所有工具
    register_product_tools(server)
    register_competitor_tools(server)
    register_review_tools(server)
    register_ads_tools(server)
    
    logger.info(f"[AgentToolCalling] MCP Server 初始化完成")
    logger.info(f"[AgentToolCalling] 可用工具: {[t.name for t in server.get_available_tools()]}")
    
    return server


# ==================== 工具路由器 ====================

class ToolRouter:
    """
    智能工具路由器
    
    根据任务类型和关键词自动选择合适的 MCP 工具
    """
    
    # 任务类型到工具映射
    TASK_TO_TOOLS = {
        "competitor_monitor": ["competitor_search", "competitor_monitor", "competitor_analysis"],
        "product_analysis": ["product_search", "product_detail", "product_stats"],
        "review_analysis": ["review_search", "review_analyze", "review_sentiment"],
        "ad_analysis": ["ad_report", "ad_performance", "ad_budget"],
        "sales_analysis": ["product_search", "ad_report", "review_analyze"],
    }
    
    # 关键词到任务类型映射
    KEYWORD_TO_TASK = {
        "competitor_monitor": [
            "竞品", "竞争", "对手", "价格变化", "市场份额", "排名",
            "监控", "变化", "对比",
        ],
        "product_analysis": [
            "商品", "产品", "库存", "销量", "价格", "库存",
            "搜索", "查找", "产品信息",
        ],
        "review_analysis": [
            "评论", "评价", "好评", "差评", "反馈", "用户声音",
            "情感", "满意度", "口碑",
        ],
        "ad_analysis": [
            "广告", "投放", "ROI", "CTR", "CVR", "预算",
            "转化", "点击", "曝光", "出价",
        ],
        "sales_analysis": [
            "销量", "销售", "收入", "业绩", "下降", "增长",
            "为什么", "原因", "分析",
        ],
    }
    
    def __init__(self, mcp_server: MCPServer):
        self.mcp_server = mcp_server
    
    def detect_task_type(self, query: str) -> Optional[str]:
        """
        根据用户查询检测任务类型
        
        Args:
            query: 用户查询文本
            
        Returns:
            任务类型
        """
        query_lower = query.lower()
        
        for task_type, keywords in self.KEYWORD_TO_TASK.items():
            for keyword in keywords:
                if keyword in query_lower:
                    return task_type
        
        return None
    
    def get_recommended_tools(self, task_type: str) -> list[str]:
        """
        获取指定任务类型推荐的工具列表
        
        Args:
            task_type: 任务类型
            
        Returns:
            工具名称列表
        """
        return self.TASK_TO_TOOLS.get(task_type, [])
    
    def build_tool_call_plan(
        self,
        user_query: str,
        context: dict = None,
    ) -> dict:
        """
        构建工具调用计划
        
        Args:
            user_query: 用户查询
            context: 上下文信息（如平台、日期等）
            
        Returns:
            调用计划
        """
        task_type = self.detect_task_type(user_query)
        context = context or {}
        
        if not task_type:
            return {
                "task_type": None,
                "tools_to_call": [],
                "reason": "未检测到需要调用外部数据的任务类型",
            }
        
        # 推荐工具
        recommended_tools = self.get_recommended_tools(task_type)
        
        # 构建调用计划
        tool_calls = []
        
        for tool_name in recommended_tools[:2]:  # 最多调用2个工具
            arguments = self._build_arguments(tool_name, user_query, context)
            tool_calls.append({
                "tool_name": tool_name,
                "arguments": arguments,
            })
        
        return {
            "task_type": task_type,
            "tools_to_call": recommended_tools,
            "tool_calls": tool_calls,
            "reason": f"检测到{task_type}类型任务，推荐调用{len(tool_calls)}个工具",
        }
    
    def _build_arguments(
        self,
        tool_name: str,
        user_query: str,
        context: dict,
    ) -> dict:
        """构建工具参数"""
        arguments = {}
        
        # 根据工具类型设置默认参数
        if "search" in tool_name or "detail" in tool_name:
            # 提取关键词
            keyword = self._extract_keyword(user_query)
            if keyword:
                arguments["keyword"] = keyword
        
        if "ads" in tool_name or tool_name.startswith("ad_"):
            if context.get("platform"):
                arguments["platform"] = context["platform"]
            if context.get("days"):
                arguments["days"] = context["days"]
            else:
                arguments["days"] = 7
        
        if "competitor" in tool_name:
            if context.get("category"):
                arguments["category"] = context["category"]
            arguments["days"] = context.get("days", 30)
        
        if "review" in tool_name:
            if context.get("product_id"):
                arguments["product_id"] = context["product_id"]
            arguments["limit"] = context.get("limit", 50)
        
        return arguments
    
    def _extract_keyword(self, query: str) -> str:
        """从查询中提取关键词"""
        # 简单提取：去除常见疑问词
        stop_words = ["分析", "查看", "查询", "获取", "怎么样", "为什么", "如何", "什么"]
        
        keyword = query
        for word in stop_words:
            keyword = keyword.replace(word, "")
        
        # 截取前20字符作为关键词
        return keyword.strip()[:20] or "热门"


# ==================== Agent Tool Calling 管理器 ====================

class AgentToolCallingManager:
    """
    Agent 工具调用管理器
    
    提供统一的工具调用接口供各个 Agent 使用
    """
    
    def __init__(self):
        self.mcp_server = create_agent_mcp_server()
        self.router = ToolRouter(self.mcp_server)
        self._call_history: list[dict] = []
    
    def call_tool(
        self,
        tool_name: str,
        arguments: dict = None,
        session_id: str = "",
    ) -> dict:
        """
        调用单个工具
        
        Args:
            tool_name: 工具名称
            arguments: 工具参数
            session_id: 会话ID
            
        Returns:
            工具执行结果
        """
        arguments = arguments or {}
        
        request = MCPToolCall(
            tool_name=tool_name,
            arguments=arguments,
            session_id=session_id,
        )
        
        result = self.mcp_server.call_tool(request)
        
        # 记录调用历史
        self._call_history.append({
            "timestamp": datetime.now().isoformat(),
            "tool_name": tool_name,
            "arguments": arguments,
            "success": result.success,
            "execution_time_ms": result.execution_time_ms,
        })
        
        return {
            "success": result.success,
            "tool_name": result.tool_name,
            "result": result.result,
            "error": result.error,
            "execution_time_ms": result.execution_time_ms,
        }
    
    def smart_call(
        self,
        user_query: str,
        context: dict = None,
        session_id: str = "",
    ) -> dict:
        """
        智能调用：自动检测任务类型并调用合适的工具
        
        Args:
            user_query: 用户查询
            context: 上下文信息
            session_id: 会话ID
            
        Returns:
            调用结果汇总
        """
        # 构建调用计划
        plan = self.router.build_tool_call_plan(user_query, context)
        
        if not plan.get("tool_calls"):
            return {
                "triggered": False,
                "reason": plan.get("reason", "无需调用外部数据"),
                "task_type": plan.get("task_type"),
            }
        
        # 执行所有工具调用
        results = []
        for call in plan["tool_calls"]:
            result = self.call_tool(
                tool_name=call["tool_name"],
                arguments=call["arguments"],
                session_id=session_id,
            )
            results.append(result)
        
        # 整合结果
        return {
            "triggered": True,
            "task_type": plan["task_type"],
            "tools_called": [r["tool_name"] for r in results if r["success"]],
            "results": results,
            "summary": self._build_results_summary(results),
        }
    
    def _build_results_summary(self, results: list[dict]) -> str:
        """构建结果摘要"""
        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]
        
        parts = [f"执行 {len(successful)} 个工具调用"]
        
        for r in successful:
            if isinstance(r["result"], dict):
                summary = r["result"].get("summary", "")
                if summary:
                    parts.append(f"[{r['tool_name']}] {summary}")
        
        if failed:
            parts.append(f"{len(failed)} 个调用失败")
        
        return "；".join(parts)
    
    def get_available_tools(self) -> list[dict]:
        """获取可用工具列表"""
        tools = self.mcp_server.get_available_tools()
        return [
            {
                "name": t.name,
                "description": t.description,
                "category": t.category,
            }
            for t in tools
        ]
    
    def detect_task_type(self, query: str) -> Optional[str]:
        """检测任务类型"""
        return self.router.detect_task_type(query)
    
    def get_recommended_tools(self, task_type: str) -> list[str]:
        """获取推荐工具"""
        return self.router.get_recommended_tools(task_type)
    
    def get_call_history(self, limit: int = 20) -> list[dict]:
        """获取调用历史"""
        return self._call_history[-limit:]


# 全局实例
agent_tool_calling = AgentToolCallingManager()
