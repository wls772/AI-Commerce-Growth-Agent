"""
Growth Models - 自主增长系统数据模型

表结构:
- growth_plans: 增长计划
- agent_tasks: Agent执行任务
- experiments: 增长实验
- strategy_memory: 策略记忆
- approvals: 审批记录
"""

import sqlite3
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from knowledge.config import DB_PATH
from app.logger import logger


class GrowthDatabase:
    """增长系统数据管理"""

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

            # 增长计划表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS growth_plans (
                    id TEXT PRIMARY KEY,
                    goal TEXT NOT NULL,
                    reason TEXT,
                    trigger_source TEXT,
                    insight_id TEXT,
                    alert_id TEXT,
                    tasks TEXT DEFAULT '[]',
                    status TEXT DEFAULT 'pending',
                    progress REAL DEFAULT 0.0,
                    approval_required INTEGER DEFAULT 0,
                    approved_time TEXT,
                    completed_time TEXT,
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_plans_status
                ON growth_plans(status)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_plans_created
                ON growth_plans(created_time DESC)
            """)

            # Agent任务表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_tasks (
                    id TEXT PRIMARY KEY,
                    plan_id TEXT,
                    task_name TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    task_type TEXT,
                    priority TEXT DEFAULT 'medium',
                    status TEXT DEFAULT 'pending',
                    approval_required INTEGER DEFAULT 0,
                    approved_by TEXT,
                    input_data TEXT DEFAULT '{}',
                    output_data TEXT DEFAULT '{}',
                    result_summary TEXT,
                    error_message TEXT,
                    created_time TEXT,
                    started_time TEXT,
                    completed_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_plan
                ON agent_tasks(plan_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_status
                ON agent_tasks(status)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_agent
                ON agent_tasks(agent_name)
            """)

            # 增长实验表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS experiments (
                    id TEXT PRIMARY KEY,
                    experiment_name TEXT NOT NULL,
                    hypothesis TEXT,
                    strategy TEXT,
                    metrics TEXT DEFAULT '[]',
                    variant_a TEXT DEFAULT '{}',
                    variant_b TEXT DEFAULT '{}',
                    result TEXT DEFAULT '{}',
                    status TEXT DEFAULT 'draft',
                    winner TEXT,
                    confidence REAL DEFAULT 0.0,
                    created_time TEXT,
                    start_time TEXT,
                    end_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_experiments_status
                ON experiments(status)
            """)

            # 策略记忆表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS strategy_memory (
                    id TEXT PRIMARY KEY,
                    strategy_type TEXT NOT NULL,
                    strategy_name TEXT,
                    strategy TEXT DEFAULT '{}',
                    result TEXT DEFAULT '{}',
                    outcome TEXT DEFAULT 'success',
                    score REAL DEFAULT 0.0,
                    lessons TEXT DEFAULT '[]',
                    tags TEXT DEFAULT '[]',
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_strategy_type
                ON strategy_memory(strategy_type)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_strategy_outcome
                ON strategy_memory(outcome)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_strategy_score
                ON strategy_memory(score DESC)
            """)

            # 审批记录表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    task_name TEXT,
                    approver TEXT,
                    decision TEXT DEFAULT 'pending',
                    comment TEXT,
                    risk_level TEXT DEFAULT 'medium',
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_approvals_task
                ON approvals(task_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_approvals_decision
                ON approvals(decision)
            """)

            conn.commit()
            logger.info("[GrowthDB] 增长系统数据表初始化完成")

        except Exception as e:
            logger.error(f"[GrowthDB] 初始化数据表失败: {e}")
            raise
        finally:
            conn.close()

    # ==================== 增长计划 CRUD ====================

    def add_plan(
        self,
        goal: str,
        reason: str = "",
        trigger_source: str = "manual",
        insight_id: str = "",
        alert_id: str = "",
        tasks: list = None,
        approval_required: bool = False,
    ) -> str:
        """添加增长计划"""
        plan_id = f"plan_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO growth_plans
                   (id, goal, reason, trigger_source, insight_id, alert_id,
                    tasks, status, progress, approval_required, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', 0.0, ?, ?)""",
                (plan_id, goal, reason, trigger_source, insight_id, alert_id,
                 json.dumps(tasks or [], ensure_ascii=False),
                 1 if approval_required else 0, now)
            )
            conn.commit()
            logger.info(f"[GrowthDB] 增长计划已创建: {plan_id}, 目标: {goal}")
            return plan_id
        finally:
            conn.close()

    def get_plan(self, plan_id: str) -> Optional[dict]:
        """获取增长计划"""
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM growth_plans WHERE id = ?", (plan_id,)
            ).fetchone()
            if row:
                return self._row_to_plan(row)
            return None
        finally:
            conn.close()

    def list_plans(
        self,
        status: str = "",
        limit: int = 20,
    ) -> list[dict]:
        """列出增长计划"""
        conn = self._get_connection()
        try:
            sql = "SELECT * FROM growth_plans"
            params = []
            if status:
                sql += " WHERE status = ?"
                params.append(status)
            sql += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_plan(row) for row in rows]
        finally:
            conn.close()

    def update_plan_status(
        self,
        plan_id: str,
        status: str,
        progress: float = None,
    ) -> bool:
        """更新计划状态"""
        conn = self._get_connection()
        try:
            updates = ["status = ?"]
            params = [status, plan_id]

            if progress is not None:
                updates.append("progress = ?")
                params.insert(1, progress)

            if status == "approved":
                updates.append("approved_time = ?")
                params.insert(-1, datetime.now().isoformat())

            if status == "completed":
                updates.append("completed_time = ?")
                params.insert(-1, datetime.now().isoformat())

            conn.execute(
                f"UPDATE growth_plans SET {', '.join(updates)} WHERE id = ?",
                params
            )
            conn.commit()
            return True
        finally:
            conn.close()

    def _row_to_plan(self, row: sqlite3.Row) -> dict:
        """转换数据库行为计划字典"""
        return {
            "id": row["id"],
            "goal": row["goal"],
            "reason": row["reason"],
            "trigger_source": row["trigger_source"],
            "insight_id": row["insight_id"],
            "alert_id": row["alert_id"],
            "tasks": json.loads(row["tasks"] or "[]"),
            "status": row["status"],
            "progress": row["progress"],
            "approval_required": bool(row["approval_required"]),
            "approved_time": row["approved_time"],
            "completed_time": row["completed_time"],
            "created_time": row["created_time"],
        }

    # ==================== Agent任务 CRUD ====================

    def add_task(
        self,
        plan_id: str = "",
        task_name: str = "",
        agent_name: str = "",
        task_type: str = "",
        priority: str = "medium",
        approval_required: bool = False,
        input_data: dict = None,
    ) -> str:
        """添加Agent任务"""
        task_id = f"task_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO agent_tasks
                   (id, plan_id, task_name, agent_name, task_type,
                    priority, status, approval_required, input_data, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)""",
                (task_id, plan_id, task_name, agent_name, task_type,
                 priority, 1 if approval_required else 0,
                 json.dumps(input_data or {}, ensure_ascii=False), now)
            )
            conn.commit()
            logger.info(f"[GrowthDB] Agent任务已创建: {task_id}, Agent: {agent_name}")
            return task_id
        finally:
            conn.close()

    def get_task(self, task_id: str) -> Optional[dict]:
        """获取任务"""
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM agent_tasks WHERE id = ?", (task_id,)
            ).fetchone()
            if row:
                return self._row_to_task(row)
            return None
        finally:
            conn.close()

    def list_tasks(
        self,
        plan_id: str = "",
        status: str = "",
        agent_name: str = "",
        limit: int = 50,
    ) -> list[dict]:
        """列出任务"""
        conn = self._get_connection()
        try:
            conditions = []
            params = []

            if plan_id:
                conditions.append("plan_id = ?")
                params.append(plan_id)
            if status:
                conditions.append("status = ?")
                params.append(status)
            if agent_name:
                conditions.append("agent_name = ?")
                params.append(agent_name)

            sql = "SELECT * FROM agent_tasks"
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            sql += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_task(row) for row in rows]
        finally:
            conn.close()

    def update_task(
        self,
        task_id: str,
        status: str = "",
        output_data: dict = None,
        result_summary: str = "",
        error_message: str = "",
        approved_by: str = "",
    ) -> bool:
        """更新任务"""
        conn = self._get_connection()
        try:
            updates = []
            params = []

            if status:
                updates.append("status = ?")
                params.append(status)
                if status == "running":
                    updates.append("started_time = ?")
                    params.append(datetime.now().isoformat())
                elif status in ("completed", "failed"):
                    updates.append("completed_time = ?")
                    params.append(datetime.now().isoformat())

            if output_data is not None:
                updates.append("output_data = ?")
                params.append(json.dumps(output_data, ensure_ascii=False))

            if result_summary:
                updates.append("result_summary = ?")
                params.append(result_summary)

            if error_message:
                updates.append("error_message = ?")
                params.append(error_message)

            if approved_by:
                updates.append("approved_by = ?")
                params.append(approved_by)

            if not updates:
                return False

            params.append(task_id)
            conn.execute(
                f"UPDATE agent_tasks SET {', '.join(updates)} WHERE id = ?",
                params
            )
            conn.commit()
            return True
        finally:
            conn.close()

    def _row_to_task(self, row: sqlite3.Row) -> dict:
        """转换数据库行为任务字典"""
        return {
            "id": row["id"],
            "plan_id": row["plan_id"],
            "task_name": row["task_name"],
            "agent_name": row["agent_name"],
            "task_type": row["task_type"],
            "priority": row["priority"],
            "status": row["status"],
            "approval_required": bool(row["approval_required"]),
            "approved_by": row["approved_by"],
            "input_data": json.loads(row["input_data"] or "{}"),
            "output_data": json.loads(row["output_data"] or "{}"),
            "result_summary": row["result_summary"],
            "error_message": row["error_message"],
            "created_time": row["created_time"],
            "started_time": row["started_time"],
            "completed_time": row["completed_time"],
        }

    # ==================== 策略记忆 CRUD ====================

    def add_strategy_memory(
        self,
        strategy_type: str,
        strategy_name: str = "",
        strategy: dict = None,
        result: dict = None,
        outcome: str = "success",
        score: float = 0.0,
        lessons: list = None,
        tags: list = None,
    ) -> str:
        """添加策略记忆"""
        memory_id = f"strat_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO strategy_memory
                   (id, strategy_type, strategy_name, strategy, result,
                    outcome, score, lessons, tags, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (memory_id, strategy_type, strategy_name,
                 json.dumps(strategy or {}, ensure_ascii=False),
                 json.dumps(result or {}, ensure_ascii=False),
                 outcome, score,
                 json.dumps(lessons or [], ensure_ascii=False),
                 json.dumps(tags or [], ensure_ascii=False),
                 now)
            )
            conn.commit()
            logger.info(f"[GrowthDB] 策略记忆已创建: {memory_id}, 类型: {strategy_type}")
            return memory_id
        finally:
            conn.close()

    def search_strategy_memory(
        self,
        query: str = "",
        strategy_type: str = "",
        outcome: str = "",
        limit: int = 10,
    ) -> list[dict]:
        """搜索策略记忆"""
        conn = self._get_connection()
        try:
            conditions = []
            params = []

            if strategy_type:
                conditions.append("strategy_type = ?")
                params.append(strategy_type)
            if outcome:
                conditions.append("outcome = ?")
                params.append(outcome)
            if query:
                conditions.append(
                    "(strategy_name LIKE ? OR strategy LIKE ? OR tags LIKE ?)"
                )
                like_query = f"%{query}%"
                params.extend([like_query, like_query, like_query])

            sql = "SELECT * FROM strategy_memory"
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            sql += " ORDER BY score DESC, created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_strategy_memory(row) for row in rows]
        finally:
            conn.close()

    def _row_to_strategy_memory(self, row: sqlite3.Row) -> dict:
        """转换数据库行为策略记忆字典"""
        return {
            "id": row["id"],
            "strategy_type": row["strategy_type"],
            "strategy_name": row["strategy_name"],
            "strategy": json.loads(row["strategy"] or "{}"),
            "result": json.loads(row["result"] or "{}"),
            "outcome": row["outcome"],
            "score": row["score"],
            "lessons": json.loads(row["lessons"] or "[]"),
            "tags": json.loads(row["tags"] or "[]"),
            "created_time": row["created_time"],
        }

    # ==================== 审批记录 CRUD ====================

    def add_approval(
        self,
        task_id: str,
        task_name: str = "",
        approver: str = "",
        decision: str = "pending",
        comment: str = "",
        risk_level: str = "medium",
    ) -> str:
        """添加审批记录"""
        approval_id = f"appr_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO approvals
                   (id, task_id, task_name, approver, decision,
                    comment, risk_level, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (approval_id, task_id, task_name, approver,
                 decision, comment, risk_level, now)
            )
            conn.commit()
            logger.info(f"[GrowthDB] 审批记录已创建: {approval_id}, 任务: {task_id}")
            return approval_id
        finally:
            conn.close()

    def get_pending_approvals(self) -> list[dict]:
        """获取待审批列表（过滤掉任务已不存在的审批）"""
        conn = self._get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM approvals WHERE decision = 'pending' ORDER BY created_time DESC"
            ).fetchall()
            approvals = [self._row_to_approval(row) for row in rows]
            
            valid_approvals = []
            for appr in approvals:
                task = self.get_task(appr["task_id"])
                if task:
                    valid_approvals.append(appr)
                else:
                    conn2 = self._get_connection()
                    try:
                        conn2.execute(
                            "UPDATE approvals SET decision = 'expired' WHERE id = ?",
                            (appr["id"],)
                        )
                        conn2.commit()
                    finally:
                        conn2.close()
            
            return valid_approvals
        finally:
            conn.close()

    def update_approval(
        self,
        approval_id: str,
        decision: str,
        approver: str = "",
        comment: str = "",
    ) -> bool:
        """更新审批"""
        conn = self._get_connection()
        try:
            updates = ["decision = ?"]
            params = [decision, approval_id]

            if approver:
                updates.append("approver = ?")
                params.insert(1, approver)
            if comment:
                updates.append("comment = ?")
                params.insert(len(params) - 1, comment)

            conn.execute(
                f"UPDATE approvals SET {', '.join(updates)} WHERE id = ?",
                params
            )
            conn.commit()
            return True
        finally:
            conn.close()

    def _row_to_approval(self, row: sqlite3.Row) -> dict:
        """转换数据库行为审批字典"""
        return {
            "id": row["id"],
            "task_id": row["task_id"],
            "task_name": row["task_name"],
            "approver": row["approver"],
            "decision": row["decision"],
            "comment": row["comment"],
            "risk_level": row["risk_level"],
            "created_time": row["created_time"],
        }

    # ==================== 实验 CRUD ====================

    def add_experiment(
        self,
        experiment_name: str,
        hypothesis: str = "",
        strategy: str = "",
        metrics: list = None,
        variant_a: dict = None,
        variant_b: dict = None,
    ) -> str:
        """添加实验"""
        exp_id = f"exp_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO experiments
                   (id, experiment_name, hypothesis, strategy, metrics,
                    variant_a, variant_b, status, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'draft', ?)""",
                (exp_id, experiment_name, hypothesis, strategy,
                 json.dumps(metrics or [], ensure_ascii=False),
                 json.dumps(variant_a or {}, ensure_ascii=False),
                 json.dumps(variant_b or {}, ensure_ascii=False),
                 now)
            )
            conn.commit()
            logger.info(f"[GrowthDB] 实验已创建: {exp_id}")
            return exp_id
        finally:
            conn.close()

    def update_experiment(
        self,
        experiment_id: str,
        status: str = "",
        result: dict = None,
        winner: str = "",
        confidence: float = None,
    ) -> bool:
        """更新实验"""
        conn = self._get_connection()
        try:
            updates = []
            params = []

            if status:
                updates.append("status = ?")
                params.append(status)
                if status == "running":
                    updates.append("start_time = ?")
                    params.append(datetime.now().isoformat())
                elif status == "completed":
                    updates.append("end_time = ?")
                    params.append(datetime.now().isoformat())

            if result is not None:
                updates.append("result = ?")
                params.append(json.dumps(result, ensure_ascii=False))

            if winner:
                updates.append("winner = ?")
                params.append(winner)

            if confidence is not None:
                updates.append("confidence = ?")
                params.append(confidence)

            if not updates:
                return False

            params.append(experiment_id)
            conn.execute(
                f"UPDATE experiments SET {', '.join(updates)} WHERE id = ?",
                params
            )
            conn.commit()
            return True
        finally:
            conn.close()


# 全局增长数据库实例
growth_db = GrowthDatabase()
