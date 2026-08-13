"""
Growth Graph - 自主增长闭环图

使用 LangGraph StateGraph 编排自主增长闭环：
Data Monitor → Insight → Planner → Approval → Executor → Evaluator → Memory Update → END

这是 Sprint 9 的核心：让系统具备自主发现问题、规划任务、执行优化、反馈学习的能力。
"""

from typing import Any

from langgraph.graph import StateGraph, END

from states.growth_state import (
    GrowthState,
    create_initial_growth_state,
    PlanStatus, TaskStatus, ApprovalStatus,
    TriggerSource,
)
from agents.planner_agent import planner_agent_node
from agents.executor_agent import executor_agent_node
from agents.evaluator_agent import evaluator_agent_node, feedback_loop
from agents.dashboard_logger import log_agent_execution
from database.growth_models import growth_db
from app.logger import logger


def _check_approval_needed(state: GrowthState) -> bool:
    """检查是否需要人工审批"""
    return state.get("approval_required", False)


def _route_after_approval(state: GrowthState) -> str:
    """审批后路由决策"""
    approval_status = state.get("approval_status", "")

    if approval_status == "approved":
        return "executor"
    elif approval_status == "rejected":
        return "end"
    elif approval_status == "not_required":
        return "executor"
    else:
        # pending 状态，暂停等待人工审批
        return "wait_for_approval"


def _route_after_execution(state: GrowthState) -> str:
    """执行后路由决策"""
    execution_status = state.get("execution_status", "")

    if execution_status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
        return "evaluator"
    else:
        return "end"


def _memory_update_node(state: GrowthState) -> GrowthState:
    """
    Memory Update 节点

    将评估结果和经验教训写入策略记忆
    """
    try:
        plan_id = state.get("plan_id", "")
        evaluation_result = state.get("evaluation_result", {})
        plan_tasks = state.get("plan_tasks", [])

        if evaluation_result and plan_tasks:
            memory_id = feedback_loop(
                plan_id=plan_id,
                evaluation_result=evaluation_result,
                plan_tasks=plan_tasks,
            )

            logger.info(
                f"[GrowthGraph] Memory Update: 策略记忆已更新 {memory_id}"
            )

            return {
                **state,
                "strategy_memory_id": memory_id,
                "knowledge_updated": True,
            }

        return {**state, "knowledge_updated": False}

    except Exception as e:
        logger.error(f"[GrowthGraph] Memory Update 失败: {e}")
        return {**state, "knowledge_updated": False}


def create_growth_graph():
    """
    创建自主增长图

    工作流：
    START → Planner → [审批检查] → Executor → Evaluator → Memory Update → END
    """
    workflow = StateGraph(GrowthState)

    # 添加节点
    workflow.add_node("planner", planner_agent_node)
    workflow.add_node("executor", executor_agent_node)
    workflow.add_node("evaluator", evaluator_agent_node)
    workflow.add_node("memory_update", _memory_update_node)

    # 添加边
    # START → Planner
    workflow.set_entry_point("planner")

    # Planner → 审批检查 → Executor
    workflow.add_conditional_edges(
        "planner",
        _route_after_approval,
        {
            "executor": "executor",
            "wait_for_approval": END,  # 暂停，等待人工审批
            "end": END,
        },
    )

    # Executor → Evaluator
    workflow.add_conditional_edges(
        "executor",
        _route_after_execution,
        {
            "evaluator": "evaluator",
            "end": END,
        },
    )

    # Evaluator → Memory Update → END
    workflow.add_edge("evaluator", "memory_update")
    workflow.add_edge("memory_update", END)

    # 编译图
    graph = workflow.compile()

    logger.info("[GrowthGraph] 自主增长图创建完成")
    return graph


# 全局增长图实例
growth_graph = create_growth_graph()


def run_autonomous_growth(
    trigger_query: str,
    trigger_source: str = TriggerSource.MANUAL,
    insight_data: dict | None = None,
    insight_type: str = "",
) -> dict:
    """
    运行自主增长闭环

    这是外部调用的主入口，完整流程：
    1. Planner 生成增长计划
    2. 检查是否需要审批
    3. 如果需要审批 → 暂停（等待人工调用 approve_task）
    4. 如果不需要审批 → Executor 执行
    5. Evaluator 评估效果
    6. Memory Update 写入经验

    Args:
        trigger_query: 触发查询/问题描述
        trigger_source: 触发来源
        insight_data: Insight 数据（可选）
        insight_type: Insight 类型（可选）

    Returns:
        完整执行结果
    """
    state = create_initial_growth_state(
        trigger_source=trigger_source,
        trigger_query=trigger_query,
    )

    if insight_data:
        state["insight_data"] = insight_data
        state["insight_type"] = insight_type
        state["insight_level"] = insight_data.get("level", "")

    try:
        # 运行增长图（会在审批节点自动暂停）
        result = growth_graph.invoke(state)
        return result

    except Exception as e:
        logger.error(f"[GrowthGraph] 运行失败: {e}")
        return {
            "error": str(e),
            "plan_status": PlanStatus.FAILED,
        }


def resume_after_approval(plan_id: str) -> dict:
    """
    审批通过后恢复执行

    在人工审批通过后调用，继续执行增长闭环

    Args:
        plan_id: 计划ID

    Returns:
        后续执行结果
    """
    try:
        plan = growth_db.get_plan(plan_id)
        if not plan:
            return {"error": "计划不存在"}

        tasks = growth_db.list_tasks(plan_id=plan_id)

        # 构建状态并从 Executor 继续
        state = create_initial_growth_state(
            trigger_source=plan.get("trigger_source", "manual"),
            trigger_query=plan.get("reason", ""),
        )
        state["plan_id"] = plan_id
        state["plan_goal"] = plan.get("goal", "")
        state["plan_tasks"] = tasks
        state["approval_status"] = ApprovalStatus.APPROVED

        # 直接调用 Executor（跳过 Planner）
        result_state = executor_agent_node(state)
        eval_state = evaluator_agent_node(result_state)
        final_state = _memory_update_node(eval_state)

        return {
            "plan_id": plan_id,
            "execution_status": final_state.get("execution_status"),
            "effect_score": final_state.get("effect_score"),
            "lessons_learned": final_state.get("lessons_learned", []),
            "strategy_memory_id": final_state.get("strategy_memory_id", ""),
        }

    except Exception as e:
        logger.error(f"[GrowthGraph] 恢复执行失败: {e}")
        return {"error": str(e)}
