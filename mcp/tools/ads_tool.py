"""
广告数据 Tool - 广告投放数据获取与分析
提供广告报表、活动监控、预算分析等能力

功能：
1. ad_report - 获取广告报表
2. ad_performance - 广告效果分析
3. ad_budget - 预算分析
4. ad_refresh - 刷新广告数据
"""

from typing import Any

from mcp.server import BaseMCPTool
from mcp.connectors.ads_connector import ads_connector
from mcp.utils import run_async
from app.logger import logger


class AdReportTool(BaseMCPTool):
    """广告报表工具"""
    
    name = "ad_report"
    description = "获取广告投放报表，包括曝光、点击、转化、成本、ROI等"
    category = "ads"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "platform": {
                    "type": "string",
                    "description": "广告平台（淘宝直通车/京东快车等）",
                },
                "campaign": {
                    "type": "string",
                    "description": "活动名称",
                },
                "days": {
                    "type": "integer",
                    "description": "查询天数，默认7天",
                    "default": 7,
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行广告报表查询"""
        platform = kwargs.get("platform", "")
        campaign = kwargs.get("campaign", "")
        days = kwargs.get("days", 7)
        
        logger.info(f"[AdsTool] 获取广告报表: platform={platform}, campaign={campaign}, days={days}")
        
        result = run_async(
            ads_connector.get_ad_report,
            platform=platform,
            campaign=campaign,
            days=days,
        )
        
        if not result.get("success"):
            return result
        
        report = result["report"]
        
        return {
            "success": True,
            "report": {
                "platform": report["platform"],
                "period_days": report["period_days"],
                "total_campaigns": report["total_campaigns"],
                "metrics": report["metrics"],
                "health_status": report["health_status"],
                "campaigns": report["campaigns"],
            },
            "summary": result["summary"],
        }


class AdPerformanceTool(BaseMCPTool):
    """广告效果分析工具"""
    
    name = "ad_performance"
    description = "分析广告效果，对比各活动表现，找出问题和机会"
    category = "ads"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "platform": {
                    "type": "string",
                    "description": "广告平台",
                },
                "days": {
                    "type": "integer",
                    "description": "分析天数",
                    "default": 7,
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行广告效果分析"""
        platform = kwargs.get("platform", "")
        days = kwargs.get("days", 7)
        
        logger.info(f"[AdsTool] 广告效果分析: platform={platform}, days={days}")
        
        result = run_async(
            ads_connector.get_ad_report, platform=platform, days=days
        )
        
        if not result.get("success"):
            return result
        
        report = result["report"]
        campaigns = report.get("campaigns", [])
        
        # 分析各活动表现
        sorted_by_roi = sorted(campaigns, key=lambda x: x.get("roi", 0), reverse=True)
        
        top_performers = sorted_by_roi[:3]
        low_performers = sorted_by_roi[-3:] if len(sorted_by_roi) > 3 else []
        
        insights = self._generate_performance_insights(report, top_performers, low_performers)
        
        return {
            "success": True,
            "analysis": {
                "metrics": report["metrics"],
                "top_performers": top_performers,
                "low_performers": low_performers,
                "insights": insights,
            },
            "summary": result["summary"],
        }
    
    def _generate_performance_insights(
        self,
        report: dict,
        top_performers: list,
        low_performers: list,
    ) -> list[str]:
        """生成效果分析洞察"""
        insights = []
        metrics = report.get("metrics", {})
        
        # 整体诊断
        if metrics.get("roi", 0) >= 200:
            insights.append("整体ROI优秀(≥200%)，投放策略有效")
        elif metrics.get("roi", 0) >= 100:
            insights.append("整体ROI良好(100-200%)，可考虑优化提升")
        else:
            insights.append("整体ROI偏低(<100%)，需紧急优化")
        
        # CTR 诊断
        if metrics.get("ctr", 0) < 3:
            insights.append("CTR偏低(<3%)，建议优化创意和出价")
        elif metrics.get("ctr", 0) >= 8:
            insights.append("CTR优秀(≥8%)，创意吸引力强")
        
        # CVR 诊断
        if metrics.get("cvr", 0) < 2:
            insights.append("转化率偏低(<2%)，建议优化落地页和定向")
        elif metrics.get("cvr", 0) >= 5:
            insights.append("转化率优秀(≥5%)，用户匹配度高")
        
        # Top 活动分析
        if top_performers:
            best = top_performers[0]
            insights.append(f"最佳活动：{best['campaign_name']}，ROI {best.get('roi', 0)}%")
        
        # 问题活动
        problems = report.get("health_status", {}).get("problems", [])
        if problems:
            insights.append(f"有 {len(problems)} 个活动存在问题，建议调整或暂停")
        
        return insights


class AdBudgetTool(BaseMCPTool):
    """广告预算分析工具"""
    
    name = "ad_budget"
    description = "分析广告预算分配，提供预算调整建议"
    category = "ads"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "platform": {
                    "type": "string",
                    "description": "广告平台",
                },
                "days": {
                    "type": "integer",
                    "description": "分析天数",
                    "default": 7,
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行预算分析"""
        platform = kwargs.get("platform", "")
        days = kwargs.get("days", 7)
        
        logger.info(f"[AdsTool] 预算分析: platform={platform}, days={days}")
        
        result = run_async(
            ads_connector.get_ad_report, platform=platform, days=days
        )
        
        if not result.get("success"):
            return result
        
        report = result["report"]
        metrics = report.get("metrics", {})
        campaigns = report.get("campaigns", [])
        
        # 预算分配建议
        total_cost = metrics.get("cost", 0)
        total_roi = metrics.get("roi", 0)
        
        budget_recommendations = []
        
        for campaign in campaigns:
            roi = campaign.get("roi", 0)
            cost = campaign.get("cost", 0)
            
            if roi >= 200 and cost > 0:
                budget_recommendations.append({
                    "campaign": campaign["campaign_name"],
                    "action": "increase",
                    "reason": f"ROI优秀({roi}%)，建议增加预算",
                    "suggested_increase": round(cost * 0.3, 2),
                })
            elif roi < 50 and cost > 0:
                budget_recommendations.append({
                    "campaign": campaign["campaign_name"],
                    "action": "decrease",
                    "reason": f"ROI过低({roi}%)，建议减少预算或暂停",
                    "suggested_decrease": round(cost * 0.5, 2),
                })
        
        return {
            "success": True,
            "budget_analysis": {
                "total_cost": total_cost,
                "total_roi": total_roi,
                "recommendations": budget_recommendations,
                "increase_count": sum(1 for r in budget_recommendations if r["action"] == "increase"),
                "decrease_count": sum(1 for r in budget_recommendations if r["action"] == "decrease"),
            },
            "summary": self._build_budget_summary(total_cost, total_roi, budget_recommendations),
        }
    
    def _build_budget_summary(
        self,
        total_cost: float,
        total_roi: float,
        recommendations: list,
    ) -> str:
        """构建预算摘要"""
        increase = sum(r["suggested_increase"] for r in recommendations if r["action"] == "increase")
        decrease = sum(r["suggested_decrease"] for r in recommendations if r["action"] == "decrease")
        
        parts = [f"总花费 ¥{total_cost:.0f}"]
        parts.append(f"整体ROI {total_roi}%")
        
        if increase > 0:
            parts.append(f"建议增加预算 ¥{increase:.0f}")
        if decrease > 0:
            parts.append(f"建议减少预算 ¥{decrease:.0f}")
        
        return "；".join(parts)


class AdRefreshTool(BaseMCPTool):
    """广告数据刷新工具"""
    
    name = "ad_refresh"
    description = "刷新广告数据，同步最新投放数据"
    category = "ads"
    
    def execute(self, **kwargs) -> dict:
        """刷新广告数据"""
        logger.info("[AdsTool] 刷新广告数据")
        
        result = run_async(
            ads_connector.sync_data
        )
        
        return {
            "success": result.get("success", False),
            "message": result.get("message", ""),
            "record_count": result.get("record_count", 0),
        }


def register_ads_tools(mcp_server):
    """注册所有广告相关工具"""
    mcp_server.register_tool(AdReportTool())
    mcp_server.register_tool(AdPerformanceTool())
    mcp_server.register_tool(AdBudgetTool())
    mcp_server.register_tool(AdRefreshTool())
    
    logger.info("[AdsTool] 广告工具注册完成: 4个工具")
