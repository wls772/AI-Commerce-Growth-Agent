"""
Model Center API - 模型配置中心接口
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from services.model_manager import model_manager
from services.llm_service import llm_service
from app.logger import logger

router = APIRouter(prefix="/model-center", tags=["模型中心"])


# ==================== 请求/响应模型 ====================

class CreateModelRequest(BaseModel):
    name: str = Field(..., description="模型名称（用户可见）")
    provider: str = Field(..., description="提供商: deepseek/qwen/zhipu/openai/anthropic/custom")
    model_name: str = Field(..., description="模型标识名")
    api_key: str = Field(default="", description="API Key")
    base_url: str = Field(default="", description="API Base URL")
    temperature: float = Field(default=0.3, ge=0, le=2, description="温度参数")
    max_tokens: int = Field(default=4096, ge=1, le=128000, description="最大 Token 数")


class UpdateModelRequest(BaseModel):
    name: Optional[str] = None
    provider: Optional[str] = None
    model_name: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: Optional[float] = Field(default=None, ge=0, le=2)
    max_tokens: Optional[int] = Field(default=None, ge=1, le=128000)


# ==================== 提供商列表 ====================

@router.get(
    "/providers",
    summary="获取支持的模型提供商",
)
async def list_providers():
    """获取所有支持的模型提供商和可用模型列表"""
    return model_manager.list_providers()


# ==================== 模型配置 CRUD ====================

@router.get(
    "/models",
    summary="获取模型配置列表",
)
async def list_models():
    """获取所有已配置的模型"""
    return model_manager.list_models()


@router.get(
    "/models/{config_id}",
    summary="获取单个模型配置",
)
async def get_model(config_id: str):
    """获取单个模型配置详情"""
    result = model_manager.get_model(config_id)
    if result["code"] != 0:
        raise HTTPException(status_code=404, detail=result.get("message", "不存在"))
    return result


@router.post(
    "/models",
    summary="创建模型配置",
)
async def create_model(request: CreateModelRequest):
    """创建新的模型配置"""
    try:
        result = model_manager.create_model(
            name=request.name.strip(),
            provider=request.provider,
            model_name=request.model_name.strip(),
            api_key=request.api_key.strip(),
            base_url=request.base_url.strip(),
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        if result["code"] == 0:
            llm_service.reload_config()
        return result
    except Exception as e:
        logger.error(f"[ModelCenter] 创建失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")


@router.put(
    "/models/{config_id}",
    summary="更新模型配置",
)
async def update_model(config_id: str, request: UpdateModelRequest):
    """更新模型配置"""
    try:
        incoming_key = request.api_key.strip() if request.api_key else None
        logger.info(f"[ModelCenter] 更新模型 {config_id}: key_present={incoming_key is not None and incoming_key != ''}, key_len={len(incoming_key) if incoming_key else 0}")
        result = model_manager.update_model(
            config_id=config_id,
            name=request.name.strip() if request.name else None,
            provider=request.provider.strip() if request.provider else None,
            model_name=request.model_name.strip() if request.model_name else None,
            api_key=incoming_key,
            base_url=request.base_url.strip() if request.base_url else None,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        if result["code"] == 0:
            llm_service.reload_config()
        if result["code"] != 0:
            raise HTTPException(status_code=404, detail=result.get("message", "更新失败"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[ModelCenter] 更新失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")


@router.delete(
    "/models/{config_id}",
    summary="删除模型配置",
)
async def delete_model(config_id: str):
    """删除模型配置"""
    try:
        result = model_manager.delete_model(config_id)
        if result["code"] == 0:
            llm_service.reload_config()
        return result
    except Exception as e:
        logger.error(f"[ModelCenter] 删除失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


# ==================== 默认模型 ====================

@router.post(
    "/models/{config_id}/set-default",
    summary="设置默认模型",
)
async def set_default_model(config_id: str):
    """设置默认使用的模型"""
    try:
        result = model_manager.set_default(config_id)
        if result["code"] == 0:
            llm_service.reload_config()
        return result
    except Exception as e:
        logger.error(f"[ModelCenter] 设置默认失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"设置失败: {str(e)}")


@router.get(
    "/models/default",
    summary="获取默认模型",
)
async def get_default_model():
    """获取当前默认模型"""
    result = model_manager.get_default()
    if result["code"] != 0:
        raise HTTPException(status_code=404, detail=result.get("message", "未配置"))
    return result


# ==================== 测试连接 ====================

@router.post(
    "/models/{config_id}/test",
    summary="测试模型连接",
)
async def test_connection(config_id: str):
    """测试模型 API 连接是否正常"""
    try:
        result = model_manager.test_connection(config_id)
        return result
    except Exception as e:
        logger.error(f"[ModelCenter] 测试失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"测试失败: {str(e)}")


# ==================== 服务状态 ====================

@router.get(
    "/service-status",
    summary="获取 LLM 服务状态",
)
async def get_service_status():
    """获取当前 LLM 服务的运行状态和使用的模型配置"""
    return llm_service.get_service_status()


@router.post(
    "/reload",
    summary="重新加载模型配置",
)
async def reload_config():
    """强制重新加载模型中心的默认配置到 LLM 服务"""
    try:
        llm_service.reload_config()
        return {"code": 0, "message": "模型配置已重新加载", "data": llm_service.get_service_status()}
    except Exception as e:
        logger.error(f"[ModelCenter] 重载失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"重载失败: {str(e)}")
