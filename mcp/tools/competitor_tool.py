"""
竞品 Tool - 竞品监控与分析
提供竞品价格监控、排名追踪、变化分析等能力

功能：
1. competitor_search - 搜索竞品信息
2. competitor_monitor - 监控竞品变化
3. competitor_analysis - 竞品综合分析
4. competitor_refresh - 刷新竞品数据
"""

from typing import Any

from mcp.server import BaseMCPTool
from mcp.utils import run_async
from mcp.connectors.competitor_connector import competitor_connector
from app.logger import logger


class CompetitorSearchTool(BaseMCPTool):
    """竞品搜索工具"""
    
    name = "competitor_search"
    description = "搜索竞品信息，支持品牌和分类筛选"
    category = "competitor"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "brand": {
                    "type": "string",
                    "description": "品牌筛选",
                },
                "category": {
                    "type": "string",
                    "description": "分类筛选",
                },
                "days": {
                    "type": "integer",
                    "description": "查询天数，默认30天",
                    "default": 30,
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行竞品搜索"""
        brand = kwargs.get("brand", "")
        category = kwargs.get("category", "")
        days = kwargs.get("days", 30)
        
        logger.info(f"[CompetitorTool] 搜索竞品: brand={brand}, category={category}")
        
        result = run_async(
            competitor_connector.fetch_data,
            brand=brand,
            category=category,
            days=days,
        )
        
        competitors = result.get("competitors", [])
        formatted = []
        
        for c in competitors:
            formatted.append({
                "brand": c["brand"],
                "product_name": c["product_name"],
                "price": c["price"],
                "original_price": c.get("original_price", 0),
                "market_ranking": c.get("market_ranking", 0),
                "sales_volume": c.get("sales_volume", 0),
                "change_percent": c.get("change_percent", 0),
                "highlights": c.get("highlights", []),
                "tracked_date": c.get("tracked_date", ""),
            })
        
        return {
            "success": True,
            "total": len(formatted),
            "competitors": formatted,
            "summary": self._build_summary(formatted),
        }
    
    def _build_summary(self, competitors: list[dict]) -> str:
        """构建摘要"""
        if not competitors:
            return "未找到竞品数据"
        
        total = len(competitors)
        brands = list(set(c["brand"] for c in competitors))
        avg_change = sum(c["change_percent"] for c in competitors) / max(total, 1)
        
        direction = "上涨" if avg_change > 0 else "下跌"
        
        return (
            f"共找到 {total} 条竞品记录，"
            f"涉及 {len(brands)} 个品牌，"
            f"整体{direction} {abs(avg_change):.1f}%"
        )


class CompetitorMonitorTool(BaseMCPTool):
    """竞品监控工具"""
    
    name = "competitor_monitor"
    description = "监控竞品价格、排名等指标的变化"
    category = "competitor"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "brand": {
                    "type": "string",
                    "description": "品牌筛选",
                },
                "days": {
                    "type": "integer",
                    "description": "监控天数，默认7天",
                    "default": 7,
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行竞品监控"""
        brand = kwargs.get("brand", "")
        days = kwargs.get("days", 7)
        
        logger.info(f"[CompetitorTool] 监控竞品变化: brand={brand}, days={days}")
        
        result = run_async(
            competitor_connector.monitor_changes,
            brand=brand,
            days=days,
        )
        
        return {
            "success": result.get("success", False),
            "period_days": result.get("period_days", days),
            "price_changes": result.get("price_changes", []),
            "ranking_changes": result.get("ranking_changes", []),
            "summary": result.get("summary", "无变化"),
        }


class CompetitorAnalysisTool(BaseMCPTool):
    """竞品分析工具"""
    
    name = "competitor_analysis"
    description = "获取竞品综合分析报告，包括价格、销量、卖点等"
    category = "competitor"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "brand": {
                    "type": "string",
                    "description": "品牌筛选",
                },
                "category": {
                    "type": "string",
                    "description": "分类筛选",
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行竞品分析"""
        brand = kwargs.get("brand", "")
        category = kwargs.get("category", "")
        
        logger.info(f"[CompetitorTool] 竞品分析: brand={brand}, category={category}")
        
        result = run_async(
            competitor_connector.get_competitor_analysis,
            brand=brand,
            category=category,
        )
        
        if not result.get("success"):
            return result
        
        analysis = result["analysis"]
        
        return {
            "success": True,
            "analysis": {
                "total_competitors": analysis["total_competitors"],
                "avg_price": analysis["avg_price"],
                "price_range": analysis["price_range"],
                "top_competitor": analysis["top_competitor"],
                "price_changes": analysis["price_changes"],
                "ranking_changes": analysis["ranking_changes"],
                "top_highlights": analysis["top_highlights"],
            },
            "summary": result["summary"],
        }


class CompetitorRefreshTool(BaseMCPTool):
    """竞品数据刷新工具"""
    
    name = "competitor_refresh"
    description = "刷新竞品数据，同步最新市场信息"
    category = "competitor"
    
    def execute(self, **kwargs) -> dict:
        """刷新竞品数据"""
        logger.info("[CompetitorTool] 刷新竞品数据")
        
        result = run_async(
            competitor_connector.sync_data,
        )
        
        return {
            "success": result.get("success", False),
            "message": result.get("message", ""),
            "record_count": result.get("record_count", 0),
        }


def register_competitor_tools(mcp_server):
    """注册所有竞品相关工具"""
    mcp_server.register_tool(CompetitorSearchTool())
    mcp_server.register_tool(CompetitorMonitorTool())
    mcp_server.register_tool(CompetitorAnalysisTool())
    mcp_server.register_tool(CompetitorRefreshTool())
    
    logger.info("[CompetitorTool] 竞品工具注册完成: 4个工具")
