"""
竞品数据连接器
负责监控竞品价格、排名、卖点等变化
"""

import asyncio
import random
from typing import Optional
from datetime import datetime, timedelta

from mcp.connectors import BaseConnector, MockDataGenerator
from mcp.database import MCPDatabase
from app.logger import logger


class CompetitorConnector(BaseConnector):
    """竞品数据连接器"""
    
    source_name = "competitor"
    is_available = True
    
    def __init__(self):
        super().__init__()
        self.db = MCPDatabase()
        self._competitor_brands = [
            "竞品品牌A", "竞品品牌B", "竞品品牌C",
            "竞品品牌D", "竞品品牌E",
        ]
    
    async def fetch_data(
        self,
        brand: str = "",
        category: str = "",
        days: int = 30,
    ) -> dict:
        """
        获取竞品数据
        
        Args:
            brand: 品牌筛选
            category: 分类筛选
            days: 查询天数
            
        Returns:
            竞品数据字典
        """
        competitors = self.db.get_competitors(
            brand=brand,
            category=category,
            days=days,
        )
        
        if not competitors:
            competitors = self._generate_mock_competitors(brand, category)
            for comp in competitors:
                self.db.add_competitor(comp)
        
        return {
            "total": len(competitors),
            "competitors": competitors,
            "source": self.source_name,
            "period_days": days,
            "fetched_at": datetime.now().isoformat(),
        }
    
    async def sync_data(self) -> dict:
        """同步竞品数据"""
        self._on_sync_start()
        
        try:
            record_count = 0
            
            categories = ["防晒霜", "面霜", "口红", "洗面奶", "精华液"]
            
            for brand in self._competitor_brands:
                for category in categories:
                    competitor = self._create_mock_competitor(brand, category)
                    self.db.add_competitor(competitor)
                    record_count += 1
            
            self._on_sync_complete(record_count)
            
            self.db.add_sync_log(
                source=self.source_name,
                status="success",
                message=f"同步完成，新增/更新 {record_count} 条竞品记录",
                record_count=record_count,
            )
            
            return {
                "success": True,
                "record_count": record_count,
                "message": f"竞品同步完成，共 {record_count} 条记录",
            }
            
        except Exception as e:
            self._on_sync_error(e)
            return {"success": False, "error": str(e)}
    
    def _generate_mock_competitors(
        self,
        brand: str = "",
        category: str = "",
    ) -> list[dict]:
        """生成 Mock 竞品数据"""
        competitors = []
        brands = [brand] if brand else self._competitor_brands
        categories = [category] if category else ["防晒霜", "面霜", "口红"]
        
        for b in brands:
            for c in categories:
                comp = self._create_mock_competitor(b, c)
                competitors.append(comp)
        
        return competitors
    
    def _create_mock_competitor(
        self,
        brand: str,
        category: str,
    ) -> dict:
        """创建单个 Mock 竞品记录"""
        price = MockDataGenerator.random_price(80, 400)
        original_price = round(price * 1.2, 2)
        change = round(random.uniform(-15, 15), 1)  # -15% ~ +15%
        
        highlights_map = {
            "防晒霜": ["SPF50+", "儿童可用", "物理防晒", "敏感肌友好"],
            "面霜": ["高保湿", "修复屏障", "抗老紧致", "补水锁水"],
            "口红": ["持久哑光", "丝绒质地", "不脱妆", "显白气色"],
            "洗面奶": ["氨基酸温和", "深层洁净", "控油", "不紧绷"],
            "精华液": ["高浓度", "快速吸收", "多效修护", "淡化细纹"],
        }
        
        return {
            "brand": brand,
            "product_name": f"{brand} {category}",
            "price": price,
            "original_price": original_price,
            "market_ranking": random.randint(1, 50),
            "sales_volume": MockDataGenerator.random_sales(500, 8000),
            "change_percent": change,
            "highlights": random.sample(
                highlights_map.get(category, ["热门", "高性价比"]),
                min(2, len(highlights_map.get(category, ["热门"])))
            ),
            "source": self.source_name,
            "tracked_date": datetime.now().strftime("%Y-%m-%d"),
        }
    
    async def monitor_changes(
        self,
        brand: str = "",
        days: int = 7,
    ) -> dict:
        """
        监控竞品变化
        
        对比指定时间段内的竞品数据变化
        """
        competitors = self.db.get_competitors(brand=brand, days=days)
        
        if len(competitors) < 2:
            # 生成变化数据
            return self._generate_mock_changes(brand)
        
        # 分析价格变化
        price_changes = []
        ranking_changes = []
        
        for i in range(1, len(competitors)):
            prev = competitors[i - 1]
            curr = competitors[i]
            
            price_diff = curr["price"] - prev["price"]
            ranking_diff = prev["market_ranking"] - curr["market_ranking"]
            
            if abs(price_diff) > 1:
                price_changes.append({
                    "brand": curr["brand"],
                    "product": curr["product_name"],
                    "change": round(price_diff / prev["price"] * 100, 2),
                    "direction": "up" if price_diff > 0 else "down",
                })
            
            if ranking_diff != 0:
                ranking_changes.append({
                    "brand": curr["brand"],
                    "product": curr["product_name"],
                    "change": ranking_diff,
                    "direction": "up" if ranking_diff > 0 else "down",
                })
        
        return {
            "success": True,
            "period_days": days,
            "total_competitors": len(competitors),
            "price_changes": price_changes,
            "ranking_changes": ranking_changes,
            "summary": self._build_change_summary(price_changes, ranking_changes),
        }
    
    def _generate_mock_changes(self, brand: str = "") -> dict:
        """生成 Mock 变化数据"""
        price_changes = []
        ranking_changes = []
        
        brands = [brand] if brand else self._competitor_brands[:3]
        categories = ["防晒霜", "面霜", "口红"]
        
        for b in brands:
            for c in categories:
                if random.random() < 0.4:  # 40% 概率有变化
                    direction = random.choice(["up", "down"])
                    change_pct = round(random.uniform(1, 10), 1)
                    
                    price_changes.append({
                        "brand": b,
                        "product": f"{b} {c}",
                        "change": change_pct,
                        "direction": direction,
                    })
                
                if random.random() < 0.3:
                    ranking_change = random.randint(-5, 5)
                    if ranking_change != 0:
                        ranking_changes.append({
                            "brand": b,
                            "product": f"{b} {c}",
                            "change": ranking_change,
                            "direction": "up" if ranking_change > 0 else "down",
                        })
        
        return {
            "success": True,
            "period_days": 7,
            "total_competitors": len(brands) * len(categories),
            "price_changes": price_changes,
            "ranking_changes": ranking_changes,
            "summary": self._build_change_summary(price_changes, ranking_changes),
            "is_mock": True,
        }
    
    def _build_change_summary(
        self,
        price_changes: list,
        ranking_changes: list,
    ) -> str:
        """构建变化摘要"""
        price_up = sum(1 for c in price_changes if c["direction"] == "up")
        price_down = sum(1 for c in price_changes if c["direction"] == "down")
        ranking_up = sum(1 for c in ranking_changes if c["direction"] == "up")
        ranking_down = sum(1 for c in ranking_changes if c["direction"] == "down")
        
        parts = []
        if price_up or price_down:
            parts.append(f"价格变化 {len(price_changes)} 项 (涨{price_up}/跌{price_down})")
        if ranking_up or ranking_down:
            parts.append(f"排名变化 {len(ranking_changes)} 项 (升{ranking_up}/降{ranking_down})")
        
        return "；".join(parts) if parts else "近期无明显变化"
    
    async def get_competitor_analysis(
        self,
        brand: str = "",
        category: str = "",
    ) -> dict:
        """
        获取竞品分析报告
        
        综合竞品数据，输出分析结论和建议
        """
        # 获取竞品数据
        competitors_result = await self.fetch_data(brand=brand, category=category)
        changes = await self.monitor_changes(brand=brand)
        
        competitors = competitors_result.get("competitors", [])
        
        if not competitors:
            return {
                "success": False,
                "error": "未找到竞品数据",
            }
        
        # 分析价格趋势
        prices = [c["price"] for c in competitors]
        avg_price = sum(prices) / len(prices)
        
        # 分析销量排名
        sorted_by_sales = sorted(competitors, key=lambda x: x["sales_volume"], reverse=True)
        top_competitor = sorted_by_sales[0] if sorted_by_sales else None
        
        # 分析卖点分布
        all_highlights = []
        for c in competitors:
            all_highlights.extend(c.get("highlights", []))
        
        from collections import Counter
        highlight_counts = Counter(all_highlights)
        top_highlights = highlight_counts.most_common(5)
        
        return {
            "success": True,
            "analysis": {
                "total_competitors": len(competitors),
                "avg_price": round(avg_price, 2),
                "price_range": {
                    "min": min(prices),
                    "max": max(prices),
                },
                "top_competitor": {
                    "brand": top_competitor["brand"] if top_competitor else "",
                    "product": top_competitor["product_name"] if top_competitor else "",
                    "sales": top_competitor["sales_volume"] if top_competitor else 0,
                    "price": top_competitor["price"] if top_competitor else 0,
                },
                "price_changes": changes.get("price_changes", []),
                "ranking_changes": changes.get("ranking_changes", []),
                "top_highlights": top_highlights,
            },
            "summary": self._build_analysis_summary(
                len(competitors), avg_price, top_competitor, top_highlights, changes
            ),
        }
    
    def _build_analysis_summary(
        self,
        total: int,
        avg_price: float,
        top: Optional[dict],
        highlights: list,
        changes: dict,
    ) -> str:
        """构建分析摘要"""
        parts = [f"共监控 {total} 个竞品"]
        
        if avg_price:
            parts.append(f"均价 ¥{avg_price:.1f}")
        
        if top:
            parts.append(f"头部竞品：{top['brand']} {top['product_name']}")
        
        if highlights:
            top3 = [h[0] for h in highlights[:3]]
            parts.append(f"热门卖点：{', '.join(top3)}")
        
        change_summary = changes.get("summary", "")
        if change_summary and change_summary != "近期无明显变化":
            parts.append(change_summary)
        
        return "；".join(parts)


# 全局实例
competitor_connector = CompetitorConnector()
