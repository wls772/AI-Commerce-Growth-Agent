"""
Agent MCP 工具调用辅助模块
供各个 Agent 调用 MCP 工具获取实时数据
"""

from typing import Any, Optional
from mcp.tool_calling import agent_tool_calling
from app.logger import logger


def call_mcp_tools_for_agent(
    agent_name: str,
    user_query: str,
    context: dict = None,
    session_id: str = "",
) -> dict:
    """
    为指定 Agent 调用 MCP 工具
    
    Args:
        agent_name: Agent 名称
        user_query: 用户查询
        context: 上下文信息
        session_id: 会话ID
        
    Returns:
        工具调用结果
    """
    logger.info(f"[AgentMCP] {agent_name} 调用 MCP 工具: query={user_query[:50]}...")
    
    result = agent_tool_calling.smart_call(
        user_query=user_query,
        context=context,
        session_id=session_id,
    )
    
    if result.get("triggered"):
        logger.info(f"[AgentMCP] 触发工具调用: {result.get('tools_called', [])}")
    else:
        logger.info(f"[AgentMCP] 无需调用外部数据: {result.get('reason', '')}")
    
    return result


def get_product_data(keyword: str, limit: int = 10) -> dict:
    """
    获取商品数据（快捷方法）
    
    Args:
        keyword: 搜索关键词
        limit: 返回数量
        
    Returns:
        商品数据
    """
    return agent_tool_calling.call_tool(
        tool_name="product_search",
        arguments={"keyword": keyword, "limit": limit},
    )


def get_competitor_data(
    category: str = "",
    brand: str = "",
    days: int = 30,
) -> dict:
    """
    获取竞品数据（快捷方法）
    
    Args:
        category: 分类
        brand: 品牌
        days: 天数
        
    Returns:
        竞品数据
    """
    return agent_tool_calling.call_tool(
        tool_name="competitor_search",
        arguments={"category": category, "brand": brand, "days": days},
    )


def get_review_data(
    product_id: str = "",
    sentiment: str = "",
    limit: int = 50,
) -> dict:
    """
    获取评论数据（快捷方法）
    
    Args:
        product_id: 商品ID
        sentiment: 情感筛选
        limit: 返回数量
        
    Returns:
        评论数据
    """
    return agent_tool_calling.call_tool(
        tool_name="review_search",
        arguments={"product_id": product_id, "sentiment": sentiment, "limit": limit},
    )


def get_ad_data(
    platform: str = "",
    campaign: str = "",
    days: int = 7,
) -> dict:
    """
    获取广告数据（快捷方法）
    
    Args:
        platform: 广告平台
        campaign: 活动名称
        days: 天数
        
    Returns:
        广告数据
    """
    return agent_tool_calling.call_tool(
        tool_name="ad_report",
        arguments={"platform": platform, "campaign": campaign, "days": days},
    )


def analyze_reviews(
    product_id: str = "",
    days: int = 30,
) -> dict:
    """
    分析评论（快捷方法）
    
    Args:
        product_id: 商品ID
        days: 天数
        
    Returns:
        分析结果
    """
    return agent_tool_calling.call_tool(
        tool_name="review_analyze",
        arguments={"product_id": product_id, "days": days},
    )


def analyze_competitor_changes(
    brand: str = "",
    days: int = 7,
) -> dict:
    """
    分析竞品变化（快捷方法）
    
    Args:
        brand: 品牌
        days: 天数
        
    Returns:
        变化分析结果
    """
    return agent_tool_calling.call_tool(
        tool_name="competitor_monitor",
        arguments={"brand": brand, "days": days},
    )


def get_ad_performance(
    platform: str = "",
    days: int = 7,
) -> dict:
    """
    获取广告效果分析（快捷方法）
    
    Args:
        platform: 广告平台
        days: 天数
        
    Returns:
        效果分析结果
    """
    return agent_tool_calling.call_tool(
        tool_name="ad_performance",
        arguments={"platform": platform, "days": days},
    )


def get_ad_budget_analysis(
    platform: str = "",
    days: int = 7,
) -> dict:
    """
    获取广告预算分析（快捷方法）
    
    Args:
        platform: 广告平台
        days: 天数
        
    Returns:
        预算分析结果
    """
    return agent_tool_calling.call_tool(
        tool_name="ad_budget",
        arguments={"platform": platform, "days": days},
    )


# 工具路由表
TOOL_ROUTES = {
    "sales_agent": {
        "product_data": get_product_data,
        "review_data": analyze_reviews,
        "ad_data": get_ad_data,
    },
    "competitive_agent": {
        "competitor_data": get_competitor_data,
        "competitor_changes": analyze_competitor_changes,
        "product_data": get_product_data,
    },
    "advertising_agent": {
        "ad_performance": get_ad_performance,
        "ad_budget": get_ad_budget_analysis,
        "ad_report": get_ad_data,
    },
    "user_agent": {
        "review_data": get_review_data,
        "review_analysis": analyze_reviews,
    },
}


def get_tools_for_agent(agent_name: str) -> dict:
    """
    获取指定 Agent 可用的工具集
    
    Args:
        agent_name: Agent 名称
        
    Returns:
        工具映射表
    """
    return TOOL_ROUTES.get(agent_name, {})


def execute_tool_for_agent(
    agent_name: str,
    tool_key: str,
    **kwargs,
) -> Optional[dict]:
    """
    为指定 Agent 执行工具
    
    Args:
        agent_name: Agent 名称
        tool_key: 工具键名
        **kwargs: 工具参数
        
    Returns:
        工具执行结果
    """
    tools = get_tools_for_agent(agent_name)
    
    if tool_key not in tools:
        logger.warning(f"[AgentMCP] {agent_name} 没有可用的 {tool_key} 工具")
        return None
    
    try:
        return tools[tool_key](**kwargs)
    except Exception as e:
        logger.error(f"[AgentMCP] 工具执行失败: {e}")
        return None
