"""
电商数据连接器
负责从电商平台（淘宝、京东等）获取商品数据
当前使用 Mock 数据降级，未来可接入真实 API
"""

import asyncio
import random
from typing import Optional
from datetime import datetime, timedelta

from mcp.connectors import BaseConnector, MockDataGenerator
from mcp.database import MCPDatabase
from app.logger import logger


class EcommerceConnector(BaseConnector):
    """电商数据连接器"""
    
    source_name = "ecommerce"
    is_available = True  # Mock 模式始终可用
    
    def __init__(self):
        super().__init__()
        self.db = MCPDatabase()
        self._platforms = ["淘宝", "京东"]
    
    async def fetch_data(
        self,
        keyword: str = "",
        category: str = "",
        platform: str = "",
        limit: int = 20,
    ) -> dict:
        """
        获取商品数据
        
        Args:
            keyword: 搜索关键词
            category: 商品分类
            platform: 平台筛选
            limit: 返回数量
            
        Returns:
            商品数据字典
        """
        # 从数据库查询
        products = self.db.search_products(
            keyword=keyword,
            category=category,
            limit=limit,
        )
        
        # 如果没有数据，生成 Mock 数据
        if not products:
            products = self._generate_mock_products(keyword, category, platform, limit)
            # 保存到数据库
            for product in products:
                self.db.add_product(product)
        
        return {
            "total": len(products),
            "products": products,
            "source": self.source_name,
            "platform": platform or "all",
            "fetched_at": datetime.now().isoformat(),
        }
    
    async def sync_data(self) -> dict:
        """
        同步商品数据
        定时任务调用，从电商平台拉取最新商品信息
        """
        self._on_sync_start()
        
        try:
            record_count = 0
            
            # 生成各类别商品数据
            categories = ["防晒霜", "面霜", "口红", "洗面奶", "精华液"]
            brands = ["品牌A", "品牌B", "品牌C", "品牌D", "品牌E"]
            
            for category in categories:
                for brand in brands:
                    product = self._create_mock_product(
                        brand=brand,
                        category=category,
                    )
                    self.db.add_product(product)
                    record_count += 1
            
            self._on_sync_complete(record_count)
            
            # 记录同步日志
            self.db.add_sync_log(
                source=self.source_name,
                status="success",
                message=f"同步完成，新增/更新 {record_count} 条商品",
                record_count=record_count,
            )
            
            return {
                "success": True,
                "record_count": record_count,
                "message": f"同步完成，共 {record_count} 条商品",
            }
            
        except Exception as e:
            self._on_sync_error(e)
            self.db.add_sync_log(
                source=self.source_name,
                status="failed",
                message=str(e),
            )
            return {
                "success": False,
                "error": str(e),
            }
    
    def _generate_mock_products(
        self,
        keyword: str,
        category: str = "",
        platform: str = "",
        limit: int = 20,
    ) -> list[dict]:
        """生成 Mock 商品数据"""
        products = []
        
        # 确定分类
        if category:
            categories = [category]
        elif keyword:
            categories = [keyword]
        else:
            categories = ["防晒霜", "面霜", "口红"]
        
        brands = ["品牌A", "品牌B", "品牌C", "品牌D", "品牌E"]
        
        for i in range(min(limit, 10)):
            category = random.choice(categories)
            brand = random.choice(brands)
            
            product = self._create_mock_product(
                brand=brand,
                category=category,
                keyword=keyword,
                index=i,
            )
            products.append(product)
        
        return products
    
    def _create_mock_product(
        self,
        brand: str = "",
        category: str = "",
        keyword: str = "",
        index: int = 0,
    ) -> dict:
        """创建单个 Mock 商品"""
        price = MockDataGenerator.random_price(50, 500)
        original_price = round(price * 1.3, 2)
        
        # 商品名称
        if keyword:
            name = f"{keyword}{category or ''} {brand}款{index+1}"
        else:
            name = f"{brand} {category} 商品{index+1}"
        
        # 根据分类生成卖点
        highlights_map = {
            "防晒霜": ["SPF50+", "温和不刺激", "防水防汗", "轻薄透气"],
            "面霜": ["保湿补水", "美白淡斑", "紧致抗皱", "舒缓修复"],
            "口红": ["持久不脱色", "丝绒质感", "显色度高", "滋润不拔干"],
            "洗面奶": ["深层清洁", "温和氨基酸", "控油保湿", "敏感肌适用"],
            "精华液": ["高浓度活性", "快速吸收", "多效合一", "淡化细纹"],
        }
        
        highlights = random.sample(
            highlights_map.get(category, ["品质保证", "热销产品", "好评如潮"]),
            min(3, len(highlights_map.get(category, ["品质保证"])))
        )
        
        return {
            "id": f"P_{datetime.now().strftime('%Y%m%d')}_{random.randint(1000, 9999)}",
            "name": name,
            "brand": brand or random.choice(["品牌A", "品牌B", "品牌C"]),
            "category": category or random.choice(["防晒霜", "面霜", "口红"]),
            "price": price,
            "original_price": original_price,
            "sales": MockDataGenerator.random_sales(100, 10000),
            "rating": MockDataGenerator.random_rating(3.8, 5.0),
            "review_count": random.randint(50, 5000),
            "highlights": highlights,
            "source": self.source_name,
        }
    
    def get_product_detail(self, product_id: str) -> Optional[dict]:
        """获取商品详情"""
        product = self.db.get_product(product_id)
        
        if not product:
            # 生成 Mock 详情
            product = {
                "id": product_id,
                "name": f"商品_{product_id}",
                "brand": "测试品牌",
                "category": "测试分类",
                "price": 199.9,
                "original_price": 299.9,
                "sales": 5000,
                "rating": 4.8,
                "review_count": 1000,
                "highlights": ["卖点1", "卖点2", "卖点3"],
                "source": self.source_name,
                "detail": {
                    "description": "这是一款优质商品，采用高品质原材料制作",
                    "specifications": {
                        "规格1": "标准",
                        "规格2": "可选",
                    },
                    "tags": ["热销", "新品", "推荐"],
                },
            }
        
        # 添加详情信息
        product["detail"] = product.get("detail", {
            "description": f"{product['name']} - 优质产品，值得信赖",
            "tags": ["热销", "推荐"],
            "specifications": {},
        })
        
        return product
    
    async def compare_products(self, product_ids: list[str]) -> dict:
        """对比多个商品"""
        products = []
        
        for pid in product_ids:
            product = self.get_product_detail(pid)
            if product:
                products.append(product)
        
        if len(products) < 2:
            return {
                "success": False,
                "error": "至少需要2个商品进行对比",
            }
        
        # 计算对比指标
        prices = [p["price"] for p in products]
        ratings = [p["rating"] for p in products]
        sales = [p["sales"] for p in products]
        
        return {
            "success": True,
            "comparison": {
                "products": products,
                "price_range": {"min": min(prices), "max": max(prices)},
                "rating_range": {"min": min(ratings), "max": max(ratings)},
                "total_sales": sum(sales),
                "best_value": max(products, key=lambda x: x["rating"] / max(x["price"], 1)),
                "most_popular": max(products, key=lambda x: x["sales"]),
            },
        }
    
    async def get_categories(self) -> list[dict]:
        """获取商品分类列表"""
        categories = [
            {"name": "防晒霜", "count": 150, "avg_price": 128.0},
            {"name": "面霜", "count": 200, "avg_price": 198.0},
            {"name": "口红", "count": 180, "avg_price": 158.0},
            {"name": "洗面奶", "count": 120, "avg_price": 68.0},
            {"name": "精华液", "count": 100, "avg_price": 398.0},
        ]
        return categories
    
    async def get_stats(self, category: str = "") -> dict:
        """获取商品数据统计"""
        query = "SELECT * FROM products"
        params = []
        
        if category:
            query += " WHERE category LIKE ?"
            params.append(f"%{category}%")
        
        conn = self.db._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            if not rows:
                # 返回 Mock 统计
                return self._generate_mock_stats(category)
            
            total = len(rows)
            prices = [row["price"] for row in rows]
            sales = [row["sales"] for row in rows]
            ratings = [row["rating"] for row in rows]
            
            return {
                "total_products": total,
                "avg_price": round(sum(prices) / max(total, 1), 2),
                "min_price": min(prices) if prices else 0,
                "max_price": max(prices) if prices else 0,
                "total_sales": sum(sales),
                "avg_rating": round(sum(ratings) / max(total, 1), 2),
                "category": category or "all",
                "source": self.source_name,
            }
        finally:
            conn.close()
    
    def _generate_mock_stats(self, category: str = "") -> dict:
        """生成 Mock 统计数据"""
        return {
            "total_products": random.randint(100, 500),
            "avg_price": round(MockDataGenerator.random_price(50, 500), 2),
            "min_price": 29.9,
            "max_price": 999.0,
            "total_sales": random.randint(50000, 200000),
            "avg_rating": round(MockDataGenerator.random_rating(4.0, 4.8), 2),
            "category": category or "all",
            "source": self.source_name,
            "is_mock": True,
        }


# 全局实例
ecommerce_connector = EcommerceConnector()
