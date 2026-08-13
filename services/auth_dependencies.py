"""
FastAPI 认证依赖项
提供 get_current_user, require_permission 等装饰器
"""

from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional

from services.auth_service import AuthService
from database.enterprise_models import enterprise_db, Role
from app.logger import logger

# Bearer Token 认证
security = HTTPBearer(auto_error=False)


class CurrentUser:
    """当前用户信息"""
    def __init__(self, user_id: str, username: str, role: str, tenant_id: str,
                 permissions: list[str]):
        self.user_id = user_id
        self.username = username
        self.role = role
        self.tenant_id = tenant_id
        self.permissions = permissions

    def has_permission(self, permission: str) -> bool:
        """检查是否有指定权限"""
        return self.role == Role.ADMIN or permission in self.permissions

    def require_permission(self, permission: str):
        """要求指定权限，否则抛出异常"""
        if not self.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"权限不足，需要: {permission}"
            )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> CurrentUser:
    """
    获取当前认证用户

    如果没有 Token，返回默认访客用户（只读权限）
    """
    if not credentials:
        # 返回默认访客
        return CurrentUser(
            user_id="guest",
            username="guest",
            role="guest",
            tenant_id="tenant_default",
            permissions=["data:view", "report:view"],
        )

    token = credentials.credentials
    payload = AuthService.verify_access_token(token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 无效或已过期",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload["sub"]
    user = enterprise_db.get_user(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在",
        )

    permissions = enterprise_db.get_user_permissions(user_id)

    return CurrentUser(
        user_id=user["id"],
        username=user["username"],
        role=user["role"],
        tenant_id=user.get("tenant_id", "tenant_default"),
        permissions=permissions,
    )


async def require_auth(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """要求用户已认证（非访客）"""
    if current_user.user_id == "guest":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="请先登录",
        )
    return current_user


async def require_admin(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """要求管理员权限"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限",
        )
    return current_user


def require_permission_dependency(permission: str):
    """创建权限检查依赖项"""
    async def _check_permission(
        current_user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        current_user.require_permission(permission)
        return current_user
    return _check_permission


def get_tenant_id_from_user(current_user: CurrentUser) -> str:
    """从当前用户获取租户ID"""
    return current_user.tenant_id
