"""
Copilot API - AI Copilot 对话接口
支持：流式对话（SSE）、普通对话、会话管理、历史记录
"""

import json
import time
import uuid
from typing import AsyncIterator, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from services.copilot_service import copilot_service
from app.logger import logger

router = APIRouter(prefix="/copilot", tags=["AI Copilot"])


# ==================== 请求/响应模型 ====================

class ChatRequest(BaseModel):
    user_query: str
    session_id: Optional[str] = None
    user_id: str = "anonymous"


class ChatResponse(BaseModel):
    session_id: str
    task_type: str
    agents_used: list[str]
    execution_time_ms: int
    final_report: str
    report_summary: str
    sales_result: Optional[dict] = None
    user_result: Optional[dict] = None
    strategy_result: Optional[dict] = None
    competitive_result: Optional[dict] = None
    advertising_result: Optional[dict] = None


class SessionCreateRequest(BaseModel):
    user_id: str = "anonymous"
    title: str = ""


class SessionUpdateRequest(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None


# ==================== 流式对话 ====================

@router.post(
    "/chat/stream",
    summary="流式对话",
    description="SSE 流式输出，实时返回 Agent 执行过程和 token",
)
async def chat_stream(request: ChatRequest):
    """
    流式对话接口

    返回 SSE 事件流：
    - session_start: 会话开始
    - agent_start: Agent 开始执行
    - agent_end: Agent 执行完成
    - token: 输出 token
    - partial: 部分输出
    - done: 完成
    - error: 错误
    """
    if not request.user_query or not request.user_query.strip():
        raise HTTPException(status_code=400, detail="用户查询不能为空")

    async def event_generator() -> AsyncIterator[str]:
        try:
            async for event in copilot_service.chat_streaming(
                user_query=request.user_query.strip(),
                session_id=request.session_id,
                user_id=request.user_id,
            ):
                # SSE 格式
                event_type = event.get("type", "message")
                data = json.dumps(event, ensure_ascii=False)
                yield f"event: {event_type}\ndata: {data}\n\n"

        except Exception as e:
            error_event = json.dumps({
                "type": "error",
                "error": str(e),
            }, ensure_ascii=False)
            yield f"event: error\ndata: {error_event}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ==================== 普通对话 ====================

@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="普通对话",
    description="同步对话接口，适用于不需要流式输出的场景",
)
async def chat(request: ChatRequest) -> ChatResponse:
    """普通对话接口"""
    if not request.user_query or not request.user_query.strip():
        raise HTTPException(status_code=400, detail="用户查询不能为空")

    try:
        result = copilot_service.chat(
            user_query=request.user_query.strip(),
            session_id=request.session_id,
            user_id=request.user_id,
        )
        return ChatResponse(**result)
    except Exception as e:
        logger.error(f"[CopilotAPI] 对话失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 会话管理 ====================

@router.post(
    "/sessions",
    summary="创建会话",
)
async def create_session(request: SessionCreateRequest):
    """创建新会话"""
    session = copilot_service.create_session(
        user_id=request.user_id,
        title=request.title,
    )
    return {"code": 0, "data": session}


@router.get(
    "/sessions",
    summary="获取会话列表",
)
async def list_sessions(
    user_id: str = "anonymous",
    limit: int = 20,
):
    """获取会话列表"""
    sessions = copilot_service.list_sessions(user_id, limit)
    return {"code": 0, "data": sessions}


@router.get(
    "/sessions/{session_id}",
    summary="获取会话详情",
)
async def get_session(session_id: str):
    """获取会话详情（含消息历史）"""
    session = copilot_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"code": 0, "data": session}


@router.put(
    "/sessions/{session_id}",
    summary="更新会话",
)
async def update_session(
    session_id: str,
    request: SessionUpdateRequest,
):
    """更新会话信息"""
    copilot_service.db.update_session(
        session_id,
        title=request.title,
        status=request.status,
    )
    return {"code": 0, "message": "更新成功"}


@router.delete(
    "/sessions/{session_id}",
    summary="删除会话",
)
async def delete_session(session_id: str):
    """删除会话"""
    copilot_service.delete_session(session_id)
    return {"code": 0, "message": "删除成功"}


# ==================== 消息历史 ====================

@router.get(
    "/sessions/{session_id}/messages",
    summary="获取会话消息",
)
async def get_messages(
    session_id: str,
    limit: int = 50,
):
    """获取会话消息历史"""
    messages = copilot_service.db.get_messages(session_id, limit)
    return {"code": 0, "data": messages}


# ==================== 快捷问题 ====================

@router.get(
    "/quick-questions",
    summary="获取快捷问题",
)
async def get_quick_questions():
    """获取预设快捷问题"""
    questions = copilot_service.get_quick_questions()
    return {"code": 0, "data": questions}


# ==================== 统计信息 ====================

@router.get(
    "/stats",
    summary="获取 Copilot 统计",
)
async def get_stats(user_id: str = "anonymous"):
    """获取 Copilot 使用统计"""
    stats = copilot_service.get_stats(user_id)
    return {"code": 0, "data": stats}
