"""
Copilot 数据库模型
管理：会话、消息、模型配置、数据导入记录
"""

import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.logger import logger

DB_PATH = Path(__file__).parent / "copilot.db"


class CopilotDatabase:
    """Copilot 数据库管理"""

    def __init__(self):
        self._init_db()

    def _init_db(self):
        """初始化数据表"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS copilot_sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT DEFAULT 'anonymous',
                    title TEXT,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS copilot_messages (
                    id TEXT PRIMARY KEY,
                    session_id TEXT,
                    role TEXT,
                    content TEXT,
                    agent_name TEXT,
                    token_usage INTEGER DEFAULT 0,
                    created_at TEXT,
                    FOREIGN KEY (session_id) REFERENCES copilot_sessions(id)
                );

                CREATE TABLE IF NOT EXISTS model_configs (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    provider TEXT,
                    model_name TEXT,
                    api_key TEXT,
                    base_url TEXT,
                    temperature REAL DEFAULT 0.3,
                    max_tokens INTEGER DEFAULT 4096,
                    is_default INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS data_imports (
                    id TEXT PRIMARY KEY,
                    file_name TEXT,
                    data_type TEXT,
                    total_rows INTEGER DEFAULT 0,
                    mapped_rows INTEGER DEFAULT 0,
                    valid_rows INTEGER DEFAULT 0,
                    imported_rows INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'pending',
                    error_message TEXT,
                    mapping_preview TEXT,
                    created_at TEXT
                );

                CREATE TABLE IF NOT EXISTS knowledge_bases (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    description TEXT,
                    document_count INTEGER DEFAULT 0,
                    created_at TEXT
                );

                CREATE TABLE IF NOT EXISTS knowledge_documents (
                    id TEXT PRIMARY KEY,
                    kb_id TEXT,
                    file_name TEXT,
                    file_type TEXT,
                    chunk_count INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'pending',
                    error_message TEXT,
                    created_at TEXT,
                    FOREIGN KEY (kb_id) REFERENCES knowledge_bases(id)
                );

                CREATE INDEX IF NOT EXISTS idx_sessions_user ON copilot_sessions(user_id);
                CREATE INDEX IF NOT EXISTS idx_messages_session ON copilot_messages(session_id);
                CREATE INDEX IF NOT EXISTS idx_imports_status ON data_imports(status);
                CREATE INDEX IF NOT EXISTS idx_docs_kb ON knowledge_documents(kb_id);
            """)

            # 迁移：添加分析状态字段（如果不存在）
            self._migrate_imports_table(conn)

        logger.info("[CopilotDB] 数据库初始化完成")

    def _migrate_imports_table(self, conn):
        """迁移导入记录表，添加分析状态字段"""
        try:
            # 检查是否已有 llm_analysis_status 列
            cursor = conn.execute("PRAGMA table_info(data_imports)")
            columns = [row[1] for row in cursor.fetchall()]

            if 'llm_analysis_status' not in columns:
                conn.execute("ALTER TABLE data_imports ADD COLUMN llm_analysis_status TEXT DEFAULT 'pending'")
                logger.info("[CopilotDB] 已添加 llm_analysis_status 字段")

            if 'llm_analysis_result' not in columns:
                conn.execute("ALTER TABLE data_imports ADD COLUMN llm_analysis_result TEXT")
                logger.info("[CopilotDB] 已添加 llm_analysis_result 字段")

            conn.commit()
        except Exception as e:
            logger.warning(f"[CopilotDB] 迁移导入记录表失败: {e}")

    # ==================== 会话管理 ====================

    def create_session(self, session_id: str, user_id: str = "anonymous", title: str = "") -> str:
        """创建会话"""
        now = datetime.now().isoformat()
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute(
                "INSERT INTO copilot_sessions (id, user_id, title, status, created_at, updated_at) VALUES (?, ?, ?, 'active', ?, ?)",
                (session_id, user_id, title or "新会话", now, now)
            )
        return session_id

    def get_session(self, session_id: str) -> Optional[dict]:
        """获取会话信息"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM copilot_sessions WHERE id = ?", (session_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_sessions(self, user_id: str = "anonymous", limit: int = 20) -> list[dict]:
        """获取会话列表"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM copilot_sessions WHERE user_id = ? ORDER BY updated_at DESC LIMIT ?",
                (user_id, limit)
            ).fetchall()
            return [dict(row) for row in rows]

    def update_session(self, session_id: str, title: str = None, status: str = None):
        """更新会话"""
        now = datetime.now().isoformat()
        with sqlite3.connect(str(DB_PATH)) as conn:
            if title:
                conn.execute(
                    "UPDATE copilot_sessions SET title = ?, updated_at = ? WHERE id = ?",
                    (title, now, session_id)
                )
            if status:
                conn.execute(
                    "UPDATE copilot_sessions SET status = ?, updated_at = ? WHERE id = ?",
                    (status, now, session_id)
                )

    def delete_session(self, session_id: str):
        """删除会话"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute("DELETE FROM copilot_messages WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM copilot_sessions WHERE id = ?", (session_id,))

    # ==================== 消息管理 ====================

    def add_message(self, msg_id: str, session_id: str, role: str, content: str,
                    agent_name: str = "", token_usage: int = 0) -> dict:
        """添加消息"""
        now = datetime.now().isoformat()
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute(
                "INSERT INTO copilot_messages (id, session_id, role, content, agent_name, token_usage, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (msg_id, session_id, role, content, agent_name, token_usage, now)
            )
            conn.execute(
                "UPDATE copilot_sessions SET updated_at = ? WHERE id = ?",
                (now, session_id)
            )
        return {"id": msg_id, "session_id": session_id}

    def get_messages(self, session_id: str, limit: int = 50) -> list[dict]:
        """获取会话消息"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM copilot_messages WHERE session_id = ? ORDER BY created_at ASC LIMIT ?",
                (session_id, limit)
            ).fetchall()
            return [dict(row) for row in rows]

    def get_session_stats(self, session_id: str) -> dict:
        """获取会话统计"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            row = conn.execute(
                "SELECT COUNT(*) as msg_count, SUM(token_usage) as total_tokens FROM copilot_messages WHERE session_id = ?",
                (session_id,)
            ).fetchone()
            return {
                "message_count": row[0] or 0,
                "total_tokens": row[1] or 0,
            }

    # ==================== 模型配置管理 ====================

    def add_model_config(self, config_id: str, name: str, provider: str, model_name: str,
                         api_key: str = "", base_url: str = "", temperature: float = 0.3,
                         max_tokens: int = 4096) -> dict:
        """添加模型配置"""
        now = datetime.now().isoformat()
        with sqlite3.connect(str(DB_PATH)) as conn:
            # 如果是第一个模型，设为默认
            count = conn.execute("SELECT COUNT(*) FROM model_configs").fetchone()[0]
            is_default = 1 if count == 0 else 0

            conn.execute(
                """INSERT INTO model_configs 
                   (id, name, provider, model_name, api_key, base_url, temperature, max_tokens, is_default, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
                (config_id, name, provider, model_name, api_key, base_url, temperature, max_tokens, is_default, now, now)
            )
        return {"id": config_id, "is_default": is_default}

    def get_model_config(self, config_id: str) -> Optional[dict]:
        """获取模型配置"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM model_configs WHERE id = ?", (config_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_model_configs(self) -> list[dict]:
        """获取模型配置列表"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM model_configs WHERE status = 'active' ORDER BY is_default DESC, created_at DESC"
            ).fetchall()
            return [dict(row) for row in rows]

    def update_model_config(self, config_id: str, **kwargs):
        """更新模型配置"""
        now = datetime.now().isoformat()
        fields = []
        values = []
        for key, value in kwargs.items():
            if value is not None:
                fields.append(f"{key} = ?")
                values.append(value)
        if fields:
            values.append(now)
            values.append(config_id)
            with sqlite3.connect(str(DB_PATH)) as conn:
                conn.execute(
                    f"UPDATE model_configs SET {', '.join(fields)}, updated_at = ? WHERE id = ?",
                    values
                )

    def delete_model_config(self, config_id: str):
        """删除模型配置"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            # 如果删除的是默认模型，将最新的设为默认
            row = conn.execute("SELECT is_default FROM model_configs WHERE id = ?", (config_id,)).fetchone()
            if row and row[0]:
                new_default = conn.execute(
                    "SELECT id FROM model_configs WHERE id != ? AND status = 'active' ORDER BY created_at DESC LIMIT 1",
                    (config_id,)
                ).fetchone()
                if new_default:
                    conn.execute("UPDATE model_configs SET is_default = 1 WHERE id = ?", (new_default[0],))
            conn.execute("DELETE FROM model_configs WHERE id = ?", (config_id,))

    def set_default_model(self, config_id: str):
        """设置默认模型"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute("UPDATE model_configs SET is_default = 0")
            conn.execute("UPDATE model_configs SET is_default = 1 WHERE id = ?", (config_id,))

    def get_default_model(self) -> Optional[dict]:
        """获取默认模型"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM model_configs WHERE is_default = 1 AND status = 'active' LIMIT 1"
            ).fetchone()
            if row:
                return dict(row)
            # 如果没有默认，获取第一个
            row = conn.execute(
                "SELECT * FROM model_configs WHERE status = 'active' ORDER BY created_at ASC LIMIT 1"
            ).fetchone()
            return dict(row) if row else None

    # ==================== 数据导入记录 ====================

    def add_import_record(self, import_id: str, file_name: str, data_type: str,
                          mapping_preview: str = "") -> dict:
        """添加导入记录"""
        now = datetime.now().isoformat()
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute(
                """INSERT INTO data_imports 
                   (id, file_name, data_type, status, mapping_preview, created_at)
                   VALUES (?, ?, ?, 'pending', ?, ?)""",
                (import_id, file_name, data_type, mapping_preview, now)
            )
        return {"id": import_id, "status": "pending"}

    def update_import_record(self, import_id: str, **kwargs):
        """更新导入记录"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            fields = []
            values = []
            for key, value in kwargs.items():
                if value is not None:
                    fields.append(f"{key} = ?")
                    values.append(value)
            if fields:
                values.append(import_id)
                conn.execute(
                    f"UPDATE data_imports SET {', '.join(fields)} WHERE id = ?",
                    values
                )

    def get_import_record(self, import_id: str) -> Optional[dict]:
        """获取导入记录"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM data_imports WHERE id = ?", (import_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_import_records(self, status: str = None, limit: int = 20) -> list[dict]:
        """获取导入记录列表"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            if status:
                rows = conn.execute(
                    "SELECT * FROM data_imports WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status, limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM data_imports ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
            return [dict(row) for row in rows]

    # ==================== 知识库管理 ====================

    def add_knowledge_base(self, kb_id: str, name: str, description: str = "") -> dict:
        """创建知识库"""
        now = datetime.now().isoformat()
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute(
                """INSERT INTO knowledge_bases (id, name, description, document_count, created_at)
                   VALUES (?, ?, ?, 0, ?)""",
                (kb_id, name, description, now)
            )
        return {"id": kb_id, "name": name}

    def get_knowledge_base(self, kb_id: str) -> Optional[dict]:
        """获取知识库"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM knowledge_bases WHERE id = ?", (kb_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_knowledge_bases(self) -> list[dict]:
        """获取知识库列表"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """SELECT kb.*, (SELECT COUNT(*) FROM knowledge_documents WHERE kb_id = kb.id) as doc_count
                   FROM knowledge_bases kb ORDER BY kb.created_at DESC"""
            ).fetchall()
            results = []
            for row in rows:
                d = dict(row)
                d["document_count"] = d.get("doc_count", 0)
                d.pop("doc_count", None)
                results.append(d)
            return results

    def delete_knowledge_base(self, kb_id: str):
        """删除知识库"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute("DELETE FROM knowledge_documents WHERE kb_id = ?", (kb_id,))
            conn.execute("DELETE FROM knowledge_bases WHERE id = ?", (kb_id,))

    def add_knowledge_document(self, doc_id: str, kb_id: str, file_name: str,
                               file_type: str = "", chunk_count: int = 0,
                               status: str = "pending", error_message: str = "") -> dict:
        """添加知识文档"""
        now = datetime.now().isoformat()
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.execute(
                """INSERT INTO knowledge_documents 
                   (id, kb_id, file_name, file_type, chunk_count, status, error_message, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (doc_id, kb_id, file_name, file_type, chunk_count, status, error_message, now)
            )
            # 更新知识库文档数
            count = conn.execute(
                "SELECT COUNT(*) FROM knowledge_documents WHERE kb_id = ?", (kb_id,)
            ).fetchone()[0]
            conn.execute(
                "UPDATE knowledge_bases SET document_count = ? WHERE id = ?", (count, kb_id)
            )
        return {"id": doc_id, "kb_id": kb_id}

    def list_knowledge_documents(self, kb_id: str = None) -> list[dict]:
        """获取知识文档列表"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            conn.row_factory = sqlite3.Row
            if kb_id:
                rows = conn.execute(
                    """SELECT * FROM knowledge_documents WHERE kb_id = ? ORDER BY created_at DESC""",
                    (kb_id,)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM knowledge_documents ORDER BY created_at DESC"
                ).fetchall()
            return [dict(row) for row in rows]

    def delete_knowledge_document(self, doc_id: str):
        """删除知识文档"""
        with sqlite3.connect(str(DB_PATH)) as conn:
            row = conn.execute(
                "SELECT kb_id FROM knowledge_documents WHERE id = ?", (doc_id,)
            ).fetchone()
            kb_id = row[0] if row else None
            conn.execute("DELETE FROM knowledge_documents WHERE id = ?", (doc_id,))
            if kb_id:
                count = conn.execute(
                    "SELECT COUNT(*) FROM knowledge_documents WHERE kb_id = ?", (kb_id,)
                ).fetchone()[0]
                conn.execute(
                    "UPDATE knowledge_bases SET document_count = ? WHERE id = ?", (count, kb_id)
                )


# 全局实例
copilot_db = CopilotDatabase()
