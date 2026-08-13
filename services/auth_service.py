"""
认证服务 - auth_service.py

提供 JWT Token 生成和验证
"""

from datetime import datetime, timedelta
from typing import Optional
import jwt
import uuid

from app.config import settings
from app.logger import logger
from database.enterprise_models import enterprise_db


# JWT 配置
JWT_SECRET = getattr(settings, "jwt_secret", "ai-commerce-agent-secret-key-2026")
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_EXPIRE = timedelta(hours=24)  # 24小时
JWT_REFRESH_TOKEN_EXPIRE = timedelta(days=7)   # 7天


class AuthService:
    """认证服务"""

    @staticmethod
    def create_access_token(user_id: str, username: str, role: str, tenant_id: str) -> str:
        """创建访问令牌"""
        now = datetime.utcnow()
        payload = {
            "sub": user_id,
            "username": username,
            "role": role,
            "tenant_id": tenant_id,
            "token_type": "access",
            "iat": now,
            "exp": now + JWT_ACCESS_TOKEN_EXPIRE,
            "jti": str(uuid.uuid4()),
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        return token

    @staticmethod
    def create_refresh_token(user_id: str) -> str:
        """创建刷新令牌"""
        now = datetime.utcnow()
        payload = {
            "sub": user_id,
            "token_type": "refresh",
            "iat": now,
            "exp": now + JWT_REFRESH_TOKEN_EXPIRE,
            "jti": str(uuid.uuid4()),
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        return token

    @staticmethod
    def decode_token(token: str) -> Optional[dict]:
        """解码并验证令牌"""
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("[AuthService] Token 已过期")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"[AuthService] Token 无效: {e}")
            return None

    @staticmethod
    def verify_access_token(token: str) -> Optional[dict]:
        """验证访问令牌"""
        payload = AuthService.decode_token(token)
        if not payload:
            return None

        if payload.get("token_type") != "access":
            return None

        # 检查用户是否存在且活跃
        user = enterprise_db.get_user(payload["sub"])
        if not user or user["status"] != "active":
            return None

        return payload

    @staticmethod
    def login(username: str, password: str) -> Optional[dict]:
        """用户登录"""
        user = enterprise_db.authenticate_user(username, password)
        if not user:
            logger.warning(f"[AuthService] 登录失败: {username}")
            return None

        # 检查用户权限
        permissions = enterprise_db.get_user_permissions(user["id"])

        access_token = AuthService.create_access_token(
            user_id=user["id"],
            username=user["username"],
            role=user["role"],
            tenant_id=user.get("tenant_id", "tenant_default"),
        )

        refresh_token = AuthService.create_refresh_token(user["id"])

        logger.info(f"[AuthService] 用户登录成功: {username}, 角色: {user['role']}")

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": int(JWT_ACCESS_TOKEN_EXPIRE.total_seconds()),
            "user": {
                "id": user["id"],
                "username": user["username"],
                "real_name": user.get("real_name", ""),
                "role": user["role"],
                "tenant_id": user.get("tenant_id", ""),
                "permissions": permissions,
            },
        }

    @staticmethod
    def refresh_access_token(refresh_token: str) -> Optional[dict]:
        """刷新访问令牌"""
        payload = AuthService.decode_token(refresh_token)
        if not payload or payload.get("token_type") != "refresh":
            return None

        user = enterprise_db.get_user(payload["sub"])
        if not user or user["status"] != "active":
            return None

        new_access_token = AuthService.create_access_token(
            user_id=user["id"],
            username=user["username"],
            role=user["role"],
            tenant_id=user.get("tenant_id", "tenant_default"),
        )

        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "expires_in": int(JWT_ACCESS_TOKEN_EXPIRE.total_seconds()),
        }
