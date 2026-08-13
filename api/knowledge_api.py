"""
Knowledge Center API - 知识库管理接口
"""

import uuid

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
from typing import Optional

from services.knowledge_manager import knowledge_manager
from app.logger import logger

router = APIRouter(prefix="/knowledge", tags=["知识库"])


# ==================== 请求/响应模型 ====================

class CreateKBRequest(BaseModel):
    name: str = Field(..., description="知识库名称")
    description: str = Field(default="", description="知识库描述")

class SearchRequest(BaseModel):
    query: str = Field(..., description="搜索查询")
    top_k: int = Field(default=5, ge=1, le=20, description="返回数量")


# ==================== 知识库管理 ====================

@router.get(
    "/bases",
    summary="获取知识库列表",
)
async def list_knowledge_bases():
    """获取所有知识库"""
    return knowledge_manager.list_knowledge_bases()


@router.post(
    "/bases",
    summary="创建知识库",
)
async def create_knowledge_base(request: CreateKBRequest):
    """创建新的知识库"""
    try:
        return knowledge_manager.create_knowledge_base(
            name=request.name.strip(),
            description=request.description.strip(),
        )
    except Exception as e:
        logger.error(f"[Knowledge] 创建失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")


@router.delete(
    "/bases/{kb_id}",
    summary="删除知识库",
)
async def delete_knowledge_base(kb_id: str):
    """删除知识库及其所有文档"""
    try:
        return knowledge_manager.delete_knowledge_base(kb_id)
    except Exception as e:
        logger.error(f"[Knowledge] 删除失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


# ==================== 文档管理 ====================

@router.post(
    "/bases/{kb_id}/documents/upload",
    summary="上传文档到知识库",
    description="支持 PDF、Word、Excel、TXT、Markdown 等格式",
)
async def upload_document(
    kb_id: str,
    file: UploadFile = File(...),
):
    """上传文档到指定知识库"""
    if not file:
        raise HTTPException(status_code=400, detail="请上传文件")

    filename = file.filename or "unknown"
    ext = filename.lower().split(".")[-1] if "." in filename else ""

    # 检查支持的格式
    supported_extensions = {
        "pdf", "docx", "doc", "xlsx", "xls", "csv",
        "txt", "md", "json",
    }
    if ext not in supported_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: .{ext}。支持: {', '.join(supported_extensions)}",
        )

    try:
        content = await file.read()
        result = knowledge_manager.upload_document(
            kb_id=kb_id,
            file_name=filename,
            file_content=content,
        )
        if result["code"] != 0:
            raise HTTPException(status_code=500, detail=result.get("message", "上传失败"))
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[Knowledge] 上传失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@router.get(
    "/bases/{kb_id}/documents",
    summary="获取知识库文档列表",
)
async def list_documents(kb_id: str):
    """获取指定知识库的所有文档"""
    return knowledge_manager.list_documents(kb_id)


@router.delete(
    "/bases/{kb_id}/documents/{doc_id}",
    summary="删除文档",
)
async def delete_document(kb_id: str, doc_id: str):
    """删除知识库中的某个文档"""
    try:
        return knowledge_manager.delete_document(doc_id)
    except Exception as e:
        logger.error(f"[Knowledge] 删除文档失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


# ==================== 知识搜索 ====================

@router.post(
    "/bases/{kb_id}/search",
    summary="搜索知识库",
    description="根据查询文本搜索相关知识片段",
)
async def search_knowledge(kb_id: str, request: SearchRequest):
    """搜索知识库"""
    try:
        return knowledge_manager.search_knowledge(
            kb_id=kb_id,
            query=request.query.strip(),
            top_k=request.top_k,
        )
    except Exception as e:
        logger.error(f"[Knowledge] 搜索失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


# ==================== 支持的文件格式 ====================

@router.get(
    "/supported-formats",
    summary="获取支持的文件格式",
)
async def get_supported_formats():
    """获取支持上传的文件格式列表"""
    return {
        "code": 0,
        "data": [
            {"extension": "pdf", "name": "PDF 文档", "max_size_mb": 50},
            {"extension": "docx", "name": "Word 文档", "max_size_mb": 30},
            {"extension": "xlsx", "name": "Excel 表格", "max_size_mb": 20},
            {"extension": "csv", "name": "CSV 文件", "max_size_mb": 20},
            {"extension": "txt", "name": "文本文件", "max_size_mb": 10},
            {"extension": "md", "name": "Markdown", "max_size_mb": 10},
        ],
    }
