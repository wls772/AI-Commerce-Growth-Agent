"""
广告数据模型模块
管理广告投放数据的持久化存储和查询

表结构:
- ad_campaigns: 广告活动表
- ad_materials: 广告素材表

Mock数据:
- 提供真实感的模拟数据生成，支持无外部API的开发测试
"""

import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from knowledge.config import DB_PATH
from app.logger import logger


class AdvertisingDatabase:
    """
    广告数据库管理
    
    负责：
    1. 广告活动数据存储
    2. 广告素材数据存储
    3. Mock数据生成（用于开发测试）
    """

    def __init__(self, db_path: Optional[Path] = None):
        """
        初始化数据库连接
        
        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path or DB_PATH
        self._ensure_db_path()
        self._init_tables()

    def _ensure_db_path(self):
        """确保数据库目录存在"""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        """初始化数据库表"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()

            # 广告活动表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ad_campaigns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_name TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    date TEXT NOT NULL,
                    product TEXT DEFAULT '',
                    budget REAL DEFAULT 0,
                    impression INTEGER DEFAULT 0,
                    click INTEGER DEFAULT 0,
                    cost REAL DEFAULT 0,
                    conversion INTEGER DEFAULT 0,
                    revenue REAL DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建平台索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_campaigns_platform 
                ON ad_campaigns(platform)
            """)

            # 创建日期索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_campaigns_date 
                ON ad_campaigns(date DESC)
            """)

            # 创建活动状态索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_campaigns_status 
                ON ad_campaigns(status)
            """)

            # 广告素材表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ad_materials (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id INTEGER NOT NULL,
                    material_name TEXT NOT NULL,
                    material_type TEXT DEFAULT 'image',
                    title TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    ctr REAL DEFAULT 0,
                    cvr REAL DEFAULT 0,
                    roi REAL DEFAULT 0,
                    impression INTEGER DEFAULT 0,
                    click INTEGER DEFAULT 0,
                    conversion INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (campaign_id) REFERENCES ad_campaigns(id)
                )
            """)

            # 创建素材类型索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_materials_type 
                ON ad_materials(material_type)
            """)

            # 创建素材活动索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_materials_campaign 
                ON ad_materials(campaign_id)
            """)

            conn.commit()
            logger.info("[AdDatabase] 广告数据表初始化完成")

        finally:
            conn.close()

    # ==================== 广告活动操作 ====================

    def add_campaign(
        self,
        campaign_name: str,
        platform: str,
        date: str,
        product: str = "",
        budget: float = 0,
        impression: int = 0,
        click: int = 0,
        cost: float = 0,
        conversion: int = 0,
        revenue: float = 0,
        status: str = "active",
    ) -> int:
        """
        添加广告活动
        
        Args:
            campaign_name: 活动名称
            platform: 投放平台
            date: 日期 (YYYY-MM-DD)
            product: 关联商品
            budget: 预算
            impression: 曝光数
            click: 点击数
            cost: 花费
            conversion: 转化数
            revenue: 收入
            status: 状态
            
        Returns:
            活动ID
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO ad_campaigns 
                (campaign_name, platform, date, product, budget, 
                 impression, click, cost, conversion, revenue, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (campaign_name, platform, date, product, budget,
                 impression, click, cost, conversion, revenue, status),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_campaign(self, campaign_id: int) -> dict | None:
        """获取活动详情"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM ad_campaigns WHERE id = ?",
                (campaign_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def query_campaigns(
        self,
        platform: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        campaign_name: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[dict]:
        """
        查询广告活动
        
        Args:
            platform: 平台过滤
            start_date: 开始日期
            end_date: 结束日期
            campaign_name: 活动名称搜索
            status: 状态过滤
            
        Returns:
            活动列表
        """
        conn = self._get_connection()
        try:
            query = "SELECT * FROM ad_campaigns WHERE 1=1"
            params = []

            if platform:
                query += " AND platform = ?"
                params.append(platform)

            if start_date:
                query += " AND date >= ?"
                params.append(start_date)

            if end_date:
                query += " AND date <= ?"
                params.append(end_date)

            if campaign_name:
                query += " AND campaign_name LIKE ?"
                params.append(f"%{campaign_name}%")

            if status:
                query += " AND status = ?"
                params.append(status)

            query += " ORDER BY date DESC, cost DESC"

            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_campaign_stats(
        self,
        platform: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict:
        """
        获取广告活动统计
        
        Returns:
            统计数据 {total_impression, total_click, total_cost, ...}
        """
        conn = self._get_connection()
        try:
            query = """
                SELECT 
                    SUM(impression) as total_impression,
                    SUM(click) as total_click,
                    SUM(cost) as total_cost,
                    SUM(conversion) as total_conversion,
                    SUM(revenue) as total_revenue,
                    COUNT(DISTINCT id) as campaign_count,
                    AVG(impression) as avg_impression,
                    AVG(click) as avg_click,
                    AVG(cost) as avg_cost,
                    AVG(revenue) as avg_revenue
                FROM ad_campaigns
                WHERE 1=1
            """
            params = []

            if platform:
                query += " AND platform = ?"
                params.append(platform)

            if start_date:
                query += " AND date >= ?"
                params.append(start_date)

            if end_date:
                query += " AND date <= ?"
                params.append(end_date)

            cursor = conn.cursor()
            cursor.execute(query, params)
            row = cursor.fetchone()

            return {
                "total_impression": row["total_impression"] or 0,
                "total_click": row["total_click"] or 0,
                "total_cost": row["total_cost"] or 0,
                "total_conversion": row["total_conversion"] or 0,
                "total_revenue": row["total_revenue"] or 0,
                "campaign_count": row["campaign_count"] or 0,
                "avg_impression": row["avg_impression"] or 0,
                "avg_click": row["avg_click"] or 0,
                "avg_cost": row["avg_cost"] or 0,
                "avg_revenue": row["avg_revenue"] or 0,
            }
        finally:
            conn.close()

    # ==================== 广告素材操作 ====================

    def add_material(
        self,
        campaign_id: int,
        material_name: str,
        material_type: str = "image",
        title: str = "",
        description: str = "",
        ctr: float = 0,
        cvr: float = 0,
        roi: float = 0,
        impression: int = 0,
        click: int = 0,
        conversion: int = 0,
        status: str = "active",
    ) -> int:
        """
        添加广告素材
        
        Args:
            campaign_id: 关联活动ID
            material_name: 素材名称
            material_type: 素材类型 (image/video/copy)
            title: 素材标题
            description: 素材描述
            ctr: 点击率
            cvr: 转化率
            roi: 投资回报率
            impression: 曝光数
            click: 点击数
            conversion: 转化数
            status: 状态
            
        Returns:
            素材ID
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO ad_materials 
                (campaign_id, material_name, material_type, title, description,
                 ctr, cvr, roi, impression, click, conversion, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (campaign_id, material_name, material_type, title, description,
                 ctr, cvr, roi, impression, click, conversion, status),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_materials_by_campaign(self, campaign_id: int) -> list[dict]:
        """获取活动下的所有素材"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM ad_materials WHERE campaign_id = ? ORDER BY roi DESC",
                (campaign_id,),
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_top_materials(
        self,
        platform: Optional[str] = None,
        limit: int = 10,
        sort_by: str = "roi",
    ) -> list[dict]:
        """
        获取优质素材排行
        
        Args:
            platform: 平台过滤
            limit: 返回数量
            sort_by: 排序字段 (roi/ctr/cvr)
            
        Returns:
            素材列表
        """
        conn = self._get_connection()
        try:
            sort_map = {
                "roi": "m.roi DESC",
                "ctr": "m.ctr DESC",
                "cvr": "m.cvr DESC",
            }
            sort_expr = sort_map.get(sort_by, "m.roi DESC")

            query = f"""
                SELECT m.*, c.campaign_name, c.platform, c.date
                FROM ad_materials m
                JOIN ad_campaigns c ON m.campaign_id = c.id
                WHERE m.status = 'active'
            """
            params = []

            if platform:
                query += " AND c.platform = ?"
                params.append(platform)

            query += f" ORDER BY {sort_expr} LIMIT ?"
            params.append(limit)

            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    # ==================== Mock数据生成 ====================

    def generate_mock_data(
        self,
        days: int = 7,
        platform: str = "淘宝",
        product: str = "儿童防晒霜",
        campaign_prefix: str = "618大促",
    ) -> int:
        """
        生成Mock广告数据
        
        Args:
            days: 生成天数
            platform: 平台
            product: 商品
            campaign_prefix: 活动名称前缀
            
        Returns:
            生成的活动数量
        """
        platforms = ["淘宝", "天猫", "抖音", "小红书"]
        if platform not in platforms:
            platform = "淘宝"

        materials_pool = {
            "image": [
                "产品主图-白底",
                "场景图-沙滩使用",
                "对比图-使用前后",
                "卖点图-成分展示",
                "细节图-质地特写",
            ],
            "video": [
                "15s短视频-宝妈分享",
                "30s测评视频",
                "直播切片-产品展示",
                "教程视频-使用方法",
            ],
            "copy": [
                "爆款文案-限时优惠",
                "种草文案-真实体验",
                "知识文案-防晒科普",
                "情感文案-母爱关怀",
            ],
        }

        campaigns_created = 0
        base_date = datetime.now()

        for day_offset in range(days):
            date = (base_date - timedelta(days=day_offset)).strftime("%Y-%m-%d")
            
            # 每天创建2-3个活动
            num_campaigns = random.randint(2, 3)
            
            for i in range(num_campaigns):
                campaign_name = f"{campaign_prefix}-{platform}-计划{i+1}"
                
                # 生成模拟数据
                base_impression = random.randint(5000, 50000)
                ctr = round(random.uniform(0.01, 0.15), 4)
                click = int(base_impression * ctr)
                cpc = round(random.uniform(0.5, 5.0), 2)
                cost = round(click * cpc, 2)
                cvr = round(random.uniform(0.01, 0.08), 4)
                conversion = int(click * cvr)
                avg_order = round(random.uniform(50, 300), 2)
                revenue = round(conversion * avg_order, 2)
                budget = round(cost * random.uniform(1.2, 2.0), 2)

                # 随机活动状态
                status = random.choices(
                    ["active", "paused", "completed"],
                    weights=[70, 20, 10]
                )[0]

                campaign_id = self.add_campaign(
                    campaign_name=campaign_name,
                    platform=platform,
                    date=date,
                    product=product,
                    budget=budget,
                    impression=base_impression,
                    click=click,
                    cost=cost,
                    conversion=conversion,
                    revenue=revenue,
                    status=status,
                )
                campaigns_created += 1

                # 为每个活动生成素材
                self._generate_mock_materials(
                    campaign_id=campaign_id,
                    impression=base_impression,
                    click=click,
                    conversion=conversion,
                    materials_pool=materials_pool,
                )

        logger.info(f"[AdDatabase] 生成Mock数据: {campaigns_created}个活动")
        return campaigns_created

    def _generate_mock_materials(
        self,
        campaign_id: int,
        impression: int,
        click: int,
        conversion: int,
        materials_pool: dict,
    ):
        """
        为活动生成Mock素材
        
        每个活动生成2-4个素材，表现有好有差
        """
        all_types = list(materials_pool.keys())
        materials_per_campaign = random.randint(2, 4)
        
        # 随机选择素材类型
        selected_types = random.sample(all_types, min(materials_per_campaign, len(all_types)))
        
        for material_type in selected_types:
            names = materials_pool[material_type]
            name = random.choice(names)
            
            # 素材表现差异
            performance_factor = random.uniform(0.3, 1.5)  # 0.3x ~ 1.5x
            
            material_impression = int(impression * random.uniform(0.2, 0.6))
            base_ctr = random.uniform(0.02, 0.12)
            material_ctr = round(base_ctr * performance_factor, 4)
            material_click = int(material_impression * material_ctr)
            base_cvr = random.uniform(0.01, 0.06)
            material_cvr = round(base_cvr * performance_factor, 4)
            material_conversion = int(material_click * material_cvr)
            
            # ROI计算 (简化版)
            avg_value = random.uniform(80, 250)
            material_revenue = material_conversion * avg_value
            material_cost = material_click * random.uniform(1.0, 4.0)
            material_roi = round(material_revenue / max(material_cost, 1) * 100, 2)
            
            self.add_material(
                campaign_id=campaign_id,
                material_name=name,
                material_type=material_type,
                title=f"{name}标题版本",
                description=f"{name}的素材描述内容",
                ctr=material_ctr,
                cvr=material_cvr,
                roi=material_roi,
                impression=material_impression,
                click=material_click,
                conversion=material_conversion,
                status="active" if performance_factor > 0.6 else "paused",
            )

    def clear_all_data(self):
        """清空所有广告数据"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ad_materials")
            cursor.execute("DELETE FROM ad_campaigns")
            conn.commit()
            logger.info("[AdDatabase] 所有广告数据已清空")
        finally:
            conn.close()

    def get_data_summary(self) -> dict:
        """获取数据概览"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # 活动总数
            cursor.execute("SELECT COUNT(*) as total FROM ad_campaigns")
            campaign_count = cursor.fetchone()["total"]
            
            # 素材总数
            cursor.execute("SELECT COUNT(*) as total FROM ad_materials")
            material_count = cursor.fetchone()["total"]
            
            # 平台分布
            cursor.execute("""
                SELECT platform, COUNT(*) as count 
                FROM ad_campaigns 
                GROUP BY platform
            """)
            platforms = [dict(row) for row in cursor.fetchall()]
            
            # 日期范围
            cursor.execute("""
                SELECT MIN(date) as min_date, MAX(date) as max_date 
                FROM ad_campaigns
            """)
            date_range = dict(cursor.fetchone())
            
            return {
                "campaign_count": campaign_count,
                "material_count": material_count,
                "platforms": platforms,
                "date_range": date_range,
            }
        finally:
            conn.close()


# 全局数据库实例
ad_db = AdvertisingDatabase()
