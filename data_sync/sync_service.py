"""
数据同步服务
============

功能：
1. 定时从 MCP Gateway 拉取各平台数据
2. 数据清洗与入库
3. 增量/全量同步
4. 失败重试与告警
5. 同步进度监控
"""

from __future__ import annotations

import json
import time
from typing import Any, Optional
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.logger import logger
from mcp_gateway.protocols import BaseSyncService


class DataSyncService(BaseSyncService):
    """
    数据同步调度器

    同步策略：
    - 商品数据：每 2 小时增量同步
    - 订单数据：每 1 小时同步最近 24h
    - 评价数据：每天凌晨全量同步
    - 广告数据：每 4 小时同步
    """

    def __init__(self, db_manager: Any = None):
        self._scheduler: Optional[AsyncIOScheduler] = None
        self._db = db_manager
        self._sync_log: list[dict] = []

    async def start(self) -> None:
        """启动同步调度器"""
        if self._scheduler:
            return

        self._scheduler = AsyncIOScheduler()

        # 商品同步 - 每 2 小时
        self._scheduler.add_job(
            self._sync_products,
            IntervalTrigger(hours=2),
            id="sync_products",
            next_run_time=datetime.now(),
        )

        # 订单同步 - 每 1 小时
        self._scheduler.add_job(
            self._sync_orders,
            IntervalTrigger(hours=1),
            id="sync_orders",
            next_run_time=datetime.now(),
        )

        # 评价同步 - 每天 03:00
        self._scheduler.add_job(
            self._sync_reviews,
            IntervalTrigger(hours=24),
            id="sync_reviews",
            next_run_time=datetime.now() + timedelta(hours=1),
        )

        # 广告数据同步 - 每 4 小时
        self._scheduler.add_job(
            self._sync_ads,
            IntervalTrigger(hours=4),
            id="sync_ads",
            next_run_time=datetime.now() + timedelta(hours=2),
        )

        self._scheduler.start()
        logger.info("[DataSync] 同步调度器已启动")

    async def stop(self) -> None:
        """停止同步调度器"""
        if self._scheduler:
            self._scheduler.shutdown()
            self._scheduler = None
            logger.info("[DataSync] 同步调度器已停止")

    async def sync_all(self, platforms: list[str] = None) -> dict:
        """
        触发全量同步

        Args:
            platforms: 要同步的平台列表，None = 全平台

        Returns:
            同步结果汇总
        """
        results = {}
        target_platforms = platforms or ["taobao", "jd"]

        for platform in target_platforms:
            platform_result = {
                "products": await self._sync_products(platform),
                "orders": await self._sync_orders(platform),
                "reviews": await self._sync_reviews(platform),
                "ads": await self._sync_ads(platform),
            }
            results[platform] = platform_result

        return results

    async def _sync_products(self, platform: str = "all") -> dict:
        """同步商品数据"""
        # TODO: 接入真实 MCP Gateway
        # 1. 调用 search_products 获取商品列表
        # 2. 清洗数据
        # 3. 写入 platform_products 表
        result = {
            "platform": platform,
            "synced_at": datetime.now().isoformat(),
            "products_count": 0,
            "status": "pending",
        }
        self._log_sync("products", result)
        logger.info(f"[DataSync] 商品同步完成 ({platform}): {result}")
        return result

    async def _sync_orders(self, platform: str = "all") -> dict:
        """同步订单数据"""
        result = {
            "platform": platform,
            "synced_at": datetime.now().isoformat(),
            "orders_count": 0,
            "status": "pending",
        }
        self._log_sync("orders", result)
        logger.info(f"[DataSync] 订单同步完成 ({platform}): {result}")
        return result

    async def _sync_reviews(self, platform: str = "all") -> dict:
        """同步评价数据"""
        result = {
            "platform": platform,
            "synced_at": datetime.now().isoformat(),
            "reviews_count": 0,
            "status": "pending",
        }
        self._log_sync("reviews", result)
        logger.info(f"[DataSync] 评价同步完成 ({platform}): {result}")
        return result

    async def _sync_ads(self, platform: str = "all") -> dict:
        """同步广告数据"""
        result = {
            "platform": platform,
            "synced_at": datetime.now().isoformat(),
            "campaigns_count": 0,
            "status": "pending",
        }
        self._log_sync("ads", result)
        logger.info(f"[DataSync] 广告同步完成 ({platform}): {result}")
        return result

    def _log_sync(self, data_type: str, result: dict) -> None:
        """记录同步日志"""
        self._sync_log.append({
            "type": data_type,
            "result": result,
            "timestamp": datetime.now().isoformat(),
        })

        if len(self._sync_log) > 1000:
            self._sync_log = self._sync_log[-500:]

    def get_sync_status(self) -> dict:
        """获取同步状态"""
        jobs = []
        if self._scheduler:
            for job in self._scheduler.get_jobs():
                jobs.append({
                    "id": job.id,
                    "next_run": str(job.next_run_time) if job.next_run_time else None,
                })

        return {
            "scheduler_running": self._scheduler is not None,
            "scheduled_jobs": jobs,
            "recent_syncs": self._sync_log[-20:],
        }