"""
MCP 数据库模型
管理商品、评论、竞品跟踪、同步日志等数据
"""

import sqlite3
import json
from pathlib import Path
from typing import Optional
from datetime import datetime

from app.logger import logger


class MCPDatabase:
    """MCP 数据管理"""
    
    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            db_path = Path(__file__).parent.parent / "database" / "mcp_data.db"
        self.db_path = db_path
        self._ensure_db_path()
        self._init_tables()
        logger.info(f"[MCPDatabase] 数据库初始化完成: {db_path}")
    
    def _ensure_db_path(self):
        """确保数据库目录存在"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_tables(self):
        """初始化数据表"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # 商品表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    brand TEXT,
                    category TEXT,
                    price REAL DEFAULT 0,
                    original_price REAL DEFAULT 0,
                    sales INTEGER DEFAULT 0,
                    rating REAL DEFAULT 0,
                    review_count INTEGER DEFAULT 0,
                    highlights TEXT,
                    source TEXT DEFAULT 'mock',
                    created_time TEXT,
                    updated_time TEXT
                )
            """)
            
            # 评论表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id TEXT PRIMARY KEY,
                    product_id TEXT NOT NULL,
                    content TEXT,
                    sentiment TEXT DEFAULT 'neutral',
                    sentiment_score REAL DEFAULT 0,
                    keywords TEXT,
                    likes INTEGER DEFAULT 0,
                    source TEXT DEFAULT 'mock',
                    created_time TEXT
                )
            """)
            
            # 竞品跟踪表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS competitor_tracking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    brand TEXT NOT NULL,
                    product_name TEXT,
                    price REAL DEFAULT 0,
                    original_price REAL DEFAULT 0,
                    market_ranking INTEGER DEFAULT 0,
                    sales_volume INTEGER DEFAULT 0,
                    change_percent REAL DEFAULT 0,
                    highlights TEXT,
                    source TEXT DEFAULT 'mock',
                    tracked_date TEXT
                )
            """)
            
            # 同步日志表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS data_sync_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    message TEXT,
                    record_count INTEGER DEFAULT 0,
                    created_time TEXT
                )
            """)

            # 平台商品表 (MCP Gateway 同步)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS platform_products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    price REAL DEFAULT 0,
                    sales INTEGER DEFAULT 0,
                    rating REAL DEFAULT 0,
                    stock INTEGER DEFAULT 0,
                    category TEXT,
                    raw_data TEXT,
                    update_time TEXT,
                    UNIQUE(platform, product_id)
                )
            """)

            # 平台订单表 (MCP Gateway 同步)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS platform_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    order_id TEXT NOT NULL,
                    product_id TEXT,
                    amount REAL DEFAULT 0,
                    quantity INTEGER DEFAULT 1,
                    status TEXT DEFAULT 'pending',
                    buyer_id TEXT,
                    raw_data TEXT,
                    created_time TEXT,
                    UNIQUE(platform, order_id)
                )
            """)

            # 平台评价表 (MCP Gateway 同步)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS platform_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    review_id TEXT NOT NULL,
                    product_id TEXT,
                    content TEXT,
                    sentiment TEXT DEFAULT 'neutral',
                    sentiment_score REAL DEFAULT 0,
                    rating INTEGER DEFAULT 0,
                    keywords TEXT,
                    raw_data TEXT,
                    created_time TEXT
                )
            """)

            # 平台广告数据表 (MCP Gateway 同步)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS platform_ads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT NOT NULL,
                    campaign_id TEXT NOT NULL,
                    impressions INTEGER DEFAULT 0,
                    clicks INTEGER DEFAULT 0,
                    spend REAL DEFAULT 0,
                    conversions INTEGER DEFAULT 0,
                    revenue REAL DEFAULT 0,
                    ctr REAL DEFAULT 0,
                    roi REAL DEFAULT 0,
                    raw_data TEXT,
                    created_time TEXT
                )
            """)

            # 平台连接配置表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS platform_connections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    platform TEXT UNIQUE NOT NULL,
                    app_key TEXT,
                    app_secret TEXT,
                    access_token TEXT,
                    is_connected INTEGER DEFAULT 0,
                    last_sync_time TEXT,
                    created_time TEXT,
                    updated_time TEXT
                )
            """)

            conn.commit()
        finally:
            conn.close()
    
    # ==================== 商品操作 ====================
    
    def add_product(self, product: dict) -> str:
        """添加商品"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            product_id = product.get("id") or f"P_{int(datetime.now().timestamp())}"
            
            highlights = product.get("highlights", [])
            if isinstance(highlights, str):
                highlights_json = json.dumps([highlights], ensure_ascii=False)
            elif isinstance(highlights, list):
                highlights_json = json.dumps(highlights, ensure_ascii=False)
            else:
                highlights_json = json.dumps([], ensure_ascii=False)
            
            cursor.execute("""
                INSERT OR REPLACE INTO products 
                (id, name, brand, category, price, original_price, sales, rating, 
                 review_count, highlights, source, created_time, updated_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                product_id,
                product.get("name", ""),
                product.get("brand", ""),
                product.get("category", ""),
                product.get("price", 0),
                product.get("original_price", 0),
                product.get("sales", 0),
                product.get("rating", 0),
                product.get("review_count", 0),
                highlights_json,
                product.get("source", "mock"),
                now,
                now,
            ))
            conn.commit()
            return product_id
        finally:
            conn.close()
    
    def search_products(
        self,
        keyword: str = "",
        brand: str = "",
        category: str = "",
        limit: int = 20,
    ) -> list[dict]:
        """搜索商品"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM products WHERE 1=1"
            params = []
            
            if keyword:
                query += " AND (name LIKE ? OR highlights LIKE ?)"
                params.extend([f"%{keyword}%", f"%{keyword}%"])
            
            if brand:
                query += " AND brand LIKE ?"
                params.append(f"%{brand}%")
            
            if category:
                query += " AND category LIKE ?"
                params.append(f"%{category}%")
            
            query += " ORDER BY sales DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "brand": row["brand"],
                    "category": row["category"],
                    "price": row["price"],
                    "sales": row["sales"],
                    "rating": row["rating"],
                    "highlights": json.loads(row["highlights"]) if row["highlights"] else [],
                    "source": row["source"],
                }
                for row in rows
            ]
        finally:
            conn.close()
    
    def get_product(self, product_id: str) -> Optional[dict]:
        """获取单个商品"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
            row = cursor.fetchone()
            
            if row:
                return {
                    "id": row["id"],
                    "name": row["name"],
                    "brand": row["brand"],
                    "category": row["category"],
                    "price": row["price"],
                    "original_price": row["original_price"],
                    "sales": row["sales"],
                    "rating": row["rating"],
                    "review_count": row["review_count"],
                    "highlights": json.loads(row["highlights"]) if row["highlights"] else [],
                    "source": row["source"],
                }
            return None
        finally:
            conn.close()
    
    # ==================== 评论操作 ====================
    
    def add_review(self, review: dict) -> str:
        """添加评论"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            review_id = review.get("id") or f"R_{int(datetime.now().timestamp())}"
            
            cursor.execute("""
                INSERT OR REPLACE INTO reviews
                (id, product_id, content, sentiment, sentiment_score, keywords, likes, source, created_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                review_id,
                review.get("product_id", ""),
                review.get("content", ""),
                review.get("sentiment", "neutral"),
                review.get("sentiment_score", 0),
                json.dumps(review.get("keywords", []), ensure_ascii=False),
                review.get("likes", 0),
                review.get("source", "mock"),
                review.get("created_time", datetime.now().isoformat()),
            ))
            conn.commit()
            return review_id
        finally:
            conn.close()
    
    def get_reviews_by_product(
        self,
        product_id: str = "",
        sentiment: str = "",
        limit: int = 50,
    ) -> list[dict]:
        """获取商品评论"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM reviews WHERE 1=1"
            params = []
            
            if product_id:
                query += " AND product_id = ?"
                params.append(product_id)
            
            if sentiment:
                query += " AND sentiment = ?"
                params.append(sentiment)
            
            query += " ORDER BY likes DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row["id"],
                    "product_id": row["product_id"],
                    "content": row["content"],
                    "sentiment": row["sentiment"],
                    "sentiment_score": row["sentiment_score"],
                    "keywords": json.loads(row["keywords"]) if row["keywords"] else [],
                    "likes": row["likes"],
                    "source": row["source"],
                    "created_time": row["created_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()
    
    # ==================== 竞品跟踪 ====================
    
    def add_competitor(self, competitor: dict) -> int:
        """添加竞品记录"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO competitor_tracking
                (brand, product_name, price, original_price, market_ranking, 
                 sales_volume, change_percent, highlights, source, tracked_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                competitor.get("brand", ""),
                competitor.get("product_name", ""),
                competitor.get("price", 0),
                competitor.get("original_price", 0),
                competitor.get("market_ranking", 0),
                competitor.get("sales_volume", 0),
                competitor.get("change_percent", 0),
                json.dumps(competitor.get("highlights", []), ensure_ascii=False),
                competitor.get("source", "mock"),
                competitor.get("tracked_date", datetime.now().strftime("%Y-%m-%d")),
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()
    
    def get_competitors(
        self,
        brand: str = "",
        category: str = "",
        days: int = 30,
        limit: int = 50,
    ) -> list[dict]:
        """获取竞品数据"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT * FROM competitor_tracking 
                WHERE tracked_date >= date('now', ?)
            """
            params = [f"-{days} days"]
            
            if brand:
                query += " AND brand LIKE ?"
                params.append(f"%{brand}%")
            
            if category:
                query += " AND product_name LIKE ?"
                params.append(f"%{category}%")
            
            query += " ORDER BY tracked_date DESC, sales_volume DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row["id"],
                    "brand": row["brand"],
                    "product_name": row["product_name"],
                    "price": row["price"],
                    "original_price": row["original_price"],
                    "market_ranking": row["market_ranking"],
                    "sales_volume": row["sales_volume"],
                    "change_percent": row["change_percent"],
                    "highlights": json.loads(row["highlights"]) if row["highlights"] else [],
                    "source": row["source"],
                    "tracked_date": row["tracked_date"],
                }
                for row in rows
            ]
        finally:
            conn.close()
    
    # ==================== 同步日志 ====================
    
    def add_sync_log(
        self,
        source: str,
        status: str,
        message: str = "",
        record_count: int = 0,
    ) -> int:
        """添加同步日志"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO data_sync_logs (source, status, message, record_count, created_time)
                VALUES (?, ?, ?, ?, ?)
            """, (
                source,
                status,
                message,
                record_count,
                datetime.now().isoformat(),
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()
    
    def get_sync_logs(self, source: str = "", limit: int = 20) -> list[dict]:
        """获取同步日志"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM data_sync_logs"
            params = []
            
            if source:
                query += " WHERE source = ?"
                params.append(source)
            
            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [
                {
                    "id": row["id"],
                    "source": row["source"],
                    "status": row["status"],
                    "message": row["message"],
                    "record_count": row["record_count"],
                    "created_time": row["created_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()
    
    def get_data_summary(self) -> dict:
        """获取数据汇总"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # 商品数量
            cursor.execute("SELECT COUNT(*) as count FROM products")
            product_count = cursor.fetchone()["count"]
            
            # 评论数量
            cursor.execute("SELECT COUNT(*) as count FROM reviews")
            review_count = cursor.fetchone()["count"]
            
            # 竞品跟踪记录
            cursor.execute("SELECT COUNT(*) as count FROM competitor_tracking")
            competitor_count = cursor.fetchone()["count"]
            
            # 最近同步
            cursor.execute("SELECT * FROM data_sync_logs ORDER BY created_time DESC LIMIT 1")
            last_sync = cursor.fetchone()

            # 平台数据统计
            cursor.execute("SELECT COUNT(*) as count FROM platform_products")
            platform_products = cursor.fetchone()["count"]

            cursor.execute("SELECT COUNT(*) as count FROM platform_orders")
            platform_orders = cursor.fetchone()["count"]

            cursor.execute("SELECT COUNT(*) as count FROM platform_reviews")
            platform_reviews = cursor.fetchone()["count"]

            cursor.execute("SELECT COUNT(*) as count FROM platform_ads")
            platform_ads = cursor.fetchone()["count"]
            
            return {
                "products": product_count,
                "reviews": review_count,
                "competitors": competitor_count,
                "last_sync": last_sync["created_time"] if last_sync else None,
                "platform_data": {
                    "products": platform_products,
                    "orders": platform_orders,
                    "reviews": platform_reviews,
                    "ads_campaigns": platform_ads,
                },
            }
        finally:
            conn.close()
    
    def clear_all_data(self):
        """清除所有数据"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM products")
            cursor.execute("DELETE FROM reviews")
            cursor.execute("DELETE FROM competitor_tracking")
            cursor.execute("DELETE FROM data_sync_logs")
            cursor.execute("DELETE FROM platform_products")
            cursor.execute("DELETE FROM platform_orders")
            cursor.execute("DELETE FROM platform_reviews")
            cursor.execute("DELETE FROM platform_ads")
            conn.commit()
            logger.info("[MCPDatabase] 所有数据已清除")
        finally:
            conn.close()

    # ==================== 平台数据操作 (MCP Gateway) ====================

    def upsert_platform_product(self, product: dict) -> int:
        """插入或更新平台商品"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute("""
                INSERT OR REPLACE INTO platform_products
                (platform, product_id, name, price, sales, rating, stock, category, raw_data, update_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                product.get("platform", ""),
                product.get("product_id", product.get("id", "")),
                product.get("name", ""),
                product.get("price", 0),
                product.get("sales", 0),
                product.get("rating", 0),
                product.get("stock", 0),
                product.get("category", ""),
                json.dumps(product, ensure_ascii=False),
                now,
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def upsert_platform_order(self, order: dict) -> int:
        """插入或更新平台订单"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO platform_orders
                (platform, order_id, product_id, amount, quantity, status, buyer_id, raw_data, created_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                order.get("platform", ""),
                order.get("order_id", ""),
                order.get("product_id", ""),
                order.get("amount", 0),
                order.get("quantity", 1),
                order.get("status", "pending"),
                order.get("buyer_id", ""),
                json.dumps(order, ensure_ascii=False),
                order.get("created_time", datetime.now().isoformat()),
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def upsert_platform_review(self, review: dict) -> int:
        """插入平台评价"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO platform_reviews
                (platform, review_id, product_id, content, sentiment, sentiment_score, rating, keywords, raw_data, created_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                review.get("platform", ""),
                review.get("review_id", ""),
                review.get("product_id", ""),
                review.get("content", ""),
                review.get("sentiment", "neutral"),
                review.get("sentiment_score", 0),
                review.get("rating", 0),
                json.dumps(review.get("keywords", []), ensure_ascii=False),
                json.dumps(review, ensure_ascii=False),
                review.get("created_time", datetime.now().isoformat()),
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def upsert_platform_ad(self, ad: dict) -> int:
        """插入或更新平台广告数据"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO platform_ads
                (platform, campaign_id, impressions, clicks, spend, conversions, revenue, ctr, roi, raw_data, created_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ad.get("platform", ""),
                ad.get("campaign_id", ""),
                ad.get("impressions", 0),
                ad.get("clicks", 0),
                ad.get("spend", 0),
                ad.get("conversions", 0),
                ad.get("revenue", 0),
                ad.get("ctr", 0),
                ad.get("roi", 0),
                json.dumps(ad, ensure_ascii=False),
                ad.get("created_time", datetime.now().isoformat()),
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_platform_products(
        self,
        platform: str = "",
        category: str = "",
        keyword: str = "",
        limit: int = 50,
    ) -> list[dict]:
        """查询平台商品"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM platform_products WHERE 1=1"
            params = []

            if platform:
                query += " AND platform = ?"
                params.append(platform)
            if category:
                query += " AND category LIKE ?"
                params.append(f"%{category}%")
            if keyword:
                query += " AND name LIKE ?"
                params.append(f"%{keyword}%")

            query += " ORDER BY sales DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [
                {
                    "id": row["id"],
                    "platform": row["platform"],
                    "product_id": row["product_id"],
                    "name": row["name"],
                    "price": row["price"],
                    "sales": row["sales"],
                    "rating": row["rating"],
                    "stock": row["stock"],
                    "category": row["category"],
                    "update_time": row["update_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_platform_orders(
        self,
        platform: str = "",
        status: str = "",
        start_date: str = "",
        end_date: str = "",
        limit: int = 100,
    ) -> list[dict]:
        """查询平台订单"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM platform_orders WHERE 1=1"
            params = []

            if platform:
                query += " AND platform = ?"
                params.append(platform)
            if status:
                query += " AND status = ?"
                params.append(status)
            if start_date:
                query += " AND created_time >= ?"
                params.append(start_date)
            if end_date:
                query += " AND created_time <= ?"
                params.append(end_date)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [
                {
                    "id": row["id"],
                    "platform": row["platform"],
                    "order_id": row["order_id"],
                    "product_id": row["product_id"],
                    "amount": row["amount"],
                    "quantity": row["quantity"],
                    "status": row["status"],
                    "created_time": row["created_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_platform_reviews(
        self,
        platform: str = "",
        product_id: str = "",
        sentiment: str = "",
        limit: int = 50,
    ) -> list[dict]:
        """查询平台评价"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM platform_reviews WHERE 1=1"
            params = []

            if platform:
                query += " AND platform = ?"
                params.append(platform)
            if product_id:
                query += " AND product_id = ?"
                params.append(product_id)
            if sentiment:
                query += " AND sentiment = ?"
                params.append(sentiment)

            query += " ORDER BY id DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [
                {
                    "id": row["id"],
                    "platform": row["platform"],
                    "review_id": row["review_id"],
                    "product_id": row["product_id"],
                    "content": row["content"],
                    "sentiment": row["sentiment"],
                    "sentiment_score": row["sentiment_score"],
                    "rating": row["rating"],
                    "keywords": json.loads(row["keywords"]) if row["keywords"] else [],
                    "created_time": row["created_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_platform_ads(
        self,
        platform: str = "",
        campaign_id: str = "",
        limit: int = 50,
    ) -> list[dict]:
        """查询平台广告数据"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM platform_ads WHERE 1=1"
            params = []

            if platform:
                query += " AND platform = ?"
                params.append(platform)
            if campaign_id:
                query += " AND campaign_id = ?"
                params.append(campaign_id)

            query += " ORDER BY id DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [
                {
                    "id": row["id"],
                    "platform": row["platform"],
                    "campaign_id": row["campaign_id"],
                    "impressions": row["impressions"],
                    "clicks": row["clicks"],
                    "spend": row["spend"],
                    "conversions": row["conversions"],
                    "revenue": row["revenue"],
                    "ctr": row["ctr"],
                    "roi": row["roi"],
                    "created_time": row["created_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_platform_stats(self, platform: str = "") -> dict:
        """获取平台数据统计"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            stats = {}

            # 商品统计
            query = "SELECT COUNT(*) as count FROM platform_products"
            params = []
            if platform:
                query += " WHERE platform = ?"
                params.append(platform)
            cursor.execute(query, params)
            stats["products"] = cursor.fetchone()["count"]

            # 订单统计
            query = "SELECT COUNT(*) as count, SUM(amount) as total_amount FROM platform_orders"
            params = []
            if platform:
                query += " WHERE platform = ?"
                params.append(platform)
            cursor.execute(query, params)
            row = cursor.fetchone()
            stats["orders"] = row["count"]
            stats["gmv"] = row["total_amount"] or 0

            # 评价统计
            query = "SELECT COUNT(*) as count FROM platform_reviews"
            params = []
            if platform:
                query += " WHERE platform = ?"
                params.append(platform)
            cursor.execute(query, params)
            stats["reviews"] = cursor.fetchone()["count"]

            # 广告统计
            query = "SELECT COUNT(*) as count, SUM(spend) as total_spend, SUM(revenue) as total_revenue FROM platform_ads"
            params = []
            if platform:
                query += " WHERE platform = ?"
                params.append(platform)
            cursor.execute(query, params)
            row = cursor.fetchone()
            stats["campaigns"] = row["count"]
            stats["ad_spend"] = row["total_spend"] or 0
            stats["ad_revenue"] = row["total_revenue"] or 0

            return stats
        finally:
            conn.close()

    def get_platform_connection(self, platform: str) -> dict:
        """获取平台连接配置"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM platform_connections WHERE platform = ?",
                (platform,),
            )
            row = cursor.fetchone()
            if row:
                return {
                    "platform": row["platform"],
                    "app_key": row["app_key"],
                    "app_secret": row["app_secret"],
                    "is_connected": bool(row["is_connected"]),
                    "last_sync_time": row["last_sync_time"],
                }
            return {"platform": platform, "is_connected": False}
        finally:
            conn.close()

    def upsert_platform_connection(
        self,
        platform: str,
        app_key: str = "",
        app_secret: str = "",
        access_token: str = "",
        is_connected: bool = False,
    ) -> int:
        """保存平台连接配置"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute("""
                INSERT OR REPLACE INTO platform_connections
                (platform, app_key, app_secret, access_token, is_connected, updated_time)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                platform,
                app_key,
                app_secret,
                access_token,
                1 if is_connected else 0,
                now,
            ))
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_all_platform_connections(self) -> list[dict]:
        """获取所有平台连接状态"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM platform_connections")
            rows = cursor.fetchall()
            return [
                {
                    "platform": row["platform"],
                    "is_connected": bool(row["is_connected"]),
                    "last_sync_time": row["last_sync_time"],
                    "updated_time": row["updated_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()
