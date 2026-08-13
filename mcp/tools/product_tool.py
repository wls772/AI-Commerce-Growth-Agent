"""
商品 Tool - 商品数据查询与分析
提供商品搜索、详情查询、对比分析、统计等能力

功能：
1. product_search - 关键词搜索商品
2. product_detail - 获取商品详情
3. product_compare - 多商品对比分析
4. product_stats - 商品数据统计
5. product_categories - 获取分类列表
6. product_refresh - 刷新商品数据
"""

import asyncio
from typing import Any, Optional

from mcp.server import BaseMCPTool
from mcp.connectors.ecommerce_connector import ecommerce_connector
from mcp.utils import run_async
from app.logger import logger


class ProductSearchTool(BaseMCPTool):
    """商品搜索工具"""
    
    name = "product_search"
    description = "搜索商品信息，支持关键词、分类、平台筛选"
    category = "product"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "搜索关键词（如：防晒霜、面霜等）",
                },
                "category": {
                    "type": "string",
                    "description": "商品分类筛选",
                },
                "platform": {
                    "type": "string",
                    "description": "平台筛选（淘宝/京东）",
                },
                "limit": {
                    "type": "integer",
                    "description": "返回数量，默认20",
                    "default": 20,
                },
            },
            "required": ["keyword"],
        }
    
    def execute(self, **kwargs) -> dict:
        """执行商品搜索"""
        keyword = kwargs.get("keyword", "")
        category = kwargs.get("category", "")
        platform = kwargs.get("platform", "")
        limit = kwargs.get("limit", 20)
        
        logger.info(f"[ProductTool] 搜索商品: keyword={keyword}, category={category}")
        
        # 调用 Connector 获取数据
        result = run_async(
            ecommerce_connector.fetch_data,
            keyword=keyword,
            category=category,
            platform=platform,
            limit=limit,
        )
        
        # 格式化为 Agent 友好的输出
        products = result.get("products", [])
        formatted_products = []
        
        for p in products:
            formatted_products.append({
                "id": p["id"],
                "name": p["name"],
                "brand": p.get("brand", ""),
                "price": p.get("price", 0),
                "original_price": p.get("original_price", 0),
                "discount": round((1 - p.get("price", 0) / max(p.get("original_price", p.get("price", 1)), 1)) * 100, 1) if p.get("original_price", 0) > 0 else 0,
                "sales": p.get("sales", 0),
                "rating": p.get("rating", 0),
                "review_count": p.get("review_count", 0),
                "highlights": p.get("highlights", []),
            })
        
        return {
            "success": True,
            "total": len(formatted_products),
            "products": formatted_products,
            "summary": self._build_summary(formatted_products),
            "fetched_at": result.get("fetched_at"),
        }
    
    def _build_summary(self, products: list[dict]) -> str:
        """构建搜索结果摘要"""
        if not products:
            return "未找到相关商品"
        
        total = len(products)
        avg_price = sum(p["price"] for p in products) / max(total, 1)
        total_sales = sum(p["sales"] for p in products)
        top_brand = max(set(p["brand"] for p in products), key=lambda x: sum(1 for p in products if p["brand"] == x))
        
        return (
            f"共找到 {total} 个商品，"
            f"平均价格 ¥{avg_price:.1f}，"
            f"总销量 {total_sales:,}，"
            f"主流品牌：{top_brand}"
        )


class ProductDetailTool(BaseMCPTool):
    """商品详情工具"""
    
    name = "product_detail"
    description = "获取商品详细信息，包括规格、卖点、评价等"
    category = "product"
    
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
            "required": ["product_id"],
        }
    
    def execute(self, **kwargs) -> dict:
        """获取商品详情"""
        product_id = kwargs.get("product_id", "")
        
        logger.info(f"[ProductTool] 获取商品详情: product_id={product_id}")
        
        product = ecommerce_connector.get_product_detail(product_id)
        
        if not product:
            return {
                "success": False,
                "error": f"商品不存在: {product_id}",
            }
        
        return {
            "success": True,
            "product": {
                "id": product["id"],
                "name": product["name"],
                "brand": product.get("brand", ""),
                "category": product.get("category", ""),
                "price": product.get("price", 0),
                "original_price": product.get("original_price", 0),
                "sales": product.get("sales", 0),
                "rating": product.get("rating", 0),
                "review_count": product.get("review_count", 0),
                "highlights": product.get("highlights", []),
                "detail": product.get("detail", {}),
            },
        }


class ProductCompareTool(BaseMCPTool):
    """商品对比工具"""
    
    name = "product_compare"
    description = "对比多个商品的价格、销量、评分等指标"
    category = "product"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "product_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "商品ID列表（至少2个）",
                },
            },
            "required": ["product_ids"],
        }
    
    def execute(self, **kwargs) -> dict:
        """执行商品对比"""
        product_ids = kwargs.get("product_ids", [])
        
        if len(product_ids) < 2:
            return {
                "success": False,
                "error": "至少需要2个商品ID进行对比",
            }
        
        logger.info(f"[ProductTool] 商品对比: {len(product_ids)}个商品")
        
        result = run_async(
            ecommerce_connector.compare_products, product_ids
        )
        
        if not result.get("success"):
            return result
        
        comparison = result["comparison"]
        
        return {
            "success": True,
            "comparison": {
                "products": [
                    {
                        "name": p["name"],
                        "brand": p.get("brand", ""),
                        "price": p["price"],
                        "sales": p["sales"],
                        "rating": p["rating"],
                        "highlights": p.get("highlights", []),
                    }
                    for p in comparison["products"]
                ],
                "price_range": comparison["price_range"],
                "best_value": comparison["best_value"]["name"] if isinstance(comparison["best_value"], dict) else str(comparison["best_value"]),
                "most_popular": comparison["most_popular"]["name"] if isinstance(comparison["most_popular"], dict) else str(comparison["most_popular"]),
            },
            "summary": self._build_comparison_summary(comparison),
        }
    
    def _build_comparison_summary(self, comparison: dict) -> str:
        """构建对比摘要"""
        products = comparison["products"]
        price_range = comparison["price_range"]
        best_value = comparison.get("best_value", {})
        most_popular = comparison.get("most_popular", {})
        
        best_name = best_value.get("name", "未知") if isinstance(best_value, dict) else str(best_value)
        popular_name = most_popular.get("name", "未知") if isinstance(most_popular, dict) else str(most_popular)
        
        return (
            f"对比 {len(products)} 个商品，"
            f"价格区间 ¥{price_range['min']}-¥{price_range['max']}，"
            f"性价比最高：{best_name}，"
            f"最受欢迎：{popular_name}"
        )


class ProductStatsTool(BaseMCPTool):
    """商品统计工具"""
    
    name = "product_stats"
    description = "获取商品数据统计，包括价格区间、销量、评分分布等"
    category = "product"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "商品分类（可选）",
                },
            },
        }
    
    def execute(self, **kwargs) -> dict:
        """获取商品统计"""
        category = kwargs.get("category", "")
        
        logger.info(f"[ProductTool] 商品统计: category={category}")
        
        stats = run_async(
            ecommerce_connector.get_stats, category=category
        )
        
        return {
            "success": True,
            "stats": stats,
            "summary": self._build_stats_summary(stats),
        }
    
    def _build_stats_summary(self, stats: dict) -> str:
        """构建统计摘要"""
        return (
            f"商品总数 {stats['total_products']}，"
            f"均价 ¥{stats['avg_price']}，"
            f"价格区间 ¥{stats['min_price']}-¥{stats['max_price']}，"
            f"总销量 {stats['total_sales']:,}，"
            f"平均评分 {stats['avg_rating']}"
        )


class ProductCategoriesTool(BaseMCPTool):
    """商品分类工具"""
    
    name = "product_categories"
    description = "获取所有商品分类列表及其统计数据"
    category = "product"
    
    def execute(self, **kwargs) -> dict:
        """获取分类列表"""
        logger.info("[ProductTool] 获取商品分类")
        
        categories = run_async(
            ecommerce_connector.get_categories
        )
        
        return {
            "success": True,
            "categories": categories,
            "total_categories": len(categories),
        }


class ProductRefreshTool(BaseMCPTool):
    """商品数据刷新工具"""
    
    name = "product_refresh"
    description = "刷新商品数据，从数据源同步最新商品信息"
    category = "product"
    
    def execute(self, **kwargs) -> dict:
        """刷新商品数据"""
        logger.info("[ProductTool] 刷新商品数据")
        
        result = run_async(
            ecommerce_connector.sync_data
        )
        
        return {
            "success": result.get("success", False),
            "message": result.get("message", ""),
            "record_count": result.get("record_count", 0),
        }


# ==================== 工具注册 ====================

def register_product_tools(mcp_server):
    """注册所有商品相关工具到 MCP Server"""
    mcp_server.register_tool(ProductSearchTool())
    mcp_server.register_tool(ProductDetailTool())
    mcp_server.register_tool(ProductCompareTool())
    mcp_server.register_tool(ProductStatsTool())
    mcp_server.register_tool(ProductCategoriesTool())
    mcp_server.register_tool(ProductRefreshTool())
    
    logger.info("[ProductTool] 商品工具注册完成: 6个工具")
