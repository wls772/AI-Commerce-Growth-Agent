"""
Agent 监控与 LLM 成本 API - agent_api.py

提供：
- Agent Trace 查询与统计
- LLM 使用记录与成本汇总
- Prompt 管理 CRUD
- Evaluation 评估记录
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from services.auth_dependencies import (
    CurrentUser,
    require_auth,
    require_permission_dependency,
)
from database.enterprise_models import enterprise_db, Permission
from app.logger import logger

router = APIRouter(tags=["Agent监控与成本"])


# ==================== 响应工具 ====================

def _success(data=None, message: str = "success"):
    return {
        "code": 0,
        "message": message,
        "data": data,
        "timestamp": datetime.now().isoformat(),
    }


def _error(message: str, code: int = -1):
    return {
        "code": code,
        "message": message,
        "data": None,
        "timestamp": datetime.now().isoformat(),
    }


# ==================== Agent Trace ====================

@router.get("/agents/traces")
async def list_agent_traces(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.VIEW_TRACES)),
    agent_name: str = Query(""),
    status: str = Query(""),
    user_id: str = Query(""),
    start_time: str = Query(""),
    end_time: str = Query(""),
    limit: int = Query(50, ge=1, le=200),
):
    """获取 Agent 执行轨迹列表"""
    traces = enterprise_db.list_traces(
        tenant_id=current_user.tenant_id,
        agent_name=agent_name,
        status=status,
        user_id=user_id,
        start_time=start_time,
        end_time=end_time,
        limit=limit,
    )
    return _success({
        "traces": traces,
        "total": len(traces),
    })


@router.get("/agents/traces/stats")
async def get_agent_trace_stats(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.VIEW_TRACES)),
    start_date: str = Query(""),
    end_date: str = Query(""),
):
    """获取 Agent 执行统计"""
    stats = enterprise_db.get_trace_stats(
        tenant_id=current_user.tenant_id,
        start_date=start_date,
        end_date=end_date,
    )

    # 获取按 Agent 分组的统计
    traces = enterprise_db.list_traces(
        tenant_id=current_user.tenant_id,
        start_time=start_date,
        end_time=end_date,
        limit=1000,
    )

    agent_stats = {}
    for trace in traces:
        agent = trace["agent_name"]
        if agent not in agent_stats:
            agent_stats[agent] = {
                "agent_name": agent,
                "total": 0,
                "success": 0,
                "failed": 0,
                "total_tokens": 0,
                "total_latency": 0,
            }
        agent_stats[agent]["total"] += 1
        if trace["status"] == "success":
            agent_stats[agent]["success"] += 1
        else:
            agent_stats[agent]["failed"] += 1
        agent_stats[agent]["total_tokens"] += trace.get("total_tokens", 0)
        agent_stats[agent]["total_latency"] += trace.get("latency_ms", 0)

    # 计算平均值
    for agent in agent_stats:
        s = agent_stats[agent]
        s["success_rate"] = round(s["success"] / s["total"] * 100, 1) if s["total"] > 0 else 0
        s["avg_latency_ms"] = round(s["total_latency"] / s["total"]) if s["total"] > 0 else 0
        del s["total_latency"]

    return _success({
        "summary": {
            "total_traces": stats.get("total_traces") or 0,
            "success_count": stats.get("success_count") or 0,
            "failed_count": stats.get("failed_count") or 0,
            "success_rate": round(
                (stats.get("success_count") or 0) / max(stats.get("total_traces") or 1, 1) * 100, 1
            ),
            "avg_latency_ms": round(stats.get("avg_latency") or 0),
            "total_tokens": stats.get("total_tokens") or 0,
        },
        "by_agent": list(agent_stats.values()),
    })


@router.get("/agents/traces/{trace_id}")
async def get_agent_trace(
    trace_id: str,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.VIEW_TRACES)),
):
    """获取单个 Trace 详情"""
    trace = enterprise_db.get_trace(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail="Trace 不存在")
    return _success(trace)


# ==================== LLM 成本管理 ====================

@router.get("/llm/usage")
async def list_llm_usage(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.VIEW_COSTS)),
    model_name: str = Query(""),
    start_date: str = Query(""),
    end_date: str = Query(""),
    limit: int = Query(100, ge=1, le=500),
):
    """获取 LLM 使用记录"""
    records = enterprise_db.list_llm_usage(
        tenant_id=current_user.tenant_id,
        model_name=model_name,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
    return _success({
        "records": records,
        "total": len(records),
    })


@router.get("/llm/usage/summary")
async def get_llm_usage_summary(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.VIEW_COSTS)),
    start_date: str = Query(""),
    end_date: str = Query(""),
):
    """获取 LLM 使用汇总"""
    summary = enterprise_db.get_llm_usage_summary(
        tenant_id=current_user.tenant_id,
        start_date=start_date,
        end_date=end_date,
    )

    total_cost = sum(s.get("total_cost", 0) or 0 for s in summary)
    total_tokens = sum(s.get("total_input_tokens", 0) + s.get("total_output_tokens", 0) for s in summary)
    total_requests = sum(s.get("request_count", 0) for s in summary)

    return _success({
        "by_model": summary,
        "totals": {
            "total_cost_usd": round(total_cost, 4),
            "total_tokens": total_tokens,
            "total_requests": total_requests,
        },
    })


# ==================== Prompt 管理 ====================

class CreatePromptRequest(BaseModel):
    agent_name: str
    template: str
    version: str = "v1"
    description: str = ""
    variables: List[str] = []


class UpdatePromptRequest(BaseModel):
    template: str = ""
    description: str = ""


@router.get("/prompts")
async def list_prompts(
    current_user: CurrentUser = Depends(require_auth),
    agent_name: str = Query(""),
    include_history: bool = Query(True),
):
    """获取 Prompt 列表"""
    prompts = enterprise_db.list_prompts(
        agent_name=agent_name,
        include_history=include_history,
    )
    return _success({
        "prompts": prompts,
        "total": len(prompts),
    })


@router.get("/prompts/current/{agent_name}")
async def get_current_prompt(
    agent_name: str,
    current_user: CurrentUser = Depends(require_auth),
):
    """获取 Agent 当前版本 Prompt"""
    prompt = enterprise_db.get_current_prompt(agent_name)
    if not prompt:
        return _success(None, "暂无 Prompt")
    return _success(prompt)


@router.post("/prompts")
async def create_prompt(
    request: CreatePromptRequest,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_PROMPTS)),
):
    """创建新版本 Prompt"""
    prompt = enterprise_db.create_prompt(
        agent_name=request.agent_name,
        template=request.template,
        version=request.version,
        description=request.description,
        variables=request.variables,
        created_by=current_user.user_id,
    )

    # 写入审计日志
    enterprise_db.write_audit_log(
        user_id=current_user.user_id,
        action="create_prompt",
        resource_type="prompt",
        resource_id=prompt["id"] if prompt else "",
        new_value=f"{request.agent_name} {request.version}",
        tenant_id=current_user.tenant_id,
    )

    return _success(prompt, "Prompt 创建成功")


@router.put("/prompts/{prompt_id}")
async def update_prompt(
    prompt_id: str,
    request: UpdatePromptRequest,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_PROMPTS)),
):
    """更新 Prompt"""
    prompt = enterprise_db.get_prompt(prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt 不存在")

    updated = enterprise_db.update_prompt(
        prompt_id,
        template=request.template or prompt["template"],
        description=request.description or prompt.get("description", ""),
    )
    return _success(updated, "Prompt 更新成功")


@router.post("/prompts/{prompt_id}/rollback")
async def rollback_prompt(
    prompt_id: str,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_PROMPTS)),
):
    """回滚到指定版本"""
    try:
        prompt = enterprise_db.rollback_prompt(prompt_id)

        # 写入审计日志
        enterprise_db.write_audit_log(
            user_id=current_user.user_id,
            action="rollback_prompt",
            resource_type="prompt",
            resource_id=prompt_id,
            tenant_id=current_user.tenant_id,
        )

        return _success(prompt, "Prompt 回滚成功")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/prompts/{prompt_id}")
async def delete_prompt(
    prompt_id: str,
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_PROMPTS)),
):
    """删除 Prompt"""
    result = enterprise_db.delete_prompt(prompt_id)
    if result:
        return _success(message="Prompt 删除成功")
    raise HTTPException(status_code=404, detail="Prompt 不存在")


# ==================== Evaluation ====================

class CreateEvaluationRequest(BaseModel):
    agent_name: str
    input_text: str = ""
    output_text: str = ""
    score: float = 0.0
    scoring_type: str = "manual"
    feedback: str = ""
    trace_id: str = ""


@router.get("/evaluations")
async def list_evaluations(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_EVALUATION)),
    agent_name: str = Query(""),
    scoring_type: str = Query(""),
    start_date: str = Query(""),
    end_date: str = Query(""),
    limit: int = Query(50, ge=1, le=200),
):
    """获取评估记录列表"""
    evaluations = enterprise_db.list_evaluations(
        agent_name=agent_name,
        scoring_type=scoring_type,
        tenant_id=current_user.tenant_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )
    return _success({
        "evaluations": evaluations,
        "total": len(evaluations),
    })


@router.get("/evaluations/stats")
async def get_evaluation_stats(
    current_user: CurrentUser = Depends(require_permission_dependency(Permission.MANAGE_EVALUATION)),
    agent_name: str = Query(""),
):
    """获取评估统计"""
    stats = enterprise_db.get_evaluation_stats(
        agent_name=agent_name,
        tenant_id=current_user.tenant_id,
    )
    return _success({"stats": stats})


@router.post("/evaluations")
async def create_evaluation(
    request: CreateEvaluationRequest,
    current_user: CurrentUser = Depends(require_auth),
):
    """创建评估记录"""
    evaluation = enterprise_db.create_evaluation(
        agent_name=request.agent_name,
        input_text=request.input_text,
        output_text=request.output_text,
        score=request.score,
        scoring_type=request.scoring_type,
        feedback=request.feedback,
        evaluated_by=current_user.user_id,
        trace_id=request.trace_id,
        user_id=current_user.user_id,
        tenant_id=current_user.tenant_id,
    )
    return _success(evaluation, "评估记录创建成功")
