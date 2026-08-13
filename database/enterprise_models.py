"""
企业级数据库模型 - enterprise_models.py

包含：
1. RBAC权限系统 (users, roles, permissions)
2. 多租户 (tenants)
3. Agent Trace (agent_traces)
4. LLM成本管理 (llm_usage)
5. Prompt管理 (prompts)
6. Evaluation评估 (evaluation_records)
"""

from datetime import datetime
from pathlib import Path
from typing import Optional
import uuid
import hashlib
import secrets

from app.logger import logger

DB_PATH = Path(__file__).parent / "enterprise.db"


# ==================== RBAC 角色定义 ====================

class Role:
    ADMIN = "admin"
    MANAGER = "manager"
    OPERATOR = "operator"
    ANALYST = "analyst"


class Permission:
    VIEW_DATA = "data:view"
    EXECUTE_AGENT = "agent:execute"
    APPROVE_TASKS = "task:approve"
    MANAGE_KB = "kb:manage"
    VIEW_REPORTS = "report:view"
    MANAGE_USERS = "user:manage"
    MANAGE_PROMPTS = "prompt:manage"
    VIEW_TRACES = "trace:view"
    MANAGE_TENANTS = "tenant:manage"
    VIEW_COSTS = "cost:view"
    MANAGE_EVALUATION = "eval:manage"


# 默认角色-权限映射
DEFAULT_ROLE_PERMISSIONS = {
    Role.ADMIN: [
        Permission.VIEW_DATA,
        Permission.EXECUTE_AGENT,
        Permission.APPROVE_TASKS,
        Permission.MANAGE_KB,
        Permission.VIEW_REPORTS,
        Permission.MANAGE_USERS,
        Permission.MANAGE_PROMPTS,
        Permission.VIEW_TRACES,
        Permission.MANAGE_TENANTS,
        Permission.VIEW_COSTS,
        Permission.MANAGE_EVALUATION,
    ],
    Role.MANAGER: [
        Permission.VIEW_DATA,
        Permission.EXECUTE_AGENT,
        Permission.APPROVE_TASKS,
        Permission.VIEW_REPORTS,
        Permission.MANAGE_PROMPTS,
        Permission.VIEW_TRACES,
        Permission.VIEW_COSTS,
    ],
    Role.OPERATOR: [
        Permission.VIEW_DATA,
        Permission.EXECUTE_AGENT,
        Permission.VIEW_REPORTS,
    ],
    Role.ANALYST: [
        Permission.VIEW_DATA,
        Permission.VIEW_REPORTS,
        Permission.VIEW_TRACES,
    ],
}


class EnterpriseDatabase:
    """企业级数据库管理器"""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._ensure_db_path()
        self._init_tables()
        self._init_default_data()

    def _ensure_db_path(self):
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _get_connection(self):
        import sqlite3
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        conn = self._get_connection()
        try:
            cursor = conn.cursor()

            # ==================== RBAC 权限系统 ====================

            # 租户表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tenants (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'active',
                    created_time TEXT,
                    updated_time TEXT
                )
            """)

            # 用户表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    real_name TEXT,
                    email TEXT,
                    role TEXT DEFAULT 'operator',
                    tenant_id TEXT,
                    status TEXT DEFAULT 'active',
                    last_login TEXT,
                    created_time TEXT,
                    updated_time TEXT,
                    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
                )
            """)

            # 角色表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS roles (
                    id TEXT PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT,
                    created_time TEXT
                )
            """)

            # 权限表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS permissions (
                    id TEXT PRIMARY KEY,
                    code TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    created_time TEXT
                )
            """)

            # 角色权限关联表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS role_permissions (
                    id TEXT PRIMARY KEY,
                    role_id TEXT NOT NULL,
                    permission_id TEXT NOT NULL,
                    FOREIGN KEY (role_id) REFERENCES roles(id),
                    FOREIGN KEY (permission_id) REFERENCES permissions(id)
                )
            """)

            # ==================== Agent Trace 表 ====================

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_traces (
                    id TEXT PRIMARY KEY,
                    trace_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    user_id TEXT,
                    tenant_id TEXT,
                    input_text TEXT,
                    output_text TEXT,
                    tokens_input INTEGER DEFAULT 0,
                    tokens_output INTEGER DEFAULT 0,
                    total_tokens INTEGER DEFAULT 0,
                    latency_ms INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'success',
                    error_message TEXT,
                    tools_called TEXT DEFAULT '[]',
                    parent_trace_id TEXT,
                    created_time TEXT
                )
            """)

            # ==================== LLM 使用记录表 ====================

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS llm_usage (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    tenant_id TEXT,
                    trace_id TEXT,
                    agent_name TEXT,
                    model_name TEXT NOT NULL,
                    input_tokens INTEGER DEFAULT 0,
                    output_tokens INTEGER DEFAULT 0,
                    total_tokens INTEGER DEFAULT 0,
                    cost_usd REAL DEFAULT 0.0,
                    latency_ms INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'success',
                    created_time TEXT
                )
            """)

            # ==================== Prompt 管理表 ====================

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS prompts (
                    id TEXT PRIMARY KEY,
                    agent_name TEXT NOT NULL,
                    version TEXT NOT NULL,
                    template TEXT NOT NULL,
                    variables TEXT DEFAULT '[]',
                    description TEXT,
                    status TEXT DEFAULT 'active',
                    is_current INTEGER DEFAULT 0,
                    created_by TEXT,
                    created_time TEXT,
                    updated_time TEXT
                )
            """)

            # ==================== Evaluation 表 ====================

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS evaluation_records (
                    id TEXT PRIMARY KEY,
                    agent_name TEXT NOT NULL,
                    trace_id TEXT,
                    user_id TEXT,
                    tenant_id TEXT,
                    input_text TEXT,
                    output_text TEXT,
                    score REAL DEFAULT 0.0,
                    scoring_type TEXT DEFAULT 'manual',
                    feedback TEXT,
                    evaluated_by TEXT,
                    created_time TEXT
                )
            """)

            # ==================== 审计日志表 ====================

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id TEXT PRIMARY KEY,
                    user_id TEXT,
                    tenant_id TEXT,
                    action TEXT NOT NULL,
                    resource_type TEXT,
                    resource_id TEXT,
                    old_value TEXT,
                    new_value TEXT,
                    ip_address TEXT,
                    created_time TEXT
                )
            """)

            conn.commit()
            logger.info("[EnterpriseDB] 企业级数据表初始化完成")

        except Exception as e:
            logger.error(f"[EnterpriseDB] 初始化数据表失败: {e}")
            raise
        finally:
            conn.close()

    def _init_default_data(self):
        """初始化默认数据"""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()

            # 检查是否已初始化
            cursor.execute("SELECT COUNT(*) FROM roles")
            if cursor.fetchone()[0] > 0:
                return

            now = datetime.now().isoformat()

            # 初始化租户
            tenant_id = "tenant_default"
            cursor.execute(
                "INSERT OR IGNORE INTO tenants (id, name, description, created_time) VALUES (?, ?, ?, ?)",
                (tenant_id, "默认品牌", "系统默认租户", now)
            )

            # 初始化角色
            roles = [
                ("role_admin", Role.ADMIN, "系统管理员 - 全部权限"),
                ("role_manager", Role.MANAGER, "运营经理 - 管理权限"),
                ("role_operator", Role.OPERATOR, "运营员工 - 执行权限"),
                ("role_analyst", Role.ANALYST, "数据分析师 - 查看权限"),
            ]
            for role_id, name, desc in roles:
                cursor.execute(
                    "INSERT OR IGNORE INTO roles (id, name, description, created_time) VALUES (?, ?, ?, ?)",
                    (role_id, name, desc, now)
                )

            # 初始化权限
            permissions_list = [
                ("perm_01", Permission.VIEW_DATA, "查看数据", "查看业务数据和指标"),
                ("perm_02", Permission.EXECUTE_AGENT, "执行Agent", "执行各类Agent任务"),
                ("perm_03", Permission.APPROVE_TASKS, "审批任务", "审批需要人工确认的任务"),
                ("perm_04", Permission.MANAGE_KB, "管理知识库", "管理RAG知识库内容"),
                ("perm_05", Permission.VIEW_REPORTS, "查看报告", "查看运营报告和日报"),
                ("perm_06", Permission.MANAGE_USERS, "管理用户", "管理系统用户和权限"),
                ("perm_07", Permission.MANAGE_PROMPTS, "管理Prompt", "管理Agent的Prompt模板"),
                ("perm_08", Permission.VIEW_TRACES, "查看Trace", "查看Agent执行轨迹"),
                ("perm_09", Permission.MANAGE_TENANTS, "管理租户", "管理租户和品牌"),
                ("perm_10", Permission.VIEW_COSTS, "查看成本", "查看LLM使用成本"),
                ("perm_11", Permission.MANAGE_EVALUATION, "管理评估", "管理Agent效果评估"),
            ]
            for perm_id, code, name, desc in permissions_list:
                cursor.execute(
                    "INSERT OR IGNORE INTO permissions (id, code, name, description, created_time) VALUES (?, ?, ?, ?, ?)",
                    (perm_id, code, name, desc, now)
                )

            # 初始化角色权限关联
            for role_id, perms in DEFAULT_ROLE_PERMISSIONS.items():
                cursor.execute("SELECT id FROM roles WHERE name = ?", (role_id,))
                role_row = cursor.fetchone()
                if role_row:
                    role_db_id = role_row["id"]
                    for code in perms:
                        cursor.execute("SELECT id FROM permissions WHERE code = ?", (code,))
                        perm_row = cursor.fetchone()
                        if perm_row:
                            cursor.execute(
                                "INSERT OR IGNORE INTO role_permissions (id, role_id, permission_id) VALUES (?, ?, ?)",
                                (f"rp_{role_id}_{perm_row['id']}", role_db_id, perm_row["id"])
                            )

            # 初始化管理员用户
            admin_hash = self._hash_password("admin123")
            cursor.execute(
                "INSERT OR IGNORE INTO users (id, username, password_hash, real_name, role, tenant_id, status, created_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("user_admin", "admin", admin_hash, "系统管理员", Role.ADMIN, tenant_id, "active", now)
            )

            # 初始化运营员工
            operator_hash = self._hash_password("operator123")
            cursor.execute(
                "INSERT OR IGNORE INTO users (id, username, password_hash, real_name, role, tenant_id, status, created_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("user_operator", "operator", operator_hash, "运营员工", Role.OPERATOR, tenant_id, "active", now)
            )

            # 初始化数据分析师
            analyst_hash = self._hash_password("analyst123")
            cursor.execute(
                "INSERT OR IGNORE INTO users (id, username, password_hash, real_name, role, tenant_id, status, created_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                ("user_analyst", "analyst", analyst_hash, "数据分析师", Role.ANALYST, tenant_id, "active", now)
            )

            conn.commit()
            logger.info("[EnterpriseDB] 默认数据初始化完成")
            logger.info("  默认账号: admin/admin123, operator/operator123, analyst/analyst123")

        except Exception as e:
            logger.error(f"[EnterpriseDB] 初始化默认数据失败: {e}")
            raise
        finally:
            conn.close()

    @staticmethod
    def _hash_password(password: str) -> str:
        """哈希密码"""
        salt = secrets.token_hex(16)
        hash_obj = hashlib.sha256(f"{salt}{password}".encode())
        return f"{salt}${hash_obj.hexdigest()}"

    @staticmethod
    def _verify_password(password: str, password_hash: str) -> bool:
        """验证密码"""
        try:
            salt, _ = password_hash.split("$", 1)
            hash_obj = hashlib.sha256(f"{salt}{password}".encode())
            return f"{salt}${hash_obj.hexdigest()}" == password_hash
        except Exception:
            return False

    # ==================== 用户管理 ====================

    def create_user(self, username: str, password: str, role: str, tenant_id: str = "tenant_default",
                    real_name: str = "", email: str = "") -> dict:
        """创建用户"""
        user_id = f"user_{uuid.uuid4().hex[:8]}"
        now = datetime.now().isoformat()
        password_hash = self._hash_password(password)

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO users (id, username, password_hash, real_name, email, role, tenant_id, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (user_id, username, password_hash, real_name, email, role, tenant_id, now)
            )
            conn.commit()
            return self.get_user(user_id)
        finally:
            conn.close()

    def get_user(self, user_id: str) -> Optional[dict]:
        """获取用户"""
        conn = self._get_connection()
        try:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_user_by_username(self, username: str) -> Optional[dict]:
        """根据用户名获取用户"""
        conn = self._get_connection()
        try:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def authenticate_user(self, username: str, password: str) -> Optional[dict]:
        """验证用户登录"""
        user = self.get_user_by_username(username)
        if not user:
            return None

        if user["status"] != "active":
            return None

        if not self._verify_password(password, user["password_hash"]):
            return None

        # 更新最后登录时间
        conn = self._get_connection()
        try:
            now = datetime.now().isoformat()
            conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (now, user["id"]))
            conn.commit()
        finally:
            conn.close()

        return user

    def list_users(self, tenant_id: str = "", role: str = "", status: str = "",
                   limit: int = 50) -> list[dict]:
        """获取用户列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM users WHERE 1=1"
            params = []

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)
            if role:
                query += " AND role = ?"
                params.append(role)
            if status:
                query += " AND status = ?"
                params.append(status)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def update_user(self, user_id: str, **kwargs) -> dict:
        """更新用户"""
        conn = self._get_connection()
        try:
            now = datetime.now().isoformat()
            kwargs["updated_time"] = now

            sets = ", ".join(f"{k} = ?" for k in kwargs)
            values = list(kwargs.values()) + [user_id]

            conn.execute(f"UPDATE users SET {sets} WHERE id = ?", values)
            conn.commit()
            return self.get_user(user_id)
        finally:
            conn.close()

    def delete_user(self, user_id: str) -> bool:
        """删除用户"""
        conn = self._get_connection()
        try:
            conn.execute("UPDATE users SET status = 'inactive' WHERE id = ?", (user_id,))
            conn.commit()
            return True
        finally:
            conn.close()

    # ==================== 角色权限 ====================

    def get_user_permissions(self, user_id: str) -> list[str]:
        """获取用户权限列表"""
        conn = self._get_connection()
        try:
            user = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
            if not user:
                return []

            rows = conn.execute(
                """SELECT p.code FROM permissions p
                   JOIN role_permissions rp ON p.id = rp.permission_id
                   JOIN roles r ON rp.role_id = r.id
                   WHERE r.name = ?""",
                (user["role"],)
            ).fetchall()
            return [row["code"] for row in rows]
        finally:
            conn.close()

    def check_permission(self, user_id: str, permission_code: str) -> bool:
        """检查用户是否有某权限"""
        permissions = self.get_user_permissions(user_id)
        return permission_code in permissions

    def list_roles(self) -> list[dict]:
        """获取角色列表"""
        conn = self._get_connection()
        try:
            rows = conn.execute("SELECT * FROM roles ORDER BY created_time").fetchall()
            roles = []
            for row in rows:
                role = dict(row)
                # 获取角色权限
                perms = conn.execute(
                    """SELECT p.code FROM permissions p
                       JOIN role_permissions rp ON p.id = rp.permission_id
                       WHERE rp.role_id = ?""",
                    (role["id"],)
                ).fetchall()
                role["permissions"] = [p["code"] for p in perms]
                roles.append(role)
            return roles
        finally:
            conn.close()

    def list_permissions(self) -> list[dict]:
        """获取权限列表"""
        conn = self._get_connection()
        try:
            rows = conn.execute("SELECT * FROM permissions ORDER BY code").fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def update_role_permissions(self, role_name: str, permission_codes: list[str]) -> bool:
        """更新角色权限"""
        conn = self._get_connection()
        try:
            # 获取角色ID
            role = conn.execute("SELECT id FROM roles WHERE name = ?", (role_name,)).fetchone()
            if not role:
                return False

            role_id = role["id"]

            # 删除现有权限
            conn.execute("DELETE FROM role_permissions WHERE role_id = ?", (role_id,))

            # 添加新权限
            for code in permission_codes:
                perm = conn.execute("SELECT id FROM permissions WHERE code = ?", (code,)).fetchone()
                if perm:
                    conn.execute(
                        "INSERT INTO role_permissions (id, role_id, permission_id) VALUES (?, ?, ?)",
                        (f"rp_{role_id}_{perm['id']}", role_id, perm["id"])
                    )

            conn.commit()
            return True
        finally:
            conn.close()

    # ==================== 租户管理 ====================

    def create_tenant(self, name: str, description: str = "") -> dict:
        """创建租户"""
        tenant_id = f"tenant_{uuid.uuid4().hex[:8]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO tenants (id, name, description, created_time, updated_time)
                   VALUES (?, ?, ?, ?, ?)""",
                (tenant_id, name, description, now, now)
            )
            conn.commit()
            return self.get_tenant(tenant_id)
        finally:
            conn.close()

    def get_tenant(self, tenant_id: str) -> Optional[dict]:
        """获取租户"""
        conn = self._get_connection()
        try:
            row = conn.execute("SELECT * FROM tenants WHERE id = ?", (tenant_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_tenants(self) -> list[dict]:
        """获取租户列表"""
        conn = self._get_connection()
        try:
            rows = conn.execute("SELECT * FROM tenants ORDER BY created_time").fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    # ==================== Agent Trace ====================

    def save_trace(self, agent_name: str, input_text: str = "", output_text: str = "",
                   user_id: str = "", tenant_id: str = "",
                   trace_id: str = "", tokens_input: int = 0, tokens_output: int = 0,
                   latency_ms: int = 0, status: str = "success",
                   error_message: str = "", tools_called: list = None,
                   parent_trace_id: str = "") -> dict:
        """保存Agent执行轨迹"""
        import json
        trace_db_id = f"trace_db_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()
        total_tokens = tokens_input + tokens_output

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO agent_traces
                   (id, trace_id, agent_name, user_id, tenant_id, input_text, output_text,
                    tokens_input, tokens_output, total_tokens, latency_ms, status,
                    error_message, tools_called, parent_trace_id, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (trace_db_id, trace_id or f"trace_{uuid.uuid4().hex[:16]}", agent_name,
                 user_id, tenant_id, input_text, output_text,
                 tokens_input, tokens_output, total_tokens, latency_ms, status,
                 error_message, json.dumps(tools_called or []), parent_trace_id, now)
            )
            conn.commit()
            return self.get_trace(trace_db_id)
        finally:
            conn.close()

    def get_trace(self, trace_db_id: str) -> Optional[dict]:
        """获取单个Trace"""
        conn = self._get_connection()
        try:
            row = conn.execute("SELECT * FROM agent_traces WHERE id = ?", (trace_db_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_traces(self, tenant_id: str = "", agent_name: str = "",
                    status: str = "", user_id: str = "",
                    start_time: str = "", end_time: str = "",
                    limit: int = 50) -> list[dict]:
        """获取Trace列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM agent_traces WHERE 1=1"
            params = []

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)
            if agent_name:
                query += " AND agent_name = ?"
                params.append(agent_name)
            if status:
                query += " AND status = ?"
                params.append(status)
            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            if start_time:
                query += " AND created_time >= ?"
                params.append(start_time)
            if end_time:
                query += " AND created_time <= ?"
                params.append(end_time)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_trace_stats(self, tenant_id: str = "", start_date: str = "",
                        end_date: str = "") -> dict:
        """获取Trace统计"""
        conn = self._get_connection()
        try:
            query = """SELECT
                          COUNT(*) as total_traces,
                          SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as success_count,
                          SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_count,
                          AVG(latency_ms) as avg_latency,
                          SUM(total_tokens) as total_tokens
                       FROM agent_traces WHERE 1=1"""
            params = []

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)
            if start_date:
                query += " AND created_time >= ?"
                params.append(start_date)
            if end_date:
                query += " AND created_time <= ?"
                params.append(end_date)

            row = conn.execute(query, params).fetchone()
            return dict(row) if row else {}
        finally:
            conn.close()

    # ==================== LLM 使用记录 ====================

    def save_llm_usage(self, model_name: str, input_tokens: int = 0,
                        output_tokens: int = 0, cost_usd: float = 0.0,
                        latency_ms: int = 0, status: str = "success",
                        user_id: str = "", tenant_id: str = "",
                        trace_id: str = "", agent_name: str = "") -> dict:
        """保存LLM使用记录"""
        usage_id = f"llm_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()
        total_tokens = input_tokens + output_tokens

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO llm_usage
                   (id, user_id, tenant_id, trace_id, agent_name, model_name,
                    input_tokens, output_tokens, total_tokens, cost_usd,
                    latency_ms, status, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (usage_id, user_id, tenant_id, trace_id, agent_name, model_name,
                 input_tokens, output_tokens, total_tokens, cost_usd,
                 latency_ms, status, now)
            )
            conn.commit()
            return self.get_llm_usage(usage_id)
        finally:
            conn.close()

    def get_llm_usage(self, usage_id: str) -> Optional[dict]:
        """获取单条LLM使用记录"""
        conn = self._get_connection()
        try:
            row = conn.execute("SELECT * FROM llm_usage WHERE id = ?", (usage_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_llm_usage(self, tenant_id: str = "", model_name: str = "",
                       start_date: str = "", end_date: str = "",
                       limit: int = 100) -> list[dict]:
        """获取LLM使用列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM llm_usage WHERE 1=1"
            params = []

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)
            if model_name:
                query += " AND model_name = ?"
                params.append(model_name)
            if start_date:
                query += " AND created_time >= ?"
                params.append(start_date)
            if end_date:
                query += " AND created_time <= ?"
                params.append(end_date)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_llm_usage_summary(self, tenant_id: str = "", start_date: str = "",
                               end_date: str = "") -> dict:
        """获取LLM使用汇总"""
        conn = self._get_connection()
        try:
            query = """SELECT
                          model_name,
                          COUNT(*) as request_count,
                          SUM(input_tokens) as total_input_tokens,
                          SUM(output_tokens) as total_output_tokens,
                          SUM(cost_usd) as total_cost,
                          AVG(latency_ms) as avg_latency
                       FROM llm_usage WHERE 1=1"""
            params = []

            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)
            if start_date:
                query += " AND created_time >= ?"
                params.append(start_date)
            if end_date:
                query += " AND created_time <= ?"
                params.append(end_date)

            query += " GROUP BY model_name"

            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    # ==================== Prompt 管理 ====================

    def create_prompt(self, agent_name: str, template: str, version: str = "v1",
                      description: str = "", variables: list = None,
                      created_by: str = "") -> dict:
        """创建Prompt"""
        import json
        prompt_id = f"prompt_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            # 设为当前版本
            conn.execute("UPDATE prompts SET is_current = 0 WHERE agent_name = ?", (agent_name,))

            conn.execute(
                """INSERT INTO prompts
                   (id, agent_name, version, template, variables, description,
                    status, is_current, created_by, created_time, updated_time)
                   VALUES (?, ?, ?, ?, ?, ?, 'active', 1, ?, ?, ?)""",
                (prompt_id, agent_name, version, template,
                 json.dumps(variables or []), description,
                 created_by, now, now)
            )
            conn.commit()
            return self.get_prompt(prompt_id)
        finally:
            conn.close()

    def get_prompt(self, prompt_id: str) -> Optional[dict]:
        """获取单个Prompt"""
        conn = self._get_connection()
        try:
            row = conn.execute("SELECT * FROM prompts WHERE id = ?", (prompt_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_current_prompt(self, agent_name: str) -> Optional[dict]:
        """获取Agent当前版本的Prompt"""
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM prompts WHERE agent_name = ? AND is_current = 1",
                (agent_name,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_prompts(self, agent_name: str = "", include_history: bool = True) -> list[dict]:
        """获取Prompt列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM prompts WHERE 1=1"
            params = []

            if agent_name:
                query += " AND agent_name = ?"
                params.append(agent_name)
            if not include_history:
                query += " AND is_current = 1"

            query += " ORDER BY created_time DESC"

            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def update_prompt(self, prompt_id: str, template: str = "",
                      description: str = "") -> dict:
        """更新Prompt"""
        conn = self._get_connection()
        try:
            now = datetime.now().isoformat()
            kwargs = {"updated_time": now}
            if template:
                kwargs["template"] = template
            if description:
                kwargs["description"] = description

            sets = ", ".join(f"{k} = ?" for k in kwargs)
            values = list(kwargs.values()) + [prompt_id]

            conn.execute(f"UPDATE prompts SET {sets} WHERE id = ?", values)
            conn.commit()
            return self.get_prompt(prompt_id)
        finally:
            conn.close()

    def rollback_prompt(self, prompt_id: str) -> dict:
        """回滚到指定版本"""
        conn = self._get_connection()
        try:
            prompt = conn.execute("SELECT * FROM prompts WHERE id = ?", (prompt_id,)).fetchone()
            if not prompt:
                raise ValueError("Prompt not found")

            # 将该版本设为当前版本
            conn.execute("UPDATE prompts SET is_current = 0 WHERE agent_name = ?", (prompt["agent_name"],))
            conn.execute("UPDATE prompts SET is_current = 1, updated_time = ? WHERE id = ?",
                         (datetime.now().isoformat(), prompt_id))
            conn.commit()
            return self.get_prompt(prompt_id)
        finally:
            conn.close()

    def delete_prompt(self, prompt_id: str) -> bool:
        """删除Prompt"""
        conn = self._get_connection()
        try:
            conn.execute("DELETE FROM prompts WHERE id = ?", (prompt_id,))
            conn.commit()
            return True
        finally:
            conn.close()

    # ==================== Evaluation ====================

    def create_evaluation(self, agent_name: str, input_text: str = "",
                          output_text: str = "", score: float = 0.0,
                          scoring_type: str = "manual", feedback: str = "",
                          evaluated_by: str = "", trace_id: str = "",
                          user_id: str = "", tenant_id: str = "") -> dict:
        """创建评估记录"""
        eval_id = f"eval_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO evaluation_records
                   (id, agent_name, trace_id, user_id, tenant_id, input_text, output_text,
                    score, scoring_type, feedback, evaluated_by, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (eval_id, agent_name, trace_id, user_id, tenant_id, input_text, output_text,
                 score, scoring_type, feedback, evaluated_by, now)
            )
            conn.commit()
            return self.get_evaluation(eval_id)
        finally:
            conn.close()

    def get_evaluation(self, eval_id: str) -> Optional[dict]:
        """获取单个评估"""
        conn = self._get_connection()
        try:
            row = conn.execute("SELECT * FROM evaluation_records WHERE id = ?", (eval_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_evaluations(self, agent_name: str = "", scoring_type: str = "",
                          tenant_id: str = "", start_date: str = "",
                          end_date: str = "", limit: int = 50) -> list[dict]:
        """获取评估列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM evaluation_records WHERE 1=1"
            params = []

            if agent_name:
                query += " AND agent_name = ?"
                params.append(agent_name)
            if scoring_type:
                query += " AND scoring_type = ?"
                params.append(scoring_type)
            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)
            if start_date:
                query += " AND created_time >= ?"
                params.append(start_date)
            if end_date:
                query += " AND created_time <= ?"
                params.append(end_date)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_evaluation_stats(self, agent_name: str = "", tenant_id: str = "") -> dict:
        """获取评估统计"""
        conn = self._get_connection()
        try:
            query = """SELECT
                          agent_name,
                          COUNT(*) as total_evaluations,
                          AVG(score) as avg_score,
                          MIN(score) as min_score,
                          MAX(score) as max_score,
                          SUM(CASE WHEN scoring_type = 'manual' THEN 1 ELSE 0 END) as manual_count,
                          SUM(CASE WHEN scoring_type = 'llm_judge' THEN 1 ELSE 0 END) as llm_judge_count
                       FROM evaluation_records WHERE 1=1"""
            params = []

            if agent_name:
                query += " AND agent_name = ?"
                params.append(agent_name)
            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)

            query += " GROUP BY agent_name"

            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    # ==================== 审计日志 ====================

    def write_audit_log(self, user_id: str, action: str, resource_type: str = "",
                         resource_id: str = "", old_value: str = "",
                         new_value: str = "", tenant_id: str = "",
                         ip_address: str = "") -> None:
        """写入审计日志"""
        log_id = f"audit_{uuid.uuid4().hex[:12]}"
        now = datetime.now().isoformat()

        conn = self._get_connection()
        try:
            conn.execute(
                """INSERT INTO audit_logs
                   (id, user_id, tenant_id, action, resource_type, resource_id,
                    old_value, new_value, ip_address, created_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (log_id, user_id, tenant_id, action, resource_type, resource_id,
                 old_value, new_value, ip_address, now)
            )
            conn.commit()
        except Exception as e:
            logger.error(f"[AuditLog] 写入审计日志失败: {e}")
        finally:
            conn.close()

    def list_audit_logs(self, user_id: str = "", tenant_id: str = "",
                         action: str = "", start_date: str = "",
                         end_date: str = "", limit: int = 100) -> list[dict]:
        """获取审计日志列表"""
        conn = self._get_connection()
        try:
            query = "SELECT * FROM audit_logs WHERE 1=1"
            params = []

            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            if tenant_id:
                query += " AND tenant_id = ?"
                params.append(tenant_id)
            if action:
                query += " AND action = ?"
                params.append(action)
            if start_date:
                query += " AND created_time >= ?"
                params.append(start_date)
            if end_date:
                query += " AND created_time <= ?"
                params.append(end_date)

            query += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()


# 全局数据库实例
enterprise_db = EnterpriseDatabase()
