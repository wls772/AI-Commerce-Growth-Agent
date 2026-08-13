"""
MCP 集成服务 - Agent ↔ MCP Gateway 桥梁
=======================================

核心功能：
1. Agent 通过此服务调用 MCP 工具
2. 自动将用户意图映射到 MCP 工具
3. 组合调用多个工具（如"分析销量下降"=订单+商品+评价）
4. 返回统一格式的分析数据

使用示例：
    from services.mcp_integration import MCPIntegrationService
    
    svc = MCPIntegrationService()
    result = await svc.analyze_sales_decline(days=7)
    # 自动调用: get_orders + search_products + analyze_reviews
"""

from __future__ import annotations

import asyncio
from typing import Any, Optional
from datetime import datetime, timedelta

from app.logger import logger


class MCPIntegrationService:
    """
    MCP 集成服务

    为 Agent 提供便捷的 MCP 工具调用接口
    """

    def __init__(self):
        self._registry = None
        self._initialized = False

    def _ensure_registry(self):
        """延迟初始化 ToolRegistry 引用"""
        if self._registry is None:
            try:
                from mcp_gateway.server import registry
                self._registry = registry
                self._initialized = True
                logger.info("[MCP Integration] ToolRegistry 已连接")
            except Exception as e:
                logger.warning(f"[MCP Integration] ToolRegistry 连接失败: {e}")

    @property
    def is_available(self) -> bool:
        self._ensure_registry()
        return self._initialized and self._registry is not None

    # ==================== 基础调用 ====================

    async def call_tool(
        self,
        tool_name: str,
        arguments: dict = None,
        timeout: int = 30,
    ) -> dict:
        """
        调用指定 MCP 工具

        Args:
            tool_name: 工具名称（如 taobao_search_products）
            arguments: 调用参数
            timeout: 超时时间

        Returns:
            {"success": bool, "result": Any, "error": str}
        """
        self._ensure_registry()
        if not self._registry:
            return {"success": False, "error": "MCP Gateway 未连接"}

        from mcp_gateway.protocols import MCPRequest

        request = MCPRequest(
            method="tools/call",
            params={
                "name": tool_name,
                "arguments": arguments or {},
            },
        )

        response = await self._registry.call_tool(request, timeout=timeout)

        if response.success:
            return {
                "success": True,
                "result": response.result,
                "tool": tool_name,
                "execution_time_ms": response.execution_time_ms,
            }
        else:
            return {
                "success": False,
                "error": response.error,
                "tool": tool_name,
            }

    async def call_tools_batch(
        self,
        calls: list[dict],
        timeout: int = 60,
    ) -> list[dict]:
        """
        批量调用多个工具

        Args:
            calls: [{"tool": "xxx", "args": {...}}, ...]
            timeout: 总超时时间

        Returns:
            各工具调用结果列表
        """
        results = []
        for call in calls:
            result = await self.call_tool(
                tool_name=call["tool"],
                arguments=call.get("args", {}),
                timeout=timeout,
            )
            results.append(result)
        return results

    # ==================== 智能场景 ====================

    async def analyze_sales_decline(
        self,
        platform: str = "internal",
        days: int = 7,
        product_id: str = "",
    ) -> dict:
        """
        场景1: 分析销量下降原因

        自动调用：
        1. get_orders       → 获取订单趋势
        2. search_products  → 获取商品信息
        3. analyze_reviews  → 分析用户评价
        4. get_ads_report   → 检查广告数据

        Returns:
            {
                "trend": {"direction": "down", "change_pct": -15.3},
                "possible_causes": [...],
                "evidence": {...},
                "recommendations": [...]
            }
        """
        logger.info(f"[MCP Integration] 开始销量下降分析 (platform={platform}, days={days})")

        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        # 并发调用多个工具
        platform_prefix = f"{platform}_" if platform != "internal" else "internal_"

        tasks = [
            self.call_tool(
                f"{platform_prefix}get_orders",
                {
                    "start_date": start_date.strftime("%Y-%m-%d"),
                    "end_date": end_date.strftime("%Y-%m-%d"),
                },
            ),
            self.call_tool(
                f"{platform_prefix}search_products",
                {"keyword": "", "limit": 10},
            ),
            self.call_tool(
                f"{platform_prefix}analyze_reviews",
                {"product_id": product_id, "limit": 30},
            ),
            self.call_tool(
                f"{platform_prefix}get_ads_report",
                {
                    "start_date": start_date.strftime("%Y-%m-%d"),
                    "end_date": end_date.strftime("%Y-%m-%d"),
                },
            ),
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 解析结果
        orders_data = results[0] if not isinstance(results[0], Exception) else {"success": False}
        products_data = results[1] if not isinstance(results[1], Exception) else {"success": False}
        reviews_data = results[2] if not isinstance(results[2], Exception) else {"success": False}
        ads_data = results[3] if not isinstance(results[3], Exception) else {"success": False}

        # 分析趋势
        order_summary = orders_data.get("result", {}).get("summary", {})
        gmv = order_summary.get("gmv", 0)
        order_count = order_summary.get("order_count", 0)

        # 提取差评关键词
        review_analysis = reviews_data.get("result", {}).get("analysis", {})
        negative_keywords = review_analysis.get("negative_keywords", [])
        pain_points = review_analysis.get("user_pain_points", [])

        # 广告数据
        ads_summary = ads_data.get("result", {}).get("summary", {})
        ad_spend = ads_summary.get("spend", 0)
        ad_roi = ads_summary.get("roi", 0)

        # 综合分析
        possible_causes = []

        # 1. 订单量分析
        if order_count < 10:
            possible_causes.append("近期订单量显著下降")

        # 2. 差评分析
        if negative_keywords:
            top_issues = [kw[0] for kw in negative_keywords[:3]]
            possible_causes.append(f"差评关键词: {', '.join(top_issues)}")

        # 3. 广告分析
        if ad_roi and ad_roi < 1:
            possible_causes.append(f"广告 ROI 偏低 ({ad_roi:.2f})")
        if ad_spend and ad_spend > 10000:
            possible_causes.append(f"广告消耗过高 ({ad_spend:.0f}元)")

        # 生成建议
        recommendations = []
        if pain_points:
            recommendations.append(f"改进方向: {pain_points[0]}")
        if ad_roi and ad_roi < 1.5:
            recommendations.append("优化广告投放策略，调整出价和定向")
        if negative_keywords:
            recommendations.append("关注用户反馈，修复差评集中问题")
        if not recommendations:
            recommendations.append("数据正常，建议持续监控")

        analysis = {
            "trend": {
                "direction": "down" if order_count < 15 else "stable",
                "order_count": order_count,
                "gmv": gmv,
                "period_days": days,
            },
            "possible_causes": possible_causes or ["暂无明显异常"],
            "evidence": {
                "orders": order_summary,
                "reviews": {
                    "negative_keywords": negative_keywords,
                    "pain_points": pain_points,
                    "positive_rate": review_analysis.get("positive_rate", 0),
                },
                "ads": ads_summary,
            },
            "recommendations": recommendations,
            "data_sources": [
                f"{platform_prefix}get_orders",
                f"{platform_prefix}search_products",
                f"{platform_prefix}analyze_reviews",
                f"{platform_prefix}get_ads_report",
            ],
            "analyzed_at": datetime.now().isoformat(),
        }

        logger.info(f"[MCP Integration] 销量下降分析完成: {len(possible_causes)} 个可能原因")
        return analysis

    async def analyze_competitor_prices(
        self,
        keyword: str = "",
        platforms: list[str] = None,
    ) -> dict:
        """
        场景2: 分析竞品价格变化

        Args:
            keyword: 产品关键词
            platforms: 要搜索的平台列表

        Returns:
            {
                "competitors": [...],
                "price_comparison": {...},
                "trend": {...}
            }
        """
        logger.info(f"[MCP Integration] 竞品价格分析: keyword={keyword}")

        target_platforms = platforms or ["taobao", "jd"]
        all_products = []

        for platform in target_platforms:
            result = await self.call_tool(
                f"{platform}_search_products",
                {"keyword": keyword, "limit": 10},
            )
            if result.get("success"):
                products = result.get("result", {}).get("products", [])
                for p in products:
                    p["source_platform"] = platform
                all_products.extend(products)

        if not all_products:
            return {
                "success": False,
                "message": "未找到竞品数据",
                "competitors": [],
            }

        # 价格分析
        prices = [p.get("price", 0) for p in all_products]
        avg_price = sum(prices) / len(prices) if prices else 0
        min_price = min(prices) if prices else 0
        max_price = max(prices) if prices else 0

        # 按平台分组
        by_platform = {}
        for p in all_products:
            platform = p.get("source_platform", "unknown")
            if platform not in by_platform:
                by_platform[platform] = []
            by_platform[platform].append(p)

        analysis = {
            "success": True,
            "competitors": all_products,
            "price_comparison": {
                "avg": round(avg_price, 2),
                "min": min_price,
                "max": max_price,
                "range": round(max_price - min_price, 2),
            },
            "by_platform": {
                platform: {
                    "count": len(prods),
                    "avg_price": round(sum(p.get("price", 0) for p in prods) / max(len(prods), 1), 2),
                }
                for platform, prods in by_platform.items()
            },
            "recommendations": [
                f"竞品均价 {avg_price:.2f} 元，建议定价在 {avg_price * 0.9:.2f} - {avg_price * 1.1:.2f} 元区间",
                f"最低价 {min_price}，最高价 {max_price}，价差 {max_price - min_price:.2f}",
            ],
            "analyzed_at": datetime.now().isoformat(),
        }

        logger.info(f"[MCP Integration] 竞品分析完成: {len(all_products)} 个竞品")
        return analysis

    async def optimize_ad_budget(
        self,
        platform: str = "internal",
        days: int = 7,
    ) -> dict:
        """
        场景3: 优化广告投放预算

        Returns:
            {
                "current_performance": {...},
                "budget_recommendations": {...},
                "allocation_suggestions": [...]
            }
        """
        logger.info(f"[MCP Integration] 广告预算优化: platform={platform}")

        platform_prefix = f"{platform}_" if platform != "internal" else "internal_"
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        result = await self.call_tool(
            f"{platform_prefix}get_ads_report",
            {
                "start_date": start_date.strftime("%Y-%m-%d"),
                "end_date": end_date.strftime("%Y-%m-%d"),
            },
        )

        if not result.get("success"):
            return {
                "success": False,
                "message": "广告数据获取失败",
            }

        ads_data = result.get("result", {})
        summary = ads_data.get("summary", {})
        campaigns = ads_data.get("campaigns", [])

        total_spend = summary.get("spend", 0)
        total_revenue = summary.get("revenue", 0)
        total_roi = summary.get("roi", 0)
        total_ctr = summary.get("ctr", 0)

        # 预算建议
        recommendations = []

        if total_roi < 1.5:
            recommendations.append("整体 ROI 偏低，建议缩减预算或优化投放策略")
        elif total_roi > 3:
            recommendations.append("ROI 表现优秀，建议适当增加预算")

        if total_ctr < 2:
            recommendations.append("点击率偏低，建议优化素材和定向")

        # 按活动分析
        underperforming = [
            c for c in campaigns
            if c.get("roi", 0) < 1
        ]
        if underperforming:
            recommendations.append(
                f"有 {len(underperforming)} 个活动 ROI < 1，建议暂停或优化"
            )

        analysis = {
            "success": True,
            "current_performance": {
                "total_spend": total_spend,
                "total_revenue": total_revenue,
                "total_roi": total_roi,
                "total_ctr": total_ctr,
                "campaigns_count": len(campaigns),
            },
            "campaign_analysis": [
                {
                    "name": c.get("name", ""),
                    "roi": c.get("roi", 0),
                    "ctr": c.get("ctr", 0),
                    "status": c.get("status", ""),
                    "recommendation": (
                        "暂停或优化" if c.get("roi", 0) < 1
                        else "保持" if c.get("roi", 0) < 2
                        else "加大投入"
                    ),
                }
                for c in campaigns
            ],
            "budget_recommendations": {
                "suggested_budget_change": (
                    "increase" if total_roi > 3
                    else "decrease" if total_roi < 1.5
                    else "maintain"
                ),
                "suggested_change_pct": (
                    20 if total_roi > 3
                    else -15 if total_roi < 1.5
                    else 0
                ),
            },
            "recommendations": recommendations,
            "analyzed_at": datetime.now().isoformat(),
        }

        logger.info(f"[MCP Integration] 广告优化完成")
        return analysis

    # ==================== 意图路由 ====================

    async def route_intent(
        self,
        user_query: str,
        platform: str = "",
    ) -> dict:
        """
        根据用户意图自动路由到对应的分析场景

        Args:
            user_query: 用户自然语言查询
            platform: 指定平台（可选）

        Returns:
            {
                "matched_scene": str,
                "analysis_result": dict,
                "used_tools": list[str]
            }
        """
        query = user_query.lower()

        # 场景1: 销量分析
        sales_keywords = ["销量", "销售", "订单", "gmv", "下降", "下降原因", "为什么"]
        if any(kw in query for kw in sales_keywords):
            result = await self.analyze_sales_decline(platform=platform or "internal")
            return {
                "matched_scene": "sales_decline_analysis",
                "analysis_result": result,
                "used_tools": ["get_orders", "search_products", "analyze_reviews", "get_ads_report"],
            }

        # 场景2: 竞品分析
        competitor_keywords = ["竞品", "竞争", "价格变化", "价格对比", "对手"]
        if any(kw in query for kw in competitor_keywords):
            # 提取关键词
            keyword = ""
            for kw in ["口红", "面霜", "洗面奶", "精华", "防晒"]:
                if kw in query:
                    keyword = kw
                    break
            result = await self.analyze_competitor_prices(
                keyword=keyword or "护肤品",
                platforms=[platform] if platform else None,
            )
            return {
                "matched_scene": "competitor_price_analysis",
                "analysis_result": result,
                "used_tools": ["search_products"],
            }

        # 场景3: 广告优化
        ads_keywords = ["广告", "投放", "roi", "投放优化", "预算"]
        if any(kw in query for kw in ads_keywords):
            result = await self.optimize_ad_budget(platform=platform or "internal")
            return {
                "matched_scene": "ad_budget_optimization",
                "analysis_result": result,
                "used_tools": ["get_ads_report"],
            }

        # 默认: 通用搜索
        result = await self.call_tool(
            f"{platform or 'internal'}_search_products",
            {"keyword": user_query, "limit": 10},
        )
        return {
            "matched_scene": "product_search",
            "analysis_result": result,
            "used_tools": ["search_products"],
        }


# 全局单例
_mcp_integration_service: Optional[MCPIntegrationService] = None


def get_mcp_service() -> MCPIntegrationService:
    """获取 MCP 集成服务单例"""
    global _mcp_integration_service
    if _mcp_integration_service is None:
        _mcp_integration_service = MCPIntegrationService()
    return _mcp_integration_service