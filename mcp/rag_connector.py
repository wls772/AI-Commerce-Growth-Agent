"""
实时数据 RAG 增强模块
将 MCP 工具获取的实时数据注入向量数据库
使 Agent 能够查询最新的业务数据

流程：
1. 采集数据（MCP Tools）
2. 数据清洗和格式化
3. 生成 DocumentChunk
4. 存储到 Vector Database
5. Agent 查询时自动检索
"""

import json
import uuid
from typing import Optional
from datetime import datetime

from knowledge.rag.vector_store import vector_store
from knowledge.rag.splitter import DocumentChunk
from mcp.tool_calling import agent_tool_calling
from app.logger import logger


class RealTimeDataRAG:
    """
    实时数据 RAG 增强
    
    功能：
    1. 将实时商品数据转化为知识文档
    2. 将竞品数据转化为知识文档
    3. 将评论分析结果转化为知识文档
    4. 将广告数据转化为知识文档
    5. 支持增量更新和批量导入
    """
    
    def __init__(self):
        self._data_sources = {
            "product": self._import_product_data,
            "competitor": self._import_competitor_data,
            "review": self._import_review_data,
            "ads": self._import_ads_data,
        }
    
    def import_data(
        self,
        source: str = "",
        data: dict = None,
        auto_collect: bool = False,
    ) -> dict:
        """
        导入实时数据到 RAG 知识库
        
        Args:
            source: 数据来源 (product/competitor/review/ads/all)
            data: 直接提供的数据（可选）
            auto_collect: 是否自动从 MCP 工具采集
            
        Returns:
            导入结果
        """
        results = []
        
        if source == "all" or not source:
            # 导入所有数据源
            for src in self._data_sources:
                if auto_collect:
                    result = self._auto_import(src)
                    results.append(result)
        elif source in self._data_sources:
            if data:
                # 使用提供的数据
                method = self._data_sources[source]
                result = method(data)
                results.append(result)
            elif auto_collect:
                result = self._auto_import(source)
                results.append(result)
            else:
                return {
                    "success": False,
                    "error": f"请提供数据或设置 auto_collect=True",
                }
        else:
            return {
                "success": False,
                "error": f"未知数据源: {source}",
                "available_sources": list(self._data_sources.keys()) + ["all"],
            }
        
        # 汇总结果
        total_imported = sum(r.get("imported_chunks", 0) for r in results)
        success_count = sum(1 for r in results if r.get("success", False))
        
        return {
            "success": success_count > 0,
            "total_imported_chunks": total_imported,
            "sources_processed": len(results),
            "details": results,
        }
    
    def _auto_import(self, source: str) -> dict:
        """自动从 MCP 工具采集数据并导入"""
        try:
            data = self._collect_data_from_mcp(source)
            
            if not data:
                return {
                    "success": False,
                    "source": source,
                    "error": "数据采集失败",
                }
            
            method = self._data_sources[source]
            return method(data)
            
        except Exception as e:
            logger.error(f"[RealTimeRAG] 自动导入失败: {e}")
            return {
                "success": False,
                "source": source,
                "error": str(e),
            }
    
    def _collect_data_from_mcp(self, source: str) -> Optional[dict]:
        """从 MCP 工具采集数据"""
        try:
            if source == "product":
                result = agent_tool_calling.call_tool("product_search", {"limit": 10})
                if result.get("success"):
                    return result.get("result", {})
            
            elif source == "competitor":
                result = agent_tool_calling.call_tool("competitor_search", {"days": 30})
                if result.get("success"):
                    return result.get("result", {})
            
            elif source == "review":
                result = agent_tool_calling.call_tool("review_analyze", {"days": 30})
                if result.get("success"):
                    return result.get("result", {})
            
            elif source == "ads":
                result = agent_tool_calling.call_tool("ad_report", {"days": 7})
                if result.get("success"):
                    return result.get("result", {})
            
            return None
            
        except Exception as e:
            logger.warning(f"[RealTimeRAG] 数据采集异常: {e}")
            return None
    
    def _add_text_to_vector(self, text: str, metadata: dict) -> bool:
        """将单条文本添加到向量库"""
        chunk = DocumentChunk(
            chunk_id=f"rt_{uuid.uuid4().hex[:12]}",
            content=text,
            chunk_index=0,
            char_count=len(text),
            metadata=metadata,
        )
        
        try:
            added_ids = vector_store.add_document(
                chunks=[chunk],
                doc_type=metadata.get("source", "realtime"),
                source_file=f"realtime_{metadata.get('source', 'data')}",
            )
            return len(added_ids) > 0
        except Exception as e:
            logger.warning(f"[RealTimeRAG] 添加向量失败: {e}")
            return False
    
    def _import_product_data(self, data: dict) -> dict:
        """导入商品数据"""
        products = data.get("products", [])
        chunks_imported = 0
        
        for product in products:
            text = self._format_product_document(product)
            
            metadata = {
                "source": "realtime_product",
                "product_id": product.get("id", ""),
                "brand": product.get("brand", ""),
                "category": product.get("category", ""),
                "timestamp": datetime.now().isoformat(),
            }
            
            if self._add_text_to_vector(text, metadata):
                chunks_imported += 1
        
        logger.info(f"[RealTimeRAG] 商品数据导入: {chunks_imported} 条")
        
        return {
            "success": True,
            "source": "product",
            "imported_chunks": chunks_imported,
        }
    
    def _import_competitor_data(self, data: dict) -> dict:
        """导入竞品数据"""
        competitors = data.get("competitors", [])
        chunks_imported = 0
        
        for comp in competitors:
            text = self._format_competitor_document(comp)
            
            metadata = {
                "source": "realtime_competitor",
                "brand": comp.get("brand", ""),
                "tracked_date": comp.get("tracked_date", ""),
                "timestamp": datetime.now().isoformat(),
            }
            
            if self._add_text_to_vector(text, metadata):
                chunks_imported += 1
        
        logger.info(f"[RealTimeRAG] 竞品数据导入: {chunks_imported} 条")
        
        return {
            "success": True,
            "source": "competitor",
            "imported_chunks": chunks_imported,
        }
    
    def _import_review_data(self, data: dict) -> dict:
        """导入评论分析数据"""
        chunks_imported = 0
        
        summary = data.get("summary", "")
        analysis = data.get("analysis", {})
        
        if summary:
            text = self._format_review_summary(summary, analysis)
            
            metadata = {
                "source": "realtime_review",
                "type": "summary",
                "timestamp": datetime.now().isoformat(),
            }
            
            if self._add_text_to_vector(text, metadata):
                chunks_imported += 1
        
        # 导入痛点
        pain_points = analysis.get("pain_points", [])
        for pp in pain_points:
            text = f"用户痛点：{pp.get('content', '')}，关键词：{pp.get('keyword', '')}"
            
            metadata = {
                "source": "realtime_review",
                "type": "pain_point",
                "timestamp": datetime.now().isoformat(),
            }
            
            if self._add_text_to_vector(text, metadata):
                chunks_imported += 1
        
        logger.info(f"[RealTimeRAG] 评论数据导入: {chunks_imported} 条")
        
        return {
            "success": True,
            "source": "review",
            "imported_chunks": chunks_imported,
        }
    
    def _import_ads_data(self, data: dict) -> dict:
        """导入广告数据"""
        chunks_imported = 0
        
        report = data.get("report", {})
        
        if report:
            metrics = report.get("metrics", {})
            health = report.get("health_status", {})
            
            text = self._format_ads_document(metrics, health)
            
            metadata = {
                "source": "realtime_ads",
                "type": "report",
                "platform": report.get("platform", ""),
                "timestamp": datetime.now().isoformat(),
            }
            
            if self._add_text_to_vector(text, metadata):
                chunks_imported += 1
            
            # 导入活动数据
            for campaign in report.get("campaigns", [])[:5]:
                campaign_text = (
                    f"广告活动「{campaign.get('campaign_name', '')}」"
                    f"：曝光{campaign.get('impression', 0):,}，"
                    f"点击{campaign.get('click', 0):,}，"
                    f"CTR {campaign.get('ctr', 0)}%，"
                    f"CVR {campaign.get('cvr', 0)}%，"
                    f"花费¥{campaign.get('cost', 0):,.0f}，"
                    f"ROI {campaign.get('roi', 0)}%"
                )
                
                metadata = {
                    "source": "realtime_ads",
                    "type": "campaign",
                    "campaign_name": campaign.get("campaign_name", ""),
                    "timestamp": datetime.now().isoformat(),
                }
                
                if self._add_text_to_vector(campaign_text, metadata):
                    chunks_imported += 1
        
        logger.info(f"[RealTimeRAG] 广告数据导入: {chunks_imported} 条")
        
        return {
            "success": True,
            "source": "ads",
            "imported_chunks": chunks_imported,
        }
    
    def _format_product_document(self, product: dict) -> str:
        """格式化商品文档"""
        highlights = ", ".join(product.get("highlights", []))
        return (
            f"商品信息：{product.get('name', '')}，"
            f"品牌：{product.get('brand', '')}，"
            f"分类：{product.get('category', '')}，"
            f"价格：¥{product.get('price', 0)}，"
            f"销量：{product.get('sales', 0):,}，"
            f"评分：{product.get('rating', 0)}，"
            f"卖点：{highlights}。"
        )
    
    def _format_competitor_document(self, comp: dict) -> str:
        """格式化竞品文档"""
        highlights = ", ".join(comp.get("highlights", []))
        return (
            f"竞品监控：品牌{comp.get('brand', '')}，"
            f"产品{comp.get('product_name', '')}，"
            f"价格¥{comp.get('price', 0)}，"
            f"排名{comp.get('market_ranking', 0)}，"
            f"变化{comp.get('change_percent', 0)}%，"
            f"卖点：{highlights}。"
        )
    
    def _format_review_summary(self, summary: str, analysis: dict) -> str:
        """格式化评论摘要文档"""
        sentiment = analysis.get("sentiment_distribution", {})
        return (
            f"用户评论分析：{summary}。"
            f"情感分布：好评{sentiment.get('positive', 0)}条，"
            f"中性{sentiment.get('neutral', 0)}条，"
            f"差评{sentiment.get('negative', 0)}条。"
        )
    
    def _format_ads_document(self, metrics: dict, health: dict) -> str:
        """格式化广告文档"""
        return (
            f"广告投放数据："
            f"曝光{metrics.get('impression', 0):,}，"
            f"点击{metrics.get('click', 0):,}，"
            f"转化{metrics.get('conversion', 0):,}，"
            f"花费¥{metrics.get('cost', 0):,.0f}，"
            f"收入¥{metrics.get('revenue', 0):,.0f}，"
            f"ROI {metrics.get('roi', 0)}%，"
            f"CTR {metrics.get('ctr', 0)}%，"
            f"CVR {metrics.get('cvr', 0)}%，"
            f"健康度：{health.get('status', '')}（{health.get('score', 0)}分）。"
        )
    
    def get_rag_status(self) -> dict:
        """获取 RAG 状态"""
        vector_store.initialize()
        return {
            "vector_store": {
                "total_vectors": vector_store.total_count,
                "index_loaded": vector_store._is_initialized,
            },
            "data_sources": list(self._data_sources.keys()),
            "last_import": datetime.now().isoformat(),
        }


# 全局实例
realtime_data_rag = RealTimeDataRAG()


# 便捷函数
def import_realtime_data(source: str = "", auto_collect: bool = True) -> dict:
    """导入实时数据"""
    return realtime_data_rag.import_data(source=source, auto_collect=auto_collect)


def get_rag_status() -> dict:
    """获取 RAG 状态"""
    return realtime_data_rag.get_rag_status()
