"""
Dashboard 数据模型
管理 Agent 执行日志、日报、告警、策略任务等数据

表结构:
- agent_execution_logs: Agent 执行日志
- daily_reports: 每日运营日报
- alert_rules: 监控规则配置
- alert_events: 触发的告警事件
- strategy_tasks: AI 建议的策略任务
"""

import sqlite3
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from knowledge.config import DB_PATH
from app.logger import logger


class DashboardDatabase:
    """Dashboard 数据管理"""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._ensure_db_path()
        self._init_tables()

    def _ensure_db_path(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()

            # Agent 执行日志表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_execution_logs (
                    id TEXT PRIMARY KEY,
                    agent_name TEXT NOT NULL,
                    task TEXT,
                    status TEXT DEFAULT 'success',
                    duration_ms INTEGER DEFAULT 0,
                    input_summary TEXT,
                    output_summary TEXT,
                    result_data TEXT,
                    error_message TEXT,
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_exec_logs_agent
                ON agent_execution_logs(agent_name)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_exec_logs_time
                ON agent_execution_logs(created_time DESC)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_exec_logs_status
                ON agent_execution_logs(status)
            """)

            # 每日运营日报表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_reports (
                    id TEXT PRIMARY KEY,
                    report_date TEXT NOT NULL,
                    sales_data TEXT,
                    ad_data TEXT,
                    user_data TEXT,
                    competitor_data TEXT,
                    insight_data TEXT,
                    content TEXT,
                    content_type TEXT DEFAULT 'markdown',
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_reports_date
                ON daily_reports(report_date DESC)
            """)

            # 告警规则表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alert_rules (
                    id TEXT PRIMARY KEY,
                    rule_name TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    condition TEXT NOT NULL,
                    threshold REAL DEFAULT 0,
                    level TEXT DEFAULT 'warning',
                    enabled INTEGER DEFAULT 1,
                    description TEXT,
                    created_time TEXT,
                    updated_time TEXT
                )
            """)

            # 告警事件表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alert_events (
                    id TEXT PRIMARY KEY,
                    rule_id TEXT NOT NULL,
                    alert_level TEXT DEFAULT 'warning',
                    metric_type TEXT NOT NULL,
                    metric_value REAL DEFAULT 0,
                    threshold REAL DEFAULT 0,
                    message TEXT,
                    resolved INTEGER DEFAULT 0,
                    resolved_time TEXT,
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_alert_events_time
                ON alert_events(created_time DESC)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_alert_events_resolved
                ON alert_events(resolved)
            """)

            # 策略任务表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS strategy_tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    priority TEXT DEFAULT 'medium',
                    status TEXT DEFAULT 'pending',
                    agent_name TEXT,
                    source_insight TEXT,
                    action_steps TEXT,
                    created_time TEXT,
                    updated_time TEXT,
                    completed_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_status
                ON strategy_tasks(status)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_priority
                ON strategy_tasks(priority)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_created
                ON strategy_tasks(created_time DESC)
            """)

            # 指标快照明细表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS metric_snapshots (
                    id TEXT PRIMARY KEY,
                    snapshot_date TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL DEFAULT 0,
                    previous_value REAL DEFAULT 0,
                    change_percent REAL DEFAULT 0,
                    metadata TEXT,
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_snapshots_date
                ON metric_snapshots(snapshot_date DESC)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_snapshots_type
                ON metric_snapshots(metric_type)
            """)

            conn.commit()
            logger.info("[DashboardDB] 数据表初始化完成")
        finally:
            conn.close()

    # ==================== Agent 执行日志 ====================

    def add_execution_log(
        self,
        agent_name: str,
        task: str = "",
        status: str = "success",
        duration_ms: int = 0,
        input_summary: str = "",
        output_summary: str = "",
        result_data: dict | None = None,
        error_message: str = "",
    ) -> str:
        log_id = f"log_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO agent_execution_logs
                (id, agent_name, task, status, duration_ms, input_summary,
                 output_summary, result_data, error_message, created_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                log_id, agent_name, task, status, duration_ms,
                input_summary, output_summary,
                json.dumps(result_data, ensure_ascii=False) if result_data else None,
                error_message, now,
            ))
            conn.commit()
            return log_id
        finally:
            conn.close()

    def get_execution_logs(
        self,
        agent_name: str = "",
        status: str = "",
        limit: int = 50,
        hours: int = 0,
    ) -> list[dict]:
        conn = self._get_connection()
        try:
            query = "SELECT * FROM agent_execution_logs WHERE 1=1"
            params = []

            if agent_name:
                query += " AND agent_name = ?"
                params.append(agent_name)

            if status:
                query += " AND status = ?"
                params.append(status)

            if hours > 0:
                since = (datetime.now() - timedelta(hours=hours)).isoformat()
                query += " AND created_time >= ?"
                params.append(since)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()

            return [
                {
                    "id": row["id"],
                    "agent_name": row["agent_name"],
                    "task": row["task"],
                    "status": row["status"],
                    "duration_ms": row["duration_ms"],
                    "input_summary": row["input_summary"],
                    "output_summary": row["output_summary"],
                    "result_data": json.loads(row["result_data"]) if row["result_data"] else None,
                    "error_message": row["error_message"],
                    "created_time": row["created_time"],
                }
                for row in rows
            ]
        finally:
            conn.close()

    def get_execution_stats(self, hours: int = 24) -> dict:
        conn = self._get_connection()
        try:
            since = (datetime.now() - timedelta(hours=hours)).isoformat()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT agent_name, status, COUNT(*) as count
                FROM agent_execution_logs
                WHERE created_time >= ?
                GROUP BY agent_name, status
            """, (since,))
            rows = cursor.fetchall()

            by_agent = {}
            for row in rows:
                agent = row["agent_name"]
                if agent not in by_agent:
                    by_agent[agent] = {"success": 0, "failed": 0}
                if row["status"] in by_agent[agent]:
                    by_agent[agent][row["status"]] = row["count"]

            cursor.execute("""
                SELECT COUNT(*) as total,
                       AVG(duration_ms) as avg_duration,
                       SUM(CASE WHEN status='success' THEN 1 ELSE 0 END) as success_count,
                       SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END) as failed_count
                FROM agent_execution_logs
                WHERE created_time >= ?
            """, (since,))
            row = cursor.fetchone()

            return {
                "period_hours": hours,
                "total_executions": row["total"] or 0,
                "avg_duration_ms": row["avg_duration"] or 0,
                "success_count": row["success_count"] or 0,
                "failed_count": row["failed_count"] or 0,
                "success_rate": (
                    round(row["success_count"] / row["total"] * 100, 1)
                    if row["total"] > 0 else 0
                ),
                "by_agent": by_agent,
            }
        finally:
            conn.close()

    # ==================== 每日运营日报 ====================

    def save_daily_report(
        self,
        report_date: str,
        sales_data: dict | None = None,
        ad_data: dict | None = None,
        user_data: dict | None = None,
        competitor_data: dict | None = None,
        insight_data: list | None = None,
        content: str = "",
        content_type: str = "markdown",
    ) -> str:
        report_id = f"report_{report_date}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO daily_reports
                (id, report_date, sales_data, ad_data, user_data, competitor_data,
                 insight_data, content, content_type, created_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report_id, report_date,
                json.dumps(sales_data, ensure_ascii=False) if sales_data else None,
                json.dumps(ad_data, ensure_ascii=False) if ad_data else None,
                json.dumps(user_data, ensure_ascii=False) if user_data else None,
                json.dumps(competitor_data, ensure_ascii=False) if competitor_data else None,
                json.dumps(insight_data, ensure_ascii=False) if insight_data else None,
                content, content_type, now,
            ))
            conn.commit()
            return report_id
        finally:
            conn.close()

    def get_daily_report(self, report_date: str = "") -> dict | None:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()

            if report_date:
                cursor.execute(
                    "SELECT * FROM daily_reports WHERE report_date = ?",
                    (report_date,),
                )
            else:
                cursor.execute(
                    "SELECT * FROM daily_reports ORDER BY report_date DESC LIMIT 1"
                )

            row = cursor.fetchone()
            if not row:
                return None

            return {
                "id": row["id"],
                "report_date": row["report_date"],
                "sales_data": json.loads(row["sales_data"]) if row["sales_data"] else None,
                "ad_data": json.loads(row["ad_data"]) if row["ad_data"] else None,
                "user_data": json.loads(row["user_data"]) if row["user_data"] else None,
                "competitor_data": json.loads(row["competitor_data"]) if row["competitor_data"] else None,
                "insight_data": json.loads(row["insight_data"]) if row["insight_data"] else None,
                "content": row["content"],
                "content_type": row["content_type"],
                "created_time": row["created_time"],
            }
        finally:
            conn.close()

    # ==================== 告警规则 ====================

    def add_alert_rule(
        self,
        rule_name: str,
        metric_type: str,
        condition: str,
        threshold: float,
        level: str = "warning",
        description: str = "",
    ) -> str:
        rule_id = f"rule_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO alert_rules
                (id, rule_name, metric_type, condition, threshold, level,
                 enabled, description, created_time, updated_time)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
            """, (
                rule_id, rule_name, metric_type, condition, threshold,
                level, description, now, now,
            ))
            conn.commit()
            return rule_id
        finally:
            conn.close()

    def get_alert_rules(self, enabled_only: bool = True) -> list[dict]:
        conn = self._get_connection()
        try:
            query = "SELECT * FROM alert_rules"
            params = []
            if enabled_only:
                query += " WHERE enabled = 1"
            query += " ORDER BY level DESC, created_time DESC"

            cursor = conn.cursor()
            cursor.execute(query, params)
            return [
                {
                    "id": row["id"],
                    "rule_name": row["rule_name"],
                    "metric_type": row["metric_type"],
                    "condition": row["condition"],
                    "threshold": row["threshold"],
                    "level": row["level"],
                    "enabled": bool(row["enabled"]),
                    "description": row["description"],
                    "created_time": row["created_time"],
                }
                for row in cursor.fetchall()
            ]
        finally:
            conn.close()

    def update_alert_rule(self, rule_id: str, enabled: bool) -> bool:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE alert_rules SET enabled = ?, updated_time = ? WHERE id = ?",
                (1 if enabled else 0, datetime.now().isoformat(), rule_id),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # ==================== 告警事件 ====================

    def add_alert_event(
        self,
        rule_id: str,
        alert_level: str,
        metric_type: str,
        metric_value: float,
        threshold: float,
        message: str,
    ) -> str:
        event_id = f"alert_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO alert_events
                (id, rule_id, alert_level, metric_type, metric_value, threshold,
                 message, created_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event_id, rule_id, alert_level, metric_type,
                metric_value, threshold, message, now,
            ))
            conn.commit()
            return event_id
        finally:
            conn.close()

    def get_alert_events(
        self,
        unresolved_only: bool = False,
        alert_level: str = "",
        limit: int = 20,
    ) -> list[dict]:
        conn = self._get_connection()
        try:
            query = "SELECT * FROM alert_events WHERE 1=1"
            params = []

            if unresolved_only:
                query += " AND resolved = 0"

            if alert_level:
                query += " AND alert_level = ?"
                params.append(alert_level)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            cursor = conn.cursor()
            cursor.execute(query, params)
            return [
                {
                    "id": row["id"],
                    "rule_id": row["rule_id"],
                    "alert_level": row["alert_level"],
                    "metric_type": row["metric_type"],
                    "metric_value": row["metric_value"],
                    "threshold": row["threshold"],
                    "message": row["message"],
                    "resolved": bool(row["resolved"]),
                    "resolved_time": row["resolved_time"],
                    "created_time": row["created_time"],
                }
                for row in cursor.fetchall()
            ]
        finally:
            conn.close()

    def resolve_alert_event(self, event_id: str) -> bool:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE alert_events SET resolved = 1, resolved_time = ? WHERE id = ?",
                (datetime.now().isoformat(), event_id),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # ==================== 策略任务 ====================

    def add_strategy_task(
        self,
        title: str,
        description: str = "",
        priority: str = "medium",
        agent_name: str = "",
        source_insight: str = "",
        action_steps: list | None = None,
    ) -> str:
        task_id = f"task_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO strategy_tasks
                (id, title, description, priority, status, agent_name,
                 source_insight, action_steps, created_time, updated_time)
                VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?)
            """, (
                task_id, title, description, priority,
                agent_name, source_insight,
                json.dumps(action_steps, ensure_ascii=False) if action_steps else None,
                now, now,
            ))
            conn.commit()
            return task_id
        finally:
            conn.close()

    def get_strategy_tasks(
        self,
        status: str = "",
        priority: str = "",
        limit: int = 50,
    ) -> list[dict]:
        conn = self._get_connection()
        try:
            query = "SELECT * FROM strategy_tasks WHERE 1=1"
            params = []

            if status:
                query += " AND status = ?"
                params.append(status)

            if priority:
                query += " AND priority = ?"
                params.append(priority)

            query += " ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 END, created_time DESC LIMIT ?"
            params.append(limit)

            cursor = conn.cursor()
            cursor.execute(query, params)
            return [
                {
                    "id": row["id"],
                    "title": row["title"],
                    "description": row["description"],
                    "priority": row["priority"],
                    "status": row["status"],
                    "agent_name": row["agent_name"],
                    "source_insight": row["source_insight"],
                    "action_steps": json.loads(row["action_steps"]) if row["action_steps"] else [],
                    "created_time": row["created_time"],
                    "updated_time": row["updated_time"],
                    "completed_time": row["completed_time"],
                }
                for row in cursor.fetchall()
            ]
        finally:
            conn.close()

    def update_task_status(
        self,
        task_id: str,
        status: str,
    ) -> bool:
        now = datetime.now().isoformat()
        completed_time = now if status == "completed" else None

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE strategy_tasks
                SET status = ?, updated_time = ?, completed_time = ?
                WHERE id = ?
            """, (status, now, completed_time, task_id))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # ==================== 指标快照 ====================

    def add_metric_snapshot(
        self,
        snapshot_date: str,
        metric_type: str,
        metric_name: str,
        metric_value: float,
        previous_value: float = 0,
        metadata: dict | None = None,
        data_source: str = "seed",
    ) -> str:
        snap_id = f"snap_{uuid.uuid4().hex[:12]}"
        change_pct = (
            round((metric_value - previous_value) / previous_value * 100, 2)
            if previous_value != 0 else 0
        )
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO metric_snapshots
                (id, snapshot_date, metric_type, metric_name, metric_value,
                 previous_value, change_percent, metadata, created_time, data_source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                snap_id, snapshot_date, metric_type, metric_name,
                metric_value, previous_value, change_pct,
                json.dumps(metadata, ensure_ascii=False) if metadata else None,
                now,
                data_source,
            ))
            conn.commit()
            return snap_id
        finally:
            conn.close()

    def get_metric_snapshots(
        self,
        metric_type: str = "",
        metric_name: str = "",
        days: int = 7,
    ) -> list[dict]:
        conn = self._get_connection()
        try:
            query = "SELECT * FROM metric_snapshots WHERE 1=1"
            params = []

            if metric_type:
                query += " AND metric_type = ?"
                params.append(metric_type)

            if metric_name:
                query += " AND metric_name = ?"
                params.append(metric_name)

            since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            query += " AND snapshot_date >= ?"
            params.append(since)

            query += " ORDER BY snapshot_date DESC"

            cursor = conn.cursor()
            cursor.execute(query, params)
            return [
                {
                    "id": row["id"],
                    "snapshot_date": row["snapshot_date"],
                    "metric_type": row["metric_type"],
                    "metric_name": row["metric_name"],
                    "metric_value": row["metric_value"],
                    "previous_value": row["previous_value"],
                    "change_percent": row["change_percent"],
                    "metadata": json.loads(row["metadata"]) if row["metadata"] else None,
                }
                for row in cursor.fetchall()
            ]
        finally:
            conn.close()

    def get_latest_metrics(self, metric_type: str = "") -> list[dict]:
        conn = self._get_connection()
        try:
            query = """
                SELECT * FROM metric_snapshots
                WHERE id IN (
                    SELECT id FROM metric_snapshots m1
                    WHERE snapshot_date = (
                        SELECT MAX(snapshot_date) FROM metric_snapshots m2
                        WHERE m2.metric_type = m1.metric_type
                        AND m2.metric_name = m1.metric_name
                    )
                )
            """
            params = []

            if metric_type:
                query += " AND metric_type = ?"
                params.append(metric_type)

            query += " ORDER BY metric_type, metric_name"

            cursor = conn.cursor()
            cursor.execute(query, params)
            return [
                {
                    "id": row["id"],
                    "snapshot_date": row["snapshot_date"],
                    "metric_type": row["metric_type"],
                    "metric_name": row["metric_name"],
                    "metric_value": row["metric_value"],
                    "previous_value": row["previous_value"],
                    "change_percent": row["change_percent"],
                }
                for row in cursor.fetchall()
            ]
        finally:
            conn.close()

    # ==================== 初始化默认规则 ====================

    def init_default_alert_rules(self):
        """初始化默认告警规则"""
        existing = self.get_alert_rules(enabled_only=False)
        if existing:
            logger.info("[DashboardDB] 告警规则已存在，跳过初始化")
            return

        default_rules = [
            ("GMV下降预警", "sales", "decrease_pct", 15.0, "warning", "GMV日环比下降超过15%"),
            ("GMV严重下降", "sales", "decrease_pct", 30.0, "critical", "GMV日环比下降超过30%"),
            ("ROI过低预警", "advertising", "less_than", 1.0, "warning", "ROI低于1.0，广告投入亏损"),
            ("ROI严重过低", "advertising", "less_than", 0.5, "critical", "ROI低于0.5，需立即优化"),
            ("CTR下降预警", "advertising", "decrease_pct", 20.0, "warning", "CTR日环比下降超过20%"),
            ("CVR下降预警", "advertising", "decrease_pct", 20.0, "warning", "CVR日环比下降超过20%"),
            ("广告花费超标", "advertising", "greater_than", 50000.0, "warning", "单日广告花费超过5万"),
            ("转化率下降", "sales", "decrease_pct", 25.0, "warning", "转化率日环比下降超过25%"),
            ("客单价下降", "sales", "decrease_pct", 10.0, "warning", "客单价日环比下降超过10%"),
            ("竞品大幅降价", "competitor", "decrease_pct", 10.0, "warning", "竞品价格下降超过10%"),
        ]

        for rule_name, metric_type, condition, threshold, level, description in default_rules:
            self.add_alert_rule(
                rule_name=rule_name,
                metric_type=metric_type,
                condition=condition,
                threshold=threshold,
                level=level,
                description=description,
            )

        logger.info(f"[DashboardDB] 初始化 {len(default_rules)} 条默认告警规则")

    def clear_all_data(self):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM agent_execution_logs")
            cursor.execute("DELETE FROM daily_reports")
            cursor.execute("DELETE FROM alert_events")
            cursor.execute("DELETE FROM strategy_tasks")
            cursor.execute("DELETE FROM metric_snapshots")
            conn.commit()
            logger.info("[DashboardDB] 数据已清除")
        finally:
            conn.close()


# 全局实例
dashboard_db = DashboardDatabase()