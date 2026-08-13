"""
MCP Gateway 安全模块
===================
- Token 加解密 (Fernet/AES)
- API Key 验证
- Rate Limiting
- 审计日志
"""

import os
import time
import hashlib
import logging
from datetime import datetime
from typing import Optional, Dict, Any

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

logger = logging.getLogger("mcp_security")


class TokenEncryption:
    """
    Token 加解密管理器

    使用 Fernet (AES-128-CBC + HMAC-SHA256) 对敏感数据进行加解密。
    密钥派生自环境变量 MCP_ENCRYPTION_KEY，若不存在则自动生成（仅用于开发）。
    """

    def __init__(self, encryption_key: Optional[str] = None):
        self._fernet = self._init_fernet(encryption_key)

    def _init_fernet(self, key: Optional[str] = None) -> Fernet:
        """初始化 Fernet 加密器"""
        if key:
            key_bytes = self._derive_key(key.encode())
            return Fernet(key_bytes)

        # 从环境变量获取
        env_key = os.environ.get("MCP_ENCRYPTION_KEY", "")
        if env_key:
            key_bytes = self._derive_key(env_key.encode())
            return Fernet(key_bytes)

        # 自动生成（仅开发模式）
        logger.warning("[MCP Security] MCP_ENCRYPTION_KEY 未设置，使用临时密钥（仅开发模式）")
        return Fernet(Fernet.generate_key())

    def _derive_key(self, password: bytes) -> bytes:
        """从密码派生 Fernet 密钥"""
        salt = b"mcp_gateway_salt_2024"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100_000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password))

    def encrypt(self, data: str) -> str:
        """加密数据"""
        encrypted = self._fernet.encrypt(data.encode())
        return encrypted.decode()

    def decrypt(self, encrypted_data: str) -> Optional[str]:
        """解密数据"""
        try:
            decrypted = self._fernet.decrypt(encrypted_data.encode())
            return decrypted.decode()
        except Exception as e:
            logger.error(f"[MCP Security] 解密失败: {e}")
            return None


class RateLimiter:
    """
    简单的内存级速率限制器

    基于令牌桶算法，支持 per-platform / per-key 限制。
    生产环境建议替换为 Redis 实现。
    """

    def __init__(self, max_requests: int = 100, time_window: int = 60):
        self.max_requests = max_requests
        self.time_window = time_window
        self._requests: Dict[str, list] = {}

    def is_allowed(self, key: str) -> bool:
        """检查是否允许请求"""
        now = time.time()
        if key not in self._requests:
            self._requests[key] = []

        # 清理过期记录
        self._requests[key] = [
            t for t in self._requests[key] if now - t < self.time_window
        ]

        if len(self._requests[key]) >= self.max_requests:
            return False

        self._requests[key].append(now)
        return True

    def reset(self, key: str = ""):
        """重置限制"""
        if key:
            self._requests.pop(key, None)
        else:
            self._requests.clear()


class AuditLogger:
    """
    MCP 审计日志

    记录所有敏感操作：工具调用、授权、数据同步等。
    """

    def __init__(self, log_dir: str = "logs/audit"):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)

    def log_event(
        self,
        event_type: str,
        action: str,
        user: str = "system",
        platform: str = "",
        details: Optional[Dict[str, Any]] = None,
        status: str = "success",
    ):
        """记录审计事件"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "action": action,
            "user": user,
            "platform": platform,
            "status": status,
            "details": details or {},
        }

        # 写入日志
        log_file = os.path.join(
            self.log_dir,
            f"audit_{datetime.now().strftime('%Y%m%d')}.log"
        )
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"{log_entry}\n")

        logger.info(f"[Audit] {event_type}: {action} ({status}) - {user}@{platform}")

        return log_entry


# 全局实例
token_encryption = TokenEncryption()
rate_limiter = RateLimiter()
audit_logger = AuditLogger()


def verify_api_key(api_key: str) -> bool:
    """
    验证 API Key

    支持两种模式：
    1. 环境变量 MCP_API_KEY（生产模式）
    2. 默认开发模式 key
    """
    valid_keys = os.environ.get("MCP_API_KEYS", "").split(",")
    valid_keys = [k.strip() for k in valid_keys if k.strip()]

    if not valid_keys:
        # 开发模式
        valid_keys = ["dev-mcp-key-2024"]

    return api_key in valid_keys


def hash_sensitive_data(data: str) -> str:
    """对敏感数据进行哈希处理（用于日志记录）"""
    return hashlib.sha256(data.encode()).hexdigest()[:16]