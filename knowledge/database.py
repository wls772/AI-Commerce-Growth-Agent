"""
知识库数据库模块
管理文档元数据和会话记忆的持久化存储
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from knowledge.config import DB_PATH


class KnowledgeDatabase:
    """
    知识库数据库管理
    
    负责：
    1. 知识文档元数据存储
    2. 会话记忆存储
    3. 数据库初始化和迁移
    """

    def __init__(self, db_path: Optional[Path] = None):
        """
        初始化数据库连接
        
        Args:
            db_path: 数据库文件路径，默认使用配置中的路径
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

            # 知识文档表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name TEXT NOT NULL,
                    doc_type TEXT NOT NULL,
                    chunk_count INTEGER DEFAULT 0,
                    file_size INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'pending',
                    created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建文档类型索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_documents_type 
                ON knowledge_documents(doc_type)
            """)

            # 创建状态索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_documents_status 
                ON knowledge_documents(status)
            """)

            # 会话记忆表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversation_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    user_query TEXT NOT NULL,
                    agent_response TEXT,
                    task_type TEXT,
                    agents_used TEXT,
                    knowledge_sources TEXT,
                    created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建会话ID索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_memory_session 
                ON conversation_memory(session_id)
            """)

            # 创建时间索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_memory_time 
                ON conversation_memory(created_time DESC)
            """)

            conn.commit()

        finally:
            conn.close()

    # ==================== 文档管理 ====================

    def add_document(
        self,
        file_name: str,
        doc_type: str,
        chunk_count: int = 0,
        file_size: int = 0,
        status: str = "indexed",
    ) -> int:
        """
        添加文档记录
        
        Args:
            file_name: 文件名
            doc_type: 文档类型
            chunk_count: 切片数量
            file_size: 文件大小
            status: 状态 (pending/indexed/error)
            
        Returns:
            文档ID
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO knowledge_documents 
                (file_name, doc_type, chunk_count, file_size, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (file_name, doc_type, chunk_count, file_size, status),
            )
            conn.commit()
            return cursor.lastrowid

        finally:
            conn.close()

    def get_document(self, doc_id: int) -> dict | None:
        """
        获取文档信息
        
        Args:
            doc_id: 文档ID
            
        Returns:
            文档信息字典或None
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM knowledge_documents WHERE id = ?",
                (doc_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

        finally:
            conn.close()

    def list_documents(
        self,
        doc_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[dict]:
        """
        列出文档
        
        Args:
            doc_type: 文档类型过滤
            status: 状态过滤
            
        Returns:
            文档列表
        """
        conn = self._get_connection()
        try:
            query = "SELECT * FROM knowledge_documents WHERE 1=1"
            params = []

            if doc_type:
                query += " AND doc_type = ?"
                params.append(doc_type)

            if status:
                query += " AND status = ?"
                params.append(status)

            query += " ORDER BY created_time DESC"

            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

        finally:
            conn.close()

    def delete_document(self, doc_id: int) -> bool:
        """
        删除文档记录
        
        Args:
            doc_id: 文档ID
            
        Returns:
            是否删除成功
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM knowledge_documents WHERE id = ?",
                (doc_id,),
            )
            conn.commit()
            return cursor.rowcount > 0

        finally:
            conn.close()

    def get_document_stats(self) -> dict:
        """获取文档统计信息"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()

            # 按类型统计
            cursor.execute("""
                SELECT doc_type, COUNT(*) as count
                FROM knowledge_documents
                WHERE status = 'indexed'
                GROUP BY doc_type
            """)
            type_stats = {row["doc_type"]: row["count"] for row in cursor.fetchall()}

            # 总数
            cursor.execute("""
                SELECT COUNT(*) as total, SUM(chunk_count) as total_chunks
                FROM knowledge_documents
                WHERE status = 'indexed'
            """)
            row = cursor.fetchone()

            return {
                "total_documents": row["total"] if row else 0,
                "total_chunks": row["total_chunks"] or 0,
                "by_type": type_stats,
            }

        finally:
            conn.close()

    # ==================== 会话记忆 ====================

    def add_memory(
        self,
        session_id: str,
        user_query: str,
        agent_response: Optional[str] = None,
        task_type: Optional[str] = None,
        agents_used: Optional[list[str]] = None,
        knowledge_sources: Optional[list[str]] = None,
    ) -> int:
        """
        添加会话记忆
        
        Args:
            session_id: 会话ID
            user_query: 用户问题
            agent_response: Agent响应
            task_type: 任务类型
            agents_used: 使用的Agent列表
            knowledge_sources: 知识来源列表
            
        Returns:
            记忆ID
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO conversation_memory 
                (session_id, user_query, agent_response, task_type, agents_used, knowledge_sources)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    user_query,
                    agent_response,
                    task_type,
                    json.dumps(agents_used or []),
                    json.dumps(knowledge_sources or []),
                ),
            )
            conn.commit()
            return cursor.lastrowid

        finally:
            conn.close()

    def get_session_memory(
        self,
        session_id: str,
        limit: int = 10,
    ) -> list[dict]:
        """
        获取会话历史
        
        Args:
            session_id: 会话ID
            limit: 返回条数
            
        Returns:
            会话历史列表
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM conversation_memory
                WHERE session_id = ?
                ORDER BY created_time DESC
                LIMIT ?
                """,
                (session_id, limit),
            )
            return [dict(row) for row in cursor.fetchall()]

        finally:
            conn.close()

    def get_recent_memory(self, limit: int = 20) -> list[dict]:
        """获取最近的会话记忆"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM conversation_memory
                ORDER BY created_time DESC
                LIMIT ?
                """,
                (limit,),
            )
            return [dict(row) for row in cursor.fetchall()]

        finally:
            conn.close()

    def get_memory_stats(self) -> dict:
        """获取记忆统计"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as total FROM conversation_memory")
            row = cursor.fetchone()

            cursor.execute("SELECT COUNT(DISTINCT session_id) as sessions FROM conversation_memory")
            sessions_row = cursor.fetchone()

            return {
                "total_memories": row["total"] if row else 0,
                "total_sessions": sessions_row["sessions"] if sessions_row else 0,
            }

        finally:
            conn.close()


# 全局数据库实例
knowledge_db = KnowledgeDatabase()
