"""
MCP API 路由
提供数据集成层的 HTTP 接口
"""

import asyncio
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional

from mcp.database import MCPDatabase
from mcp.tool_calling import agent_tool_calling
from mcp.rag_connector import realtime_data_rag, get_rag_status
from scheduler.sync_job import trigger_source_sync, trigger_all_sync, get_scheduler_status
from app.logger import logger

router = APIRouter(prefix="/mcp", tags=["MCP数据集成"])


class ToolExecuteRequest(BaseModel):
    """工具执行请求"""
    tool_name: str
    arguments: dict = {}
    session_id: str = ""


class SyncRequest(BaseModel):
    """同步请求"""
    source: str = ""


class RAGImportRequest(BaseModel):
    """RAG 数据导入请求"""
    source: str = ""
    auto_collect: bool = True
    data: Optional[dict] = None


# 工具管理
@router.get("/tools")
async def list_tools(category: Optional[str] = Query(None)):
    """获取所有可用的 MCP 工具列表"""
    try:
        tools = agent_tool_calling.get_available_tools()
        
        if category:
            tools = [t for t in tools if t.get("category") == category]
        
        return {
            "success": True,
            "tools": tools,
            "total": len(tools),
        }
    except Exception as e:
        logger.error(f"[MCP API] 获取工具列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tools/execute")
