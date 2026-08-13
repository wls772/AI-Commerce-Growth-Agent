"""
数据同步调度器
使用 APScheduler 实现定时数据同步任务

功能：
1. 定时同步商品数据
2. 定时同步竞品数据
3. 定时同步评论数据
4. 定时同步广告数据
5. 支持手动触发同步
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import logging
from datetime import datetime
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from mcp.database import MCPDatabase
from mcp.connectors.ecommerce_connector import ecommerce_connector
from mcp.connectors.competitor_connector import competitor_connector
from mcp.connectors.review_connector import review_connector
from mcp.connectors.ads_connector import ads_connector
from app.logger import logger


class DataSyncScheduler:
    """
    数据同步调度器
    
    定时任务：
    - 每天凌晨 2:00 同步商品数据
    - 每天凌晨 2:30 同步竞品数据
    - 每天凌晨 3:00 同步评论数据
    - 每天凌晨 3:30 同步广告数据
    - 每 6 小时检查一次数据状态
    """
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.db = MCPDatabase()
        self._sync_results: list[dict] = []
        self._setup_jobs()
    
    def _setup_jobs(self):
        """配置定时任务"""
        # 每天凌晨 2:00 同步商品数据
        self.scheduler.add_job(
            self._sync_ecommerce,
            CronTrigger(hour=2, minute=0),
            id="sync_ecommerce",
            name="商品数据同步",
            replace_existing=True,
        )
        
        # 每天凌晨 2:30 同步竞品数据
        self.scheduler.add_job(
            self._sync_competitor,
            CronTrigger(hour=2, minute=30),
            id="sync_competitor",
            name="竞品数据同步",
            replace_existing=True,
        )
        
        # 每天凌晨 3:00 同步评论数据
        self.scheduler.add_job(
            self._sync_reviews,
            CronTrigger(hour=3, minute=0),
            id="sync_reviews",
            name="评论数据同步",
            replace_existing=True,
        )
        
        # 每天凌晨 3:30 同步广告数据
        self.scheduler.add_job(
            self._sync_ads,
            CronTrigger(hour=3, minute=30),
            id="sync_ads",
            name="广告数据同步",
            replace_existing=True,
        )
        
        # 每 6 小时检查数据状态
        self.scheduler.add_job(
            self._check_data_status,
            IntervalTrigger(hours=6),
            id="check_status",
            name="数据状态检查",
            replace_existing=True,
        )
        
        logger.info("[DataSyncScheduler] 定时任务配置完成")
    
    def _run_async(self, coro_func):
        """在同步上下文中运行异步函数（支持已有事件循环）"""
        def run_in_thread():
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(coro_func())
            finally:
                loop.close()
        
        try:
            loop = asyncio.get_running_loop()
            # 已有事件循环（如 FastAPI），在线程中执行
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(run_in_thread)
                return future.result()
        except RuntimeError:
            # 没有事件循环
            return run_in_thread()
    
    async def _sync_ecommerce(self) -> dict:
        """同步商品数据"""
        logger.info("[DataSyncScheduler] 开始同步商品数据...")
        result = await ecommerce_connector.sync_data()
        self._record_sync_result("ecommerce", result)
        return result
    
    async def _sync_competitor(self) -> dict:
        """同步竞品数据"""
        logger.info("[DataSyncScheduler] 开始同步竞品数据...")
        result = await competitor_connector.sync_data()
        self._record_sync_result("competitor", result)
        return result
    
    async def _sync_reviews(self) -> dict:
        """同步评论数据"""
        logger.info("[DataSyncScheduler] 开始同步评论数据...")
        result = await review_connector.sync_data()
        self._record_sync_result("reviews", result)
        return result
    
    async def _sync_ads(self) -> dict:
        """同步广告数据"""
        logger.info("[DataSyncScheduler] 开始同步广告数据...")
        result = await ads_connector.sync_data()
        self._record_sync_result("ads", result)
        return result
    
    async def _check_data_status(self) -> dict:
        """检查数据状态"""
        logger.info("[DataSyncScheduler] 检查数据状态...")
        
        summary = self.db.get_data_summary()
        
        status = {
            "timestamp": datetime.now().isoformat(),
            "products": summary.get("products", 0),
            "reviews": summary.get("reviews", 0),
            "competitors": summary.get("competitors", 0),
            "last_sync": summary.get("last_sync"),
        }
        
        self._record_sync_result("status_check", status)
        return status
    
    def _record_sync_result(self, source: str, result: dict):
        """记录同步结果"""
        record = {
            "timestamp": datetime.now().isoformat(),
            "source": source,
            "success": result.get("success", False),
            "message": result.get("message", str(result)),
        }
        
        self._sync_results.append(record)
        
        # 保持最近 100 条记录
        if len(self._sync_results) > 100:
            self._sync_results = self._sync_results[-50:]
        
        # 记录到数据库
        self.db.add_sync_log(
            source=source,
            status="success" if result.get("success") else "failed",
            message=result.get("message", ""),
            record_count=result.get("record_count", 0),
        )
    
    def start(self):
        """启动调度器"""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("[DataSyncScheduler] 调度器已启动")
    
    def stop(self):
        """停止调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("[DataSyncScheduler] 调度器已停止")
    
    def get_status(self) -> dict:
        """获取调度器状态"""
        jobs = []
        for job in self.scheduler.get_jobs():
            next_time = getattr(job, 'next_run_time', None) or getattr(job, 'next_fire_time', None)
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run_time": str(next_time) if next_time else None,
                "trigger": str(job.trigger),
            })
        
        return {
            "running": self.scheduler.running,
            "jobs": jobs,
            "recent_syncs": self._sync_results[-10:],
        }
    
    def trigger_sync(self, source: str) -> dict:
        """
        手动触发同步
        
        Args:
            source: 数据源 (ecommerce/competitor/reviews/ads)
            
        Returns:
            同步结果
        """
        sync_map = {
            "ecommerce": self._sync_ecommerce,
            "competitor": self._sync_competitor,
            "reviews": self._sync_reviews,
            "ads": self._sync_ads,
        }
        
        if source not in sync_map:
            return {
                "success": False,
                "error": f"未知的数据源: {source}",
                "available_sources": list(sync_map.keys()),
            }
        
        logger.info(f"[DataSyncScheduler] 手动触发同步: {source}")
        
        # 执行同步
        result = self._run_async(sync_map[source])
        
        return {
            "success": result.get("success", False),
            "source": source,
            "message": result.get("message", ""),
        }
    
    def trigger_all_sync(self) -> dict:
        """手动触发所有同步"""
        logger.info("[DataSyncScheduler] 触发全量同步...")
        
        results = {}
        sources = ["ecommerce", "competitor", "reviews", "ads"]
        
        for source in sources:
            result = self.trigger_sync(source)
            results[source] = result
        
        return {
            "success": all(r.get("success", False) for r in results.values()),
            "results": results,
        }
    
    def get_sync_history(self, limit: int = 20) -> list[dict]:
        """获取同步历史"""
        return self._sync_results[-limit:]
    
    def get_sync_logs(self, source: str = "", limit: int = 20) -> list[dict]:
        """从数据库获取同步日志"""
        return self.db.get_sync_logs(source=source, limit=limit)


# 全局实例
sync_scheduler = DataSyncScheduler()


# ==================== 便捷函数 ====================

def start_scheduler():
    """启动调度器"""
    sync_scheduler.start()
    return sync_scheduler.get_status()


def stop_scheduler():
    """停止调度器"""
    sync_scheduler.stop()


def trigger_source_sync(source: str) -> dict:
    """触发指定数据源同步"""
    return sync_scheduler.trigger_sync(source)


def trigger_all_sync() -> dict:
    """触发全量同步"""
    return sync_scheduler.trigger_all_sync()


def get_scheduler_status() -> dict:
    """获取调度器状态"""
    return sync_scheduler.get_status()
