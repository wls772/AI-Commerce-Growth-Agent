"""
广告数据连接器
负责从广告平台获取投放数据
支持曝光、点击、转化、成本、ROI 等指标
"""

import asyncio
import random
from typing import Optional
from datetime import datetime, timedelta

from mcp.connectors import BaseConnector, MockDataGenerator
from mcp.database import MCPDatabase
from app.logger import logger


class AdsConnector(BaseConnector):
    """广告数据连接器"""
    
    source_name = "ads"
    is_available = True
    
    def __init__(self):
        super().__init__()
        self.db = MCPDatabase()
        self._platforms = ["淘宝直通车", "京东快车", "巨量引擎"]
    
    async def fetch_data(
        self,
        platform: str = "",
        campaign: str = "",
        days: int = 7,
    ) -> dict:
        """
        获取广告数据
        
        Args:
            platform: 广告平台
            campaign: 活动名称
            days: 查询天数
            
        Returns:
            广告数据字典
        """
        # 从已有的广告数据库获取
        try:
            from database.advertising_models import AdvertisingDatabase
            ad_db = AdvertisingDatabase()
            
            # 查询活动
            campaigns = ad_db.query_campaigns(
                platform=platform or None,
                days=days,
            )
            
            if campaign:
                campaigns = [c for c in campaigns if campaign in c.get("campaign_name", "")]
            
            if campaigns:
                return self._format_ad_data(campaigns, platform, days)
        except Exception as e:
            logger.warning(f"[AdsConnector] 查询广告数据库失败: {e}")
        
        # 生成 Mock 数据
        campaigns = self._generate_mock_ads(platform, campaign, days)
        return self._format_mock_data(campaigns, platform, days)
    
    async def sync_data(self) -> dict:
        """同步广告数据"""
        self._on_sync_start()
        
        try:
            # 调用已有的广告数据库同步
            try:
                from database.advertising_models import AdvertisingDatabase
                ad_db = AdvertisingDatabase()
                
                # 刷新Mock数据
                platforms = ["淘宝", "京东"]
                total_count = 0
                
                for platform in platforms:
                    count = ad_db.generate_mock_data(days=7, platform=platform)
                    total_count += count
                
                self._on_sync_complete(total_count)
                
                self.db.add_sync_log(
                    source=self.source_name,
                    status="success",
                    message=f"广告数据同步完成，新增 {total_count} 条活动",
                    record_count=total_count,
                )
                
                return {
                    "success": True,
                    "record_count": total_count,
                    "message": f"广告数据同步完成",
                }
            except Exception as e:
                # Mock 模式
                record_count = 15
                self._on_sync_complete(record_count)
                
                self.db.add_sync_log(
                    source=self.source_name,
                    status="success",
                    message=f"Mock 同步完成",
                    record_count=record_count,
                )
                
                return {
                    "success": True,
                    "record_count": record_count,
                    "message": "Mock 广告数据同步完成",
                }
                
        except Exception as e:
            self._on_sync_error(e)
            return {"success": False, "error": str(e)}
    
    def _generate_mock_ads(
        self,
        platform: str = "",
        campaign: str = "",
        days: int = 7,
    ) -> list[dict]:
        """生成 Mock 广告数据"""
        campaigns = []
        platforms = [platform] if platform else self._platforms
        campaign_names = [campaign] if campaign else [
            "618大促", "新品上市", "日常投放",
            "品牌推广", "活动预热",
        ]
        
        for p in platforms:
            for cn in campaign_names:
                for i in range(3):  # 每个活动3个单元
                    campaign_data = self._create_mock_campaign(p, cn, i)
                    campaigns.append(campaign_data)
        
        return campaigns
    
    def _create_mock_campaign(
        self,
        platform: str,
        campaign_name: str,
        index: int,
    ) -> dict:
        """创建单个 Mock 活动数据"""
        impression = random.randint(10000, 500000)
        ctr = random.uniform(0.02, 0.12)  # CTR 2-12%
        click = int(impression * ctr)
        cvr = random.uniform(0.01, 0.08)  # CVR 1-8%
        conversion = int(click * cvr)
        cpc = random.uniform(0.5, 5.0)  # CPC 0.5-5元
        cost = round(click * cpc, 2)
        avg_order = random.uniform(80, 300)
        revenue = round(conversion * avg_order, 2)
        roi = round(revenue / max(cost, 1) * 100, 1)
        
        return {
            "platform": platform,
            "campaign_name": campaign_name,
            "adgroup_name": f"单元_{index+1}",
            "impression": impression,
            "click": click,
            "conversion": conversion,
            "cost": cost,
            "revenue": revenue,
            "ctr": round(ctr * 100, 2),
            "cvr": round(cvr * 100, 2),
            "cpc": round(cpc, 2),
            "roi": roi,
            "status": random.choice(["active", "paused"]),
        }
    
    def _format_ad_data(
        self,
        campaigns: list[dict],
        platform: str = "",
        days: int = 7,
    ) -> dict:
        """格式化真实广告数据"""
        if not campaigns:
            return self._format_mock_data([], platform, days)
        
        # 聚合计算
        total_impression = sum(c.get("impression", 0) for c in campaigns)
        total_click = sum(c.get("click", 0) for c in campaigns)
        total_conversion = sum(c.get("conversion", 0) for c in campaigns)
        total_cost = sum(c.get("cost", 0) for c in campaigns)
        total_revenue = sum(c.get("revenue", 0) for c in campaigns)
        
        avg_ctr = total_click / max(total_impression, 1) * 100
        avg_cvr = total_conversion / max(total_click, 1) * 100
        avg_cpc = total_cost / max(total_click, 1)
        avg_cpa = total_cost / max(total_conversion, 1)
        avg_roi = total_revenue / max(total_cost, 1) * 100
        
        return {
            "platform": platform or "all",
            "period_days": days,
            "total_campaigns": len(campaigns),
            "metrics": {
                "impression": total_impression,
                "click": total_click,
                "conversion": total_conversion,
                "cost": round(total_cost, 2),
                "revenue": round(total_revenue, 2),
                "ctr": round(avg_ctr, 2),
                "cvr": round(avg_cvr, 2),
                "cpc": round(avg_cpc, 2),
                "cpa": round(avg_cpa, 2),
                "roi": round(avg_roi, 1),
            },
            "campaigns": [
                {
                    "campaign_name": c.get("campaign_name", ""),
                    "adgroup": c.get("adgroup_name", ""),
                    "impression": c.get("impression", 0),
                    "click": c.get("click", 0),
                    "ctr": c.get("ctr", 0),
                    "cvr": c.get("cvr", 0),
                    "cost": c.get("cost", 0),
                    "revenue": c.get("revenue", 0),
                    "roi": c.get("roi", 0),
                    "status": c.get("status", ""),
                }
                for c in campaigns[:10]  # 最多返回10个
            ],
            "source": self.source_name,
            "fetched_at": datetime.now().isoformat(),
        }
    
    def _format_mock_data(
        self,
        campaigns: list[dict],
        platform: str = "",
        days: int = 7,
    ) -> dict:
        """格式化 Mock 数据"""
        if not campaigns:
            campaigns = self._generate_mock_ads(platform, "", days)
        
        return self._format_ad_data(campaigns, platform, days)
    
    async def get_ad_report(
        self,
        platform: str = "",
        campaign: str = "",
        days: int = 7,
    ) -> dict:
        """
        获取广告报表
        
        输出：曝光、点击、成本、转化、ROI 等完整数据
        """
        data = await self.fetch_data(platform, campaign, days)
        
        metrics = data.get("metrics", {})
        campaigns = data.get("campaigns", [])
        
        # 健康度评估
        roi = metrics.get("roi", 0)
        ctr = metrics.get("ctr", 0)
        cvr = metrics.get("cvr", 0)
        
        if roi >= 300 and ctr >= 5 and cvr >= 3:
            health_status = "excellent"
            health_score = 90
        elif roi >= 150 and ctr >= 3 and cvr >= 2:
            health_status = "good"
            health_score = 70
        elif roi >= 80:
            health_status = "normal"
            health_score = 50
        else:
            health_status = "poor"
            health_score = 30
        
        # 找出问题活动
        problem_campaigns = []
        for c in campaigns:
            if c.get("roi", 0) < 50 or c.get("cvr", 0) < 1:
                problem_campaigns.append({
                    "campaign": c["campaign_name"],
                    "roi": c.get("roi", 0),
                    "problem": "ROI过低" if c.get("roi", 0) < 50 else "转化率过低",
                })
        
        return {
            "success": True,
            "report": {
                "platform": data.get("platform", "all"),
                "period_days": days,
                "total_campaigns": data.get("total_campaigns", 0),
                "metrics": metrics,
                "health_status": {
                    "status": health_status,
                    "score": health_score,
                    "problems": problem_campaigns,
                },
                "campaigns": campaigns,
            },
            "summary": self._build_report_summary(metrics, health_status, problem_campaigns),
        }
    
    def _build_report_summary(
        self,
        metrics: dict,
        health_status: str,
        problems: list,
    ) -> str:
        """构建报表摘要"""
        status_labels = {
            "excellent": "优秀",
            "good": "良好",
            "normal": "正常",
            "poor": "较差",
        }
        
        parts = [f"广告状态：{status_labels.get(health_status, health_status)}"]
        parts.append(f"ROI {metrics.get('roi', 0)}%")
        parts.append(f"CTR {metrics.get('ctr', 0)}%")
        parts.append(f"转化率 {metrics.get('cvr', 0)}%")
        parts.append(f"花费 ¥{metrics.get('cost', 0):.0f}")
        
        if problems:
            parts.append(f"{len(problems)} 个活动存在问题")
        
        return "；".join(parts)


# 全局实例
ads_connector = AdsConnector()
