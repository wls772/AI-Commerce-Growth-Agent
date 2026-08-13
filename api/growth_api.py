"""
Growth API - 自主增长系统接口

端点:
- POST /api/growth/plan           生成增长计划
- GET  /api/growth/plans           查看计划列表
- GET  /api/growth/plans/{id}      查看计划详情
- POST /api/growth/plan/{id}/execute 执行计划
- POST /api/growth/task/{id}/approve 审批任务
- GET  /api/growth/tasks           查看任务列表
- POST /api/growth/experiment/create 创建实验
- GET  /api/growth/experiments     查看实验列表
- GET  /api/growth/strategy/memory 查看策略记忆
- GET  /api/growth/approvals/pending 待审批列表
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from database.growth_models import growth_db
from states.growth_state import (
    create_initial_growth_state,
    PlanStatus, TaskStatus, ApprovalStatus,
    TriggerSource,
)
from agents.planner_agent import planner_agent_node
from agents.executor_agent import executor_agent_node
from agents.evaluator_agent import evaluator_agent_node, feedback_loop
from app.logger import logger

router = APIRouter(prefix="/growth", tags=["Growth"])


# ==================== Request Models ====================

class GeneratePlanRequest(BaseModel):
    """生成增长计划请求"""
    trigger_source: str = Query("manual", description="触发来源")
    trigger_query: str = Query("", description="触发查询/问题描述")
    insight_id: str = Query("", description="关联Insight ID")
    alert_id: str = Query("", description="关联Alert ID")
    insight_data: Optional[dict] = Query(None, description="Insight数据")
    insight_type: str = Query("", description="Insight类型")
    insight_level: str = Query("", description="Insight级别")


class ApproveTaskRequest(BaseModel):
    """审批任务请求"""
    approver: str = Query("", description="审批人")
    decision: str = Query("approved", description="决策: approved/rejected")
    comment: str = Query("", description="审批意见")


class CreateExperimentRequest(BaseModel):
    """创建实验请求"""
    experiment_name: str = Query(..., description="实验名称")
    hypothesis: str = Query("", description="假设")
    strategy: str = Query("", description="策略描述")
    metrics: list[str] = Query([], description="衡量指标")
    variant_a: dict = Query({}, description="A版本(对照组)")
    variant_b: dict = Query({}, description="B版本(实验组)")


class SearchStrategyRequest(BaseModel):
    """搜索策略记忆请求"""
    query: str = Query("", description="搜索关键词")
    strategy_type: str = Query("", description="策略类型")
    outcome: str = Query("", description="结果: success/failure")


# ==================== Response Helper ====================

def _success(data=None, message="success"):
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


# ==================== API Endpoints ====================

@router.post("/plan")
async def generate_growth_plan(request: GeneratePlanRequest):
    """
    生成增长计划

    根据 Insight 或用户查询，由 Planner Agent 生成可执行的增长计划
    """
    try:
        state = create_initial_growth_state(
            trigger_source=request.trigger_source,
            trigger_query=request.trigger_query,
            insight_id=request.insight_id,
            alert_id=request.alert_id,
        )

        # 填入 Insight 数据
        if request.insight_data:
            state["insight_data"] = request.insight_data
            state["insight_type"] = request.insight_type
            state["insight_level"] = request.insight_level
            state["insight_reason"] = request.insight_data.get("reason", "")

        # 运行 Planner Agent
        result_state = planner_agent_node(state)

        if result_state.get("error"):
            return _error(result_state["error"])

        growth_plan = result_state.get("growth_plan", {})
        return _success({
            "plan_id": result_state.get("plan_id"),
            "plan": growth_plan,
            "approval_required": result_state.get("approval_required", False),
            "approval_status": result_state.get("approval_status", "not_required"),
            "message": "增长计划生成成功",
        })

    except Exception as e:
        logger.error(f"[GrowthAPI] 生成增长计划失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plans")
async def list_growth_plans(
    status: str = Query("", description="计划状态筛选"),
    limit: int = Query(20, ge=1, le=100),
):
    """查看增长计划列表"""
    try:
        plans = growth_db.list_plans(status=status, limit=limit)
        return _success({
            "plans": plans,
            "total": len(plans),
        })
    except Exception as e:
        logger.error(f"[GrowthAPI] 获取计划列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plans/{plan_id}")
async def get_growth_plan(plan_id: str):
    """查看计划详情"""
    try:
        plan = growth_db.get_plan(plan_id)
        if not plan:
            raise HTTPException(status_code=404, detail="计划不存在")

        tasks = growth_db.list_tasks(plan_id=plan_id)
        plan["tasks_detail"] = tasks

        return _success(plan)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[GrowthAPI] 获取计划详情失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/plan/{plan_id}/execute")
async def execute_growth_plan(plan_id: str):
    """执行增长计划（需要先通过审批）"""
    try:
        plan = growth_db.get_plan(plan_id)
        if not plan:
            raise HTTPException(status_code=404, detail="计划不存在")

        if plan["status"] not in (PlanStatus.PENDING, PlanStatus.APPROVED):
            raise HTTPException(
                status_code=400,
                detail=f"计划状态为 {plan['status']}，无法执行"
            )

        # 构建 GrowthState 并调用 Executor Agent
        tasks = growth_db.list_tasks(plan_id=plan_id)
        from states.growth_state import create_initial_growth_state

        state = create_initial_growth_state(
            trigger_source=plan.get("trigger_source", "manual"),
            trigger_query=plan.get("reason", ""),
        )
        state["plan_id"] = plan_id
        state["plan_goal"] = plan.get("goal", "")
        state["plan_reason"] = plan.get("reason", "")
        state["plan_tasks"] = tasks

        # 调用 Executor Agent 执行
        result_state = executor_agent_node(state)

        # 构建响应
        execution_results = result_state.get("execution_results", [])
        failed_tasks = result_state.get("failed_tasks", [])

        return _success({
            "plan_id": plan_id,
            "execution_status": result_state.get("execution_status", "unknown"),
            "completed_count": len([
                r for r in execution_results
                if r.get("status") == TaskStatus.COMPLETED
            ]),
            "failed_count": len(failed_tasks),
            "execution_results": execution_results,
            "failed_tasks": failed_tasks,
            "message": "计划执行完成",
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[GrowthAPI] 执行计划失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/plan/{plan_id}/evaluate")
async def evaluate_growth_plan(plan_id: str):
    """评估增长计划执行效果"""
    try:
        plan = growth_db.get_plan(plan_id)
        if not plan:
            raise HTTPException(status_code=404, detail="计划不存在")

        tasks = growth_db.list_tasks(plan_id=plan_id)

        # 构建状态并调用 Evaluator Agent
        state = create_initial_growth_state(
            trigger_source=plan.get("trigger_source", "manual"),
            trigger_query=plan.get("reason", ""),
        )
        state["plan_id"] = plan_id
        state["plan_goal"] = plan.get("goal", "")
        state["plan_tasks"] = tasks

        # 模拟执行结果（从任务状态构建）
        execution_results = []
        for task in tasks:
            execution_results.append({
                "task_id": task["id"],
                "task_name": task["task_name"],
                "agent_name": task["agent_name"],
                "status": task["status"],
                "duration_ms": 0,
                "output_data": task.get("output_data", {}),
                "result_summary": task.get("result_summary", ""),
            })
        state["execution_results"] = execution_results

        result_state = evaluator_agent_node(state)

        # Feedback Loop - 写入策略记忆
        lessons = result_state.get("lessons_learned", [])
        memory_id = ""
        if lessons:
            memory_id = feedback_loop(
                plan_id=plan_id,
                evaluation_result=result_state.get("evaluation_result", {}),
                plan_tasks=tasks,
            )

        evaluation = result_state.get("evaluation_result", {})
        evaluation["strategy_memory_id"] = memory_id

        return _success({
            "plan_id": plan_id,
            "evaluation": evaluation,
            "effect_score": result_state.get("effect_score", 0),
            "lessons_learned": lessons,
            "strategy_memory_id": memory_id,
            "message": "评估完成",
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[GrowthAPI] 评估计划失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/task/{task_id}/approve")
async def approve_task(task_id: str, request: ApproveTaskRequest):
    """
    审批任务

    关键操作需要人工审批，防止误操作
    """
    try:
        task = growth_db.get_task(task_id)
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")

        if not task.get("approval_required"):
            raise HTTPException(status_code=400, detail="该任务不需要审批")

        # 更新审批记录
        approvals = growth_db.get_pending_approvals()
        for appr in approvals:
            if appr["task_id"] == task_id:
                growth_db.update_approval(
                    appr["id"],
                    decision=request.decision,
                    approver=request.approver,
                    comment=request.comment,
                )
                break

        # 更新任务状态
        if request.decision == "approved":
            growth_db.update_task(
                task_id,
                status=TaskStatus.APPROVED,
                approved_by=request.approver,
            )
            message = "任务审批通过"
        elif request.decision == "rejected":
            growth_db.update_task(task_id, status=TaskStatus.FAILED)
            message = "任务审批被拒绝"
        else:
            raise HTTPException(status_code=400, detail=f"无效的审批决策: {request.decision}")

        return _success({
            "task_id": task_id,
            "decision": request.decision,
            "message": message,
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[GrowthAPI] 审批任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tasks")
async def list_agent_tasks(
    plan_id: str = Query("", description="计划ID筛选"),
    status: str = Query("", description="状态筛选"),
    agent_name: str = Query("", description="Agent名称筛选"),
    limit: int = Query(50, ge=1, le=200),
):
    """查看Agent任务列表"""
    try:
        tasks = growth_db.list_tasks(
            plan_id=plan_id,
            status=status,
            agent_name=agent_name,
            limit=limit,
        )
        return _success({
            "tasks": tasks,
            "total": len(tasks),
        })
    except Exception as e:
        logger.error(f"[GrowthAPI] 获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/experiment/create")
async def create_experiment(request: CreateExperimentRequest):
    """创建增长实验"""
    try:
        exp_id = growth_db.add_experiment(
            experiment_name=request.experiment_name,
            hypothesis=request.hypothesis,
            strategy=request.strategy,
            metrics=request.metrics,
            variant_a=request.variant_a,
            variant_b=request.variant_b,
        )
        return _success({
            "experiment_id": exp_id,
            "message": "实验创建成功",
        })
    except Exception as e:
        logger.error(f"[GrowthAPI] 创建实验失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/experiments")
async def list_experiments(
    status: str = Query("", description="状态筛选: draft/running/completed"),
    limit: int = Query(20, ge=1, le=100),
):
    """查看实验列表"""
    try:
        conn = growth_db._get_connection()
        try:
            sql = "SELECT * FROM experiments"
            params = []
            if status:
                sql += " WHERE status = ?"
                params.append(status)
            sql += " ORDER BY created_time DESC LIMIT ?"
            params.append(limit)

            rows = conn.execute(sql, params).fetchall()
            experiments = []
            for row in rows:
                experiments.append({
                    "id": row["id"],
                    "experiment_name": row["experiment_name"],
                    "hypothesis": row["hypothesis"],
                    "strategy": row["strategy"],
                    "metrics": row["metrics"],
                    "variant_a": row["variant_a"],
                    "variant_b": row["variant_b"],
                    "result": row["result"],
                    "status": row["status"],
                    "winner": row["winner"],
                    "confidence": row["confidence"],
                    "created_time": row["created_time"],
                    "start_time": row["start_time"],
                    "end_time": row["end_time"],
                })
            return _success({
                "experiments": experiments,
                "total": len(experiments),
            })
        finally:
            conn.close()
    except Exception as e:
        logger.error(f"[GrowthAPI] 获取实验列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/strategy/memory")
async def search_strategy_memory(
    query: str = Query("", description="搜索关键词"),
    strategy_type: str = Query("", description="策略类型"),
    outcome: str = Query("", description="结果: success/failure"),
    limit: int = Query(10, ge=1, le=50),
):
    """查看策略记忆"""
    try:
        memories = growth_db.search_strategy_memory(
            query=query,
            strategy_type=strategy_type,
            outcome=outcome,
            limit=limit,
        )
        return _success({
            "memories": memories,
            "total": len(memories),
        })
    except Exception as e:
        logger.error(f"[GrowthAPI] 获取策略记忆失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/approvals/pending")
async def get_pending_approvals():
    """获取待审批列表"""
    try:
        approvals = growth_db.get_pending_approvals()
        return _success({
            "approvals": approvals,
            "total": len(approvals),
        })
    except Exception as e:
        logger.error(f"[GrowthAPI] 获取待审批列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
