"""
认证与用户管理 API - auth_api.py

提供：
- 用户登录/登出
- 用户管理 CRUD
- 角色权限管理
- 租户管理
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from services.auth_service import AuthService
from services.auth_dependencies import (
    CurrentUser,
    get_current_user,
    require_auth,
    require_admin,
    require_permission_dependency,
)
from database.enterprise_models import enterprise_db, Role, Permission
from app.logger import logger

router = APIRouter(prefix="/auth", tags=["认证与用户管理"])


# ==================== 请求/响应模型 ====================

class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict


class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str = "operator"
    real_name: str = ""
    email: str = ""
    tenant_id: str = "tenant_default"


class UpdateUserRequest(BaseModel):
    real_name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class CreateTenantRequest(BaseModel):
    name: str
    description: str = ""


class UpdateRolePermissionsRequest(BaseModel):
    permission_codes: List[str]


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ApiResponse(BaseModel):
    code: int = 0
    message: str = "success"
    data: Optional[dict] = None
    timestamp: str = ""

    @classmethod
    def success(cls, data=None, message: str = "success") -> "ApiResponse":
        return cls(
            code=0,
            message=message,
            data=data,
            timestamp=datetime.now().isoformat(),
        )

    @classmethod
    def error(cls, message: str = "error", code: int = -1) -> "ApiResponse":
        return cls(
            code=code,
            message=message,
            timestamp=datetime.now().isoformat(),
        )


def _success(data=None, message: str = "success"):
    return ApiResponse.success(data=data, message=message).model_dump()


def _error(message: str, code: int = -1):
    return ApiResponse.error(message=message, code=code).model_dump()


# ==================== 认证接口 ====================

@router.post("/login", response_model=dict)
async def login(request: LoginRequest):
    """
    用户登录

    返回 JWT Token 和用户信息
    默认账号: admin/admin123, operator/operator123, analyst/analyst123
    """
    result = AuthService.login(request.username, request.password)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    # 写入审计日志
    enterprise_db.write_audit_log(
        user_id=result["user"]["id"],
        action="login",
        tenant_id=result["user"]["tenant_id"],
    )

    return _success(result, "登录成功")


@router.post("/refresh", response_model=dict)
async def refresh_token(request: RefreshTokenRequest):
    """刷新访问令牌"""
    result = AuthService.refresh_access_token(request.refresh_token)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh Token 无效或已过期",
        )
    return _success(result, "Token 刷新成功")


@router.get("/me", response_model=dict)
async def get_current_user_info(
    current_user: CurrentUser = Depends(get_current_user),
):
    """获取当前用户信息"""
    user = enterprise_db.get_user(current_user.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    permissions = enterprise_db.get_user_permissions(current_user.user_id)

    # 不返回密码哈希
    user_data = {
        "id": user["id"],
        "username": user["username"],
        "real_name": user.get("real_name", ""),
        "email": user.get("email", ""),
        "role": user["role"],
        "tenant_id": user.get("tenant_id", ""),
        "status": user["status"],
        "permissions": permissions,
        "last_login": user.get("last_login", ""),
    }

    return _success(user_data)


@router.post("/change-password", response_model=dict)
async def change_password(
    request: ChangePasswordRequest,
    current_user: CurrentUser = Depends(require_auth),
):
    """修改密码"""
    user = enterprise_db.get_user(current_user.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    # 验证旧密码
    from database.enterprise_models import EnterpriseDatabase
    if not EnterpriseDatabase._verify_password(request.old_password, user["password_hash"]):
        raise HTTPException(status_code=400, detail="旧密码错误")

    # 更新密码
    new_hash = EnterpriseDatabase._hash_password(request.new_password)
    enterprise_db.update_user(current_user.user_id, password_hash=new_hash)

    # 写入审计日志
    enterprise_db.write_audit_log(
        user_id=current_user.user_id,
        action="change_password",
        tenant_id=current_user.tenant_id,
    )

    return _success(message="密码修改成功")


# ==================== 用户管理 ====================

@router.get("/users", response_model=dict)
async def list_users(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_USERS)),
    tenant_id: str = "",
    role: str = "",
    status_filter: str = "",
    limit: int = 50,
):
    """用户列表"""
    users = enterprise_db.list_users(
        tenant_id=tenant_id or current_user.tenant_id,
        role=role,
        status=status_filter,
        limit=limit,
    )
    # 移除密码哈希
    for u in users:
        u.pop("password_hash", None)

    return _success({
        "users": users,
        "total": len(users),
    })


@router.post("/users", response_model=dict)
async def create_user(
    request: CreateUserRequest,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_USERS)),
):
    """创建用户"""
    # 检查用户名是否存在
    existing = enterprise_db.get_user_by_username(request.username)
    if existing:
        raise HTTPException(status_code=400, detail="用户名已存在")

    # 验证角色
    valid_roles = [Role.ADMIN, Role.MANAGER, Role.OPERATOR, Role.ANALYST]
    if request.role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"无效的角色: {request.role}")

    user = enterprise_db.create_user(
        username=request.username,
        password=request.password,
        role=request.role,
        tenant_id=request.tenant_id or current_user.tenant_id,
        real_name=request.real_name,
        email=request.email,
    )

    # 移除密码哈希
    if user:
        user.pop("password_hash", None)

    # 写入审计日志
    enterprise_db.write_audit_log(
        user_id=current_user.user_id,
        action="create_user",
        resource_type="user",
        resource_id=user["id"] if user else "",
        new_value=request.username,
        tenant_id=current_user.tenant_id,
    )

    return _success(user, "用户创建成功")


@router.put("/users/{user_id}", response_model=dict)
async def update_user(
    user_id: str,
    request: UpdateUserRequest,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_USERS)),
):
    """更新用户信息"""
    user = enterprise_db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    kwargs = {}
    if request.real_name is not None:
        kwargs["real_name"] = request.real_name
    if request.email is not None:
        kwargs["email"] = request.email
    if request.role is not None:
        kwargs["role"] = request.role
    if request.status is not None:
        kwargs["status"] = request.status

    if kwargs:
        updated = enterprise_db.update_user(user_id, **kwargs)
        if updated:
            updated.pop("password_hash", None)
            return _success(updated, "用户更新成功")

    return _success(user)


@router.delete("/users/{user_id}", response_model=dict)
async def delete_user(
    user_id: str,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_USERS)),
):
    """删除用户（软删除）"""
    if user_id == current_user.user_id:
        raise HTTPException(status_code=400, detail="不能删除自己")

    result = enterprise_db.delete_user(user_id)
    if result:
        # 写入审计日志
        enterprise_db.write_audit_log(
            user_id=current_user.user_id,
            action="delete_user",
            resource_type="user",
            resource_id=user_id,
            tenant_id=current_user.tenant_id,
        )
        return _success(message="用户已删除")

    raise HTTPException(status_code=404, detail="用户不存在")


# ==================== 角色权限管理 ====================

@router.get("/roles", response_model=dict)
async def list_roles(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_USERS)),
):
    """获取所有角色及其权限"""
    roles = enterprise_db.list_roles()
    return _success({"roles": roles})


@router.get("/permissions", response_model=dict)
async def list_permissions(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_USERS)),
):
    """获取所有权限列表"""
    permissions = enterprise_db.list_permissions()
    return _success({"permissions": permissions})


@router.put("/roles/{role_name}/permissions", response_model=dict)
async def update_role_permissions(
    role_name: str,
    request: UpdateRolePermissionsRequest,
    current_user: CurrentUser = Depends(require_admin),
):
    """更新角色权限"""
    valid_roles = [Role.ADMIN, Role.MANAGER, Role.OPERATOR, Role.ANALYST]
    if role_name not in valid_roles:
        raise HTTPException(status_code=400, detail=f"无效的角色: {role_name}")

    result = enterprise_db.update_role_permissions(role_name, request.permission_codes)
    if result:
        # 写入审计日志
        enterprise_db.write_audit_log(
            user_id=current_user.user_id,
            action="update_role_permissions",
            resource_type="role",
            resource_id=role_name,
            new_value=str(request.permission_codes),
            tenant_id=current_user.tenant_id,
        )
        return _success(message="角色权限更新成功")

    raise HTTPException(status_code=400, detail="角色权限更新失败")


# ==================== 租户管理 ====================

@router.get("/tenants", response_model=dict)
async def list_tenants(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_TENANTS)),
):
    """获取所有租户"""
    tenants = enterprise_db.list_tenants()
    return _success({"tenants": tenants})


@router.post("/tenants", response_model=dict)
async def create_tenant(
    request: CreateTenantRequest,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_TENANTS)),
):
    """创建租户"""
    tenant = enterprise_db.create_tenant(
        name=request.name,
        description=request.description,
    )

    # 写入审计日志
    enterprise_db.write_audit_log(
        user_id=current_user.user_id,
        action="create_tenant",
        resource_type="tenant",
        resource_id=tenant["id"] if tenant else "",
        new_value=request.name,
    )

    return _success(tenant, "租户创建成功")


@router.get("/tenants/{tenant_id}", response_model=dict)
async def get_tenant(
    tenant_id: str,
    current_user: CurrentUser = Depends(require_auth),
):
    """获取租户信息"""
    tenant = enterprise_db.get_tenant(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="租户不存在")
    return _success(tenant)


# ==================== 审计日志 ====================

@router.get("/audit-logs", response_model=dict)
async def list_audit_logs(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.VIEW_TRACES)),
    user_id: str = "",
    action: str = "",
    start_date: str = "",
    end_date: str = "",
    limit: int = 100,
):
    """获取审计日志"""
    logs = enterprise_db.list_audit_logs(
        user_id=user_id,
        tenant_id=current_user.tenant_id,
        action=action,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
    return _success({
        "logs": logs,
        "total": len(logs),
    })