async def execute_tool(request: ToolExecuteRequest):
    """执行指定的 MCP 工具"""
    try:
        result = agent_tool_calling.call_tool(
            tool_name=request.tool_name,
            arguments=request.arguments,
            session_id=request.session_id,
        )
        return result
    except Exception as e:
        logger.error(f"[MCP API] 工具执行失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 商品数据
@router.get("/products")
async def get_products(
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    category: Optional[str] = Query(None, description="商品分类"),
    brand: Optional[str] = Query(None, description="品牌筛选"),
    limit: int = Query(50, ge=1, le=500),
):
    """获取商品数据"""
    try:
        db = MCPDatabase()
        products = db.search_products(
            keyword=keyword or "",
            category=category or "",
            brand=brand or "",
            limit=limit,
        )
        
        return {
            "success": True,
            "data": products,
            "total": len(products),
        }
    except Exception as e:
        logger.error(f"[MCP API] 获取商品数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/products/categories")
async def get_product_categories():
    """获取商品分类统计"""
    try:
        db = MCPDatabase()
        products = db.search_products(limit=500)
        
        # 手动统计分类
        category_counts = {}
        for p in products:
            cat = p.get("category", "unknown")
            category_counts[cat] = category_counts.get(cat, 0) + 1
        
        result = [{"category": k, "count": v} for k, v in category_counts.items()]
        result.sort(key=lambda x: x["count"], reverse=True)
        
        return {
            "success": True,
            "data": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 竞品数据
@router.get("/competitors")
async def get_competitors(
    brand: Optional[str] = Query(None, description="竞品品牌"),
    category: Optional[str] = Query(None, description="产品分类"),
    days: int = Query(30, ge=1, le=365, description="最近天数"),
    limit: int = Query(50, ge=1, le=500),
):
    """获取竞品数据"""
    try:
        db = MCPDatabase()
        competitors = db.get_competitors(
            brand=brand or "",
            category=category or "",
            days=days,
            limit=limit,
        )
        
        return {
            "success": True,
            "data": competitors,
            "total": len(competitors),
        }
    except Exception as e:
        logger.error(f"[MCP API] 获取竞品数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 评论数据
@router.get("/reviews")
async def get_reviews(
    product_id: Optional[str] = Query(None, description="商品ID"),
    sentiment: Optional[str] = Query(None, description="情感类型"),
    limit: int = Query(100, ge=1, le=1000),
):
    """获取评论数据"""
    try:
        db = MCPDatabase()
        reviews = db.get_reviews_by_product(
            product_id=product_id,
            sentiment=sentiment,
            limit=limit,
        )
        
        return {
            "success": True,
            "data": reviews,
            "total": len(reviews),
        }
    except Exception as e:
        logger.error(f"[MCP API] 获取评论数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reviews/stats")
async def get_review_stats():
    """获取评论统计数据"""
    try:
        db = MCPDatabase()
        # 获取所有评论并统计
        reviews = db.get_reviews_by_product(limit=1000)
        
        total = len(reviews)
        positive = sum(1 for r in reviews if r.get("sentiment") == "positive")
        neutral = sum(1 for r in reviews if r.get("sentiment") == "neutral")
        negative = sum(1 for r in reviews if r.get("sentiment") == "negative")
        avg_rating = sum(r.get("rating", 0) for r in reviews) / total if total > 0 else 0
        
        return {
            "success": True,
            "data": {
                "total_reviews": total,
                "positive": positive,
                "neutral": neutral,
                "negative": negative,
                "average_rating": round(avg_rating, 2),
                "sentiment_distribution": {
                    "positive": round(positive / total * 100, 1) if total > 0 else 0,
                    "neutral": round(neutral / total * 100, 1) if total > 0 else 0,
                    "negative": round(negative / total * 100, 1) if total > 0 else 0,
                },
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 广告数据
@router.get("/ads")
async def get_ads_data(
    platform: Optional[str] = Query(None, description="广告平台"),
    days: int = Query(7, ge=1, le=90, description="最近天数"),
):
    """获取广告数据"""
    try:
        result = agent_tool_calling.call_tool(
            "ad_report",
            {"platform": platform, "days": days},
        )
        return result
    except Exception as e:
        logger.error(f"[MCP API] 获取广告数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 数据同步
@router.post("/sync")
async def trigger_sync(request: SyncRequest):
    """触发数据同步"""
    try:
        if request.source == "all":
            result = trigger_all_sync()
        else:
            result = trigger_source_sync(request.source)
        return result
    except Exception as e:
        logger.error(f"[MCP API] 同步触发失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sync/status")
async def get_sync_status():
    """获取同步状态"""
    try:
        status = get_scheduler_status()
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sync/logs")
async def get_sync_logs(limit: int = Query(20, ge=1, le=100)):
    """获取同步日志"""
    try:
        db = MCPDatabase()
        logs = db.get_sync_logs(limit=limit)
        
        return {
            "success": True,
            "data": logs,
            "total": len(logs),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# RAG 数据管理
@router.post("/rag/import")
async def import_rag_data(request: RAGImportRequest):
    """导入实时数据到 RAG 知识库"""
    try:
        result = realtime_data_rag.import_data(
            source=request.source,
            data=request.data,
            auto_collect=request.auto_collect,
        )
        return result
    except Exception as e:
        logger.error(f"[MCP API] RAG 数据导入失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/rag/status")
async def rag_status():
    """获取 RAG 系统状态"""
    try:
        status = get_rag_status()
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 数据汇总
@router.get("/summary")
async def get_data_summary():
    """获取整体数据汇总"""
    try:
        db = MCPDatabase()
        summary = db.get_data_summary()
        
        scheduler_status = get_scheduler_status()
        rag_status_data = get_rag_status()
        
        return {
            "success": True,
            "data_summary": summary,
            "scheduler": scheduler_status,
            "rag": rag_status_data,
        }
    except Exception as e:
        logger.error(f"[MCP API] 获取数据汇总失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Agent 智能调用
@router.post("/agent/call")
async def agent_call_tool(request: ToolExecuteRequest):
    """Agent 智能工具调用"""
    try:
        result = agent_tool_calling.call_tool(
            tool_name=request.tool_name,
            arguments=request.arguments,
            session_id=request.session_id,
        )
        return result
    except Exception as e:
        logger.error(f"[MCP API] Agent 调用失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agent/recommend")
async def recommend_tools(
    query: str = Query(..., description="用户查询文本"),
    task_type: Optional[str] = Query(None, description="任务类型"),
):
    """推荐适合的 MCP 工具"""
    try:
        # 获取推荐的任务类型
        detected_type = agent_tool_calling.detect_task_type(query)
        
        # 获取推荐工具
        recommended = agent_tool_calling.get_recommended_tools(
            detected_type or task_type or "general"
        )
        
        return {
            "success": True,
            "detected_task_type": detected_type,
            "recommended_tools": recommended,
            "all_tools": agent_tool_calling.get_available_tools(),
        }
    except Exception as e:
        logger.error(f"[MCP API] 工具推荐失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
