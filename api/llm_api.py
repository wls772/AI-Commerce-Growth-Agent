"""
LLM API - 大语言模型增强接口
提供：
- AI 对话（真实 LLM + 智能模板双模式）
- LLM 服务状态查询
- AI 智能分析
"""

import time
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.llm_service import llm_service
from dashboard.metrics_service import MetricsService
from app.logger import logger

router = APIRouter(prefix="/llm", tags=["LLM 增强服务"])

metrics_service = MetricsService()


class ChatMessage(BaseModel):
    role: str = "user"
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    context: Optional[dict] = None


class ChatResponse(BaseModel):
    reply: str
    mode: str
    elapsed_ms: float


class AnalyzeRequest(BaseModel):
    question: str


class AnalyzeResponse(BaseModel):
    reply: str
    mode: str
    data_summary: Optional[dict] = None
    elapsed_ms: float


@router.get("/status")
async def get_llm_status():
    """获取 LLM 服务状态"""
    status = llm_service.get_service_status()
    return {
        "code": 0,
        "message": "success",
        "data": status,
        "timestamp": time.time(),
    }


@router.post("/chat")
async def llm_chat(request: ChatRequest):
    """
    AI 对话接口

    支持真实 LLM 调用或智能模板模式（自动降级）
    """
    start = time.time()

    try:
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        reply = llm_service.chat(messages)
        elapsed = round((time.time() - start) * 1000, 1)

        return ChatResponse(
            reply=reply,
            mode=llm_service.get_service_status().get("mode", "template"),
            elapsed_ms=elapsed,
        )
    except Exception as e:
        logger.error(f"[LLM API] 对话失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze")
async def llm_analyze(request: AnalyzeRequest):
    """
    AI 智能分析接口

    结合当前业务数据进行智能分析
    """
    start = time.time()

    try:
        # 获取当前业务数据
        overview = metrics_service.get_overview_metrics()
        insights = llm_service.generate_insights(overview)

        # 根据用户问题生成针对性回复
        analysis_data = {
            "overview": overview,
            "insights": insights,
            "question": request.question,
        }

        # 使用 LLM 生成分析回复
        messages = [
            {
                "role": "user",
                "content": f"用户提问: {request.question}\n\n当前业务数据: {__import__('json').dumps(overview, ensure_ascii=False)[:2000]}\n\n请给出专业分析和建议。",
            }
        ]

        try:
            reply = llm_service.chat(messages)
        except Exception:
            sales = overview.get("sales", {})
            ad = overview.get("advertising", {})
            reply = (
                f"根据当前数据分析：\n\n"
                f"📊 销售: GMV ¥{sales.get('gmv', 0):,.0f}，"
                f"订单 {sales.get('orders', 0):,} 笔，"
                f"客单价 ¥{sales.get('avg_order_value', 0):.0f}\n\n"
                f"📢 广告: ROI {ad.get('roi', 0):.1f}%，"
                f"CTR {ad.get('ctr', 0):.2f}%\n\n"
                f"关于「{request.question}」的建议：\n"
                f"1. 关注 GMV 变化趋势，当前为 {sales.get('gmv_change_pct', 0):+.1f}%\n"
                f"2. 优化广告投放效率，ROI 目标提升至 1.5+\n"
                f"3. 持续监控用户反馈，保持好评率在 80% 以上"
            )

        elapsed = round((time.time() - start) * 1000, 1)

        return AnalyzeResponse(
            reply=reply,
            mode=llm_service.get_service_status().get("mode", "template"),
            data_summary={
                "gmv": overview.get("sales", {}).get("gmv", 0),
                "orders": overview.get("sales", {}).get("orders", 0),
                "roi": overview.get("advertising", {}).get("roi", 0),
                "insights_count": len(insights),
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        logger.error(f"[LLM API] 分析失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))