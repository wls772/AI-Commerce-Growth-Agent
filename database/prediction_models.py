"""
Prediction Models - 预测引擎数据模型

表结构:
- predictions: 预测记录
- recommendations: 推荐策略
- experiment_results: 实验结果
"""

import sqlite3
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.logger import logger

DB_PATH = Path(__file__).parent / "prediction.db"


class PredictionDatabase:
    """预测引擎数据管理"""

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

            # 预测记录表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    input_data TEXT,
                    prediction TEXT NOT NULL,
                    confidence REAL DEFAULT 0,
                    model_version TEXT,
                    actual_result TEXT,
                    user_id TEXT,
                    tenant_id TEXT,
                    trace_id TEXT,
                    created_time TEXT,
                    updated_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_predictions_type
                ON predictions(type)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_predictions_created
                ON predictions(created_time DESC)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_predictions_tenant
                ON predictions(tenant_id)
            """)

            # 推荐策略表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS recommendations (
                    id TEXT PRIMARY KEY,
                    source_prediction_id TEXT,
                    agent_name TEXT,
                    strategy TEXT NOT NULL,
                    priority TEXT DEFAULT 'medium',
                    status TEXT DEFAULT 'pending',
                    action_items TEXT,
                    user_id TEXT,
                    tenant_id TEXT,
                    trace_id TEXT,
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_recommendations_status
                ON recommendations(status)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_recommendations_source
                ON recommendations(source_prediction_id)
            """)

            # 实验结果表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS experiment_results (
                    id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL,
                    variant TEXT,
                    metric TEXT NOT NULL,
                    sample_size INTEGER,
                    value REAL,
                    p_value REAL,
                    lift_percent REAL,
                    confidence REAL DEFAULT 0,
                    decision TEXT,
                    reasoning TEXT,
                    tenant_id TEXT,
                    trace_id TEXT,
                    created_time TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_exp_results_experiment
                ON experiment_results(experiment_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_exp_results_decision
                ON experiment_results(decision)
            """)

            conn.commit()
            logger.info("[PredictionDB] 预测数据表初始化完成")
        except Exception as e:
            logger.error(f"[PredictionDB] 数据表初始化失败: {e}")
            conn.rollback()
        finally:
            conn.close()

    # ==================== Predictions ====================

    def save_prediction(
        self,
        prediction_type: str,
        prediction_data: dict,
        confidence: float = 0,
        input_data: Optional[dict] = None,
        model_version: str = "mock_v1",
        user_id: str = "",
        tenant_id: str = "",
        trace_id: str = "",
    ) -> dict:
        """保存预测记录"""
        conn = self._get_connection()
        try:
            pid = str(uuid.uuid4())
            now = datetime.now().isoformat()

            conn.execute(
                """INSERT INTO predictions
                   (id, type, input_data, prediction, confidence, model_version,
                    user_id, tenant_id, trace_id, created_time, updated_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (pid, prediction_type,
                 json.dumps(input_data or {}, ensure_ascii=False),
                 json.dumps(prediction_data, ensure_ascii=False),
                 confidence, model_version,
                 user_id, tenant_id, trace_id,
                 now, now),
            )
            conn.commit()

            logger.info(f"[PredictionDB] 预测保存成功: id={pid}, type={prediction_type}")
            return {"id": pid, "type": prediction_type, "prediction": prediction_data}
        except Exception as e:
            logger.error(f"[PredictionDB] 保存预测失败: {e}")
            return {}
        finally:
            conn.close()

    def get_prediction(self, prediction_id: str) -> Optional[dict]:
        """获取单个预测"""
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM predictions WHERE id = ?",
                (prediction_id,),
            ).fetchone()
            if row:
                return self._row_to_prediction(row)
            return None
        finally:
            conn.close()

    def list_predictions(
        self,
        prediction_type: Optional[str] = None,
        tenant_id: Optional[str] = None,
        limit: int = 50,
    ) -> list:
        """获取预测列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM predictions WHERE 1=1"
            params = []

            if prediction_type:
                query += " AND type = ?"
                params.append(prediction_type)

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, params).fetchall()
            return [self._row_to_prediction(row) for row in rows]
        finally:
            conn.close()

    def update_prediction_actual(
        self, prediction_id: str, actual_result: dict
    ) -> bool:
        """更新预测实际结果"""
        conn = self._get_connection()
        try:
            now = datetime.now().isoformat()
            conn.execute(
                """UPDATE predictions
                   SET actual_result = ?, updated_time = ?
                   WHERE id = ?""",
                (json.dumps(actual_result, ensure_ascii=False), now, prediction_id),
            )
            conn.commit()
            return True
        except Exception as e:
            logger.error(f"[PredictionDB] 更新预测结果失败: {e}")
            return False
        finally:
            conn.close()

    def _row_to_prediction(self, row: sqlite3.Row) -> dict:
        """转换行为预测记录"""
        return {
            "id": row["id"],
            "type": row["type"],
            "input_data": json.loads(row["input_data"] or "{}"),
            "prediction": json.loads(row["prediction"] or "{}"),
            "confidence": row["confidence"],
            "model_version": row["model_version"],
            "actual_result": json.loads(row["actual_result"] or "null"),
            "user_id": row["user_id"],
            "tenant_id": row["tenant_id"],
            "trace_id": row["trace_id"],
            "created_time": row["created_time"],
            "updated_time": row["updated_time"],
        }

    # ==================== Recommendations ====================

    def save_recommendation(
        self,
        strategy: dict,
        source_prediction_id: str = "",
        agent_name: str = "",
        priority: str = "medium",
        status: str = "pending",
        action_items: Optional[list] = None,
        user_id: str = "",
        tenant_id: str = "",
        trace_id: str = "",
    ) -> dict:
        """保存推荐策略"""
        conn = self._get_connection()
        try:
            rid = str(uuid.uuid4())
            now = datetime.now().isoformat()

            conn.execute(
                """INSERT INTO recommendations
                   (id, source_prediction_id, agent_name, strategy, priority,
                    status, action_items, user_id, tenant_id, trace_id, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (rid, source_prediction_id, agent_name,
                 json.dumps(strategy, ensure_ascii=False), priority,
                 status,
                 json.dumps(action_items or [], ensure_ascii=False),
                 user_id, tenant_id, trace_id, now),
            )
            conn.commit()

            logger.info(f"[PredictionDB] 推荐策略保存成功: id={rid}")
            return {"id": rid, "status": "pending"}
        except Exception as e:
            logger.error(f"[PredictionDB] 保存推荐策略失败: {e}")
            return {}
        finally:
            conn.close()

    def list_recommendations(
        self,
        status: Optional[str] = None,
        tenant_id: Optional[str] = None,
        limit: int = 50,
    ) -> list:
        """获取推荐策略列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM recommendations WHERE 1=1"
            params = []

            if status:
                query += " AND status = ?"
                params.append(status)

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, params).fetchall()
            return [self._row_to_recommendation(row) for row in rows]
        finally:
            conn.close()

    def update_recommendation_status(
        self, recommendation_id: str, status: str
    ) -> bool:
        """更新推荐策略状态"""
        conn = self._get_connection()
        try:
            conn.execute(
                "UPDATE recommendations SET status = ? WHERE id = ?",
                (status, recommendation_id),
            )
            conn.commit()
            return True
        except Exception as e:
            logger.error(f"[PredictionDB] 更新推荐状态失败: {e}")
            return False
        finally:
            conn.close()

    def _row_to_recommendation(self, row: sqlite3.Row) -> dict:
        """转换行为推荐记录"""
        return {
            "id": row["id"],
            "source_prediction_id": row["source_prediction_id"],
            "agent_name": row["agent_name"],
            "strategy": json.loads(row["strategy"] or "{}"),
            "priority": row["priority"],
            "status": row["status"],
            "action_items": json.loads(row["action_items"] or "[]"),
            "user_id": row["user_id"],
            "tenant_id": row["tenant_id"],
            "trace_id": row["trace_id"],
            "created_time": row["created_time"],
        }

    # ==================== Experiment Results ====================

    def save_experiment_result(
        self,
        experiment_id: str,
        metric: str,
        control_value: float,
        treatment_value: float,
        sample_size: int = 1000,
        p_value: float = 1.0,
        confidence: float = 0,
        decision: str = "",
        reasoning: str = "",
        tenant_id: str = "",
        trace_id: str = "",
    ) -> dict:
        """保存实验结果"""
        conn = self._get_connection()
        try:
            rid = str(uuid.uuid4())
            now = datetime.now().isoformat()
            lift = (treatment_value - control_value) / max(control_value, 0.001)

            conn.execute(
                """INSERT INTO experiment_results
                   (id, experiment_id, metric, sample_size, value, p_value,
                    lift_percent, confidence, decision, reasoning,
                    tenant_id, trace_id, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (rid, experiment_id, metric, sample_size,
                 treatment_value, p_value, lift, confidence,
                 decision, reasoning, tenant_id, trace_id, now),
            )
            conn.commit()

            logger.info(f"[PredictionDB] 实验结果保存成功: id={rid}, experiment={experiment_id}")
            return {"id": rid, "experiment_id": experiment_id, "decision": decision}
        except Exception as e:
            logger.error(f"[PredictionDB] 保存实验结果失败: {e}")
            return {}
        finally:
            conn.close()

    def list_experiment_results(
        self,
        experiment_id: Optional[str] = None,
        decision: Optional[str] = None,
        tenant_id: Optional[str] = None,
        limit: int = 50,
    ) -> list:
        """获取实验结果列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM experiment_results WHERE 1=1"
            params = []

            if experiment_id:
                query += " AND experiment_id = ?"
                params.append(experiment_id)

            if decision:
                query += " AND decision = ?"
                params.append(decision)

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, params).fetchall()
            return [self._row_to_experiment_result(row) for row in rows]
        finally:
            conn.close()

    def _row_to_experiment_result(self, row: sqlite3.Row) -> dict:
        """转换行为实验结果"""
        return {
            "id": row["id"],
            "experiment_id": row["experiment_id"],
            "metric": row["metric"],
            "sample_size": row["sample_size"],
            "value": row["value"],
            "p_value": row["p_value"],
            "lift_percent": row["lift_percent"],
            "confidence": row["confidence"],
            "decision": row["decision"],
            "reasoning": row["reasoning"],
            "tenant_id": row["tenant_id"],
            "trace_id": row["trace_id"],
            "created_time": row["created_time"],
        }

    # ==================== 统计方法 ====================

    def get_prediction_stats(self, tenant_id: str = "") -> dict:
        """获取预测统计"""
        conn = self._get_connection()
        try:
            query = "SELECT type, COUNT(*) as cnt, AVG(confidence) as avg_conf FROM predictions WHERE 1=1"
            params = []

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)

            query += " GROUP BY type"

            rows = conn.execute(query, params).fetchall()
            by_type = {row["type"]: {"count": row["cnt"], "avg_confidence": row["avg_conf"] or 0} for row in rows}

            total = sum(d["count"] for d in by_type.values())

            return {
                "total_predictions": total,
                "by_type": by_type,
            }
        finally:
            conn.close()

    def get_recommendation_stats(self, tenant_id: str = "") -> dict:
        """获取推荐统计"""
        conn = self._get_connection()
        try:
            query = "SELECT status, COUNT(*) as cnt FROM recommendations WHERE 1=1"
            params = []

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)

            query += " GROUP BY status"

            rows = conn.execute(query, params).fetchall()
            by_status = {row["status"]: row["cnt"] for row in rows}

            total = sum(by_status.values())

            return {
                "total_recommendations": total,
                "by_status": by_status,
            }
        finally:
            conn.close()