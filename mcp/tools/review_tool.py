"""
评论 Tool - 用户评论采集与分析
提供评论查询、情感分析、痛点挖掘等能力

功能：
1. review_search - 查询商品评论
2. review_analyze - 评论综合分析
3. review_sentiment - 情感分析
4. review_refresh - 刷新评论数据
"""

from typing import Any

from mcp.server import BaseMCPTool
from mcp.connectors.review_connector import review_connector
from mcp.utils import run_async
from app.logger import logger


class ReviewSearchTool(BaseMCPTool):
    """评论搜索工具"""
    
    name = "review_search"
    description = "查询商品评论，支持情感筛选"
    category = "review"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "商品ID",
                },
                "sentiment": {
                    "type": "string",
                    "description": "情感筛选 (positive/neutral/negative)",
                    "enum": ["positive", "neutral", "negative"],
                },
                "limit": {
                    "type": "integer",
                    "description": "返回数量",
                    "default": 50,
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行评论搜索"""
        product_id = kwargs.get("product_id", "")
        sentiment = kwargs.get("sentiment", "")
        limit = kwargs.get("limit", 50)
        
        logger.info(f"[ReviewTool] 搜索评论: product_id={product_id}, sentiment={sentiment}")
        
        result = run_async(
            review_connector.fetch_data,
            product_id=product_id,
            sentiment=sentiment,
            limit=limit,
        )
        
        reviews = result.get("reviews", [])
        formatted = []
        
        for r in reviews:
            formatted.append({
                "id": r["id"],
                "product_id": r["product_id"],
                "content": r["content"],
                "sentiment": r["sentiment"],
                "sentiment_score": r.get("sentiment_score", 0),
                "keywords": r.get("keywords", []),
                "likes": r.get("likes", 0),
            })
        
        return {
            "success": True,
            "total": len(formatted),
            "reviews": formatted,
            "summary": self._build_summary(formatted),
        }
    
    def _build_summary(self, reviews: list[dict]) -> str:
        """构建摘要"""
        if not reviews:
            return "未找到评论数据"
        
        from collections import Counter
        sentiments = Counter(r["sentiment"] for r in reviews)
        positive = sentiments.get("positive", 0)
        total = len(reviews)
        
        return (
            f"共找到 {total} 条评论，"
            f"好评 {positive} 条 ({round(positive/max(total,1)*100, 1)}%)"
        )


class ReviewAnalyzeTool(BaseMCPTool):
    """评论分析工具"""
    
    name = "review_analyze"
    description = "评论综合分析，输出情感分布、关键词、痛点、购买原因"
    category = "review"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "商品ID（可选，不传则分析所有评论）",
                },
                "days": {
                    "type": "integer",
                    "description": "分析天数",
                    "default": 30,
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行评论分析"""
        product_id = kwargs.get("product_id", "")
        days = kwargs.get("days", 30)
        
        logger.info(f"[ReviewTool] 评论分析: product_id={product_id}, days={days}")
        
        result = run_async(
            review_connector.analyze_reviews,
            product_id=product_id,
            days=days,
        )
        
        if not result.get("success"):
            return result
        
        analysis = result["analysis"]
        
        return {
            "success": True,
            "analysis": {
                "total_reviews": analysis["total_reviews"],
                "sentiment_distribution": analysis["sentiment_distribution"],
                "positive_rate": analysis["positive_rate"],
                "avg_sentiment_score": analysis["avg_sentiment_score"],
                "top_keywords": analysis["top_keywords"],
                "pain_points": analysis["pain_points"],
                "purchase_reasons": analysis["purchase_reasons"],
            },
            "summary": result["summary"],
            "insights": self._generate_insights(analysis),
        }
    
    def _generate_insights(self, analysis: dict) -> list[str]:
        """生成分析洞察"""
        insights = []
        
        positive_rate = analysis.get("positive_rate", 0)
        
        if positive_rate >= 80:
            insights.append("好评率优秀(≥80%)，产品口碑良好")
        elif positive_rate >= 60:
            insights.append("好评率中等(60-80%)，有提升空间")
        else:
            insights.append("好评率偏低(<60%)，需要关注产品质量")
        
        pain_points = analysis.get("pain_points", [])
        if pain_points:
            insights.append(f"发现 {len(pain_points)} 个主要痛点，建议改进")
        
        top_keywords = analysis.get("top_keywords", [])
        if top_keywords:
            top3 = [k["keyword"] for k in top_keywords[:3]]
            insights.append(f"用户最关注：{', '.join(top3)}")
        
        return insights


class ReviewSentimentTool(BaseMCPTool):
    """情感分析工具"""
    
    name = "review_sentiment"
    description = "分析评论情感分布，判断用户满意度"
    category = "review"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "product_id": {
                    "type": "string",
                    "description": "商品ID",
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """执行情感分析"""
        product_id = kwargs.get("product_id", "")
        
        logger.info(f"[ReviewTool] 情感分析: product_id={product_id}")
        
        result = run_async(
            review_connector.analyze_reviews, product_id=product_id
        )
        
        if not result.get("success"):
            return result
        
        analysis = result["analysis"]
        dist = analysis["sentiment_distribution"]
        
        # 计算满意度等级
        positive_rate = analysis["positive_rate"]
        if positive_rate >= 80:
            satisfaction = "excellent"
        elif positive_rate >= 60:
            satisfaction = "good"
        elif positive_rate >= 40:
            satisfaction = "medium"
        else:
            satisfaction = "low"
        
        return {
            "success": True,
            "sentiment": {
                "distribution": dist,
                "positive_rate": positive_rate,
                "avg_score": analysis["avg_sentiment_score"],
                "satisfaction_level": satisfaction,
            },
            "summary": f"满意度等级：{satisfaction}，好评率 {positive_rate}%",
        }


class ReviewRefreshTool(BaseMCPTool):
    """评论数据刷新工具"""
    
    name = "review_refresh"
    description = "刷新评论数据，同步最新用户评价"
    category = "review"
    
    def execute(self, **kwargs) -> dict:
        """刷新评论数据"""
        logger.info("[ReviewTool] 刷新评论数据")
        
        result = run_async(
            review_connector.sync_data
        )
        
        return {
            "success": result.get("success", False),
            "message": result.get("message", ""),
            "record_count": result.get("record_count", 0),
        }


def register_review_tools(mcp_server):
    """注册所有评论相关工具"""
    mcp_server.register_tool(ReviewSearchTool())
    mcp_server.register_tool(ReviewAnalyzeTool())
    mcp_server.register_tool(ReviewSentimentTool())
    mcp_server.register_tool(ReviewRefreshTool())
    
    logger.info("[ReviewTool] 评论工具注册完成: 4个工具")
