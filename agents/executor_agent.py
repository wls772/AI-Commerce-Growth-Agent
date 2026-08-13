"""
Executor Agent - 任务执行Agent

职责：执行增长计划中的任务，调度现有Agent Workflow

核心逻辑：
1. 读取计划中的待执行任务
2. 检查审批状态（需审批的任务必须已通过审批）
3. 根据 task_type 映射到对应的 Agent
4. 调用 Agent 执行任务
5. 记录执行结果

支持调用的Agent：
- sales_agent: 销售分析
- user_agent: 用户分析
- content_agent: 内容生成
- advertising_agent: 广告优化
- competitive_agent: 竞品分析
- strategy_agent: 策略生成
- report_generator: 报告生成
"""

import time
from typing import Optional

from states.growth_state import (
    GrowthState, GrowthTask,
    PlanStatus, TaskStatus, ApprovalStatus,
    TASK_TYPE_TO_AGENT,
)
from states.agent_state import (
    AgentState, AgentName, create_initial_state,
)
from agents.sales_agent import sales_agent_node
from agents.user_agent import user_agent_node
from agents.content_agent import content_agent_node
from agents.advertising_agent import advertising_agent_node
from agents.competitive_agent import competitive_agent_node
from agents.strategy_agent import strategy_agent_node
from agents.dashboard_logger import log_agent_execution
from database.growth_models import growth_db
from app.logger import logger


# Task type -> Agent 执行函数映射
TASK_EXECUTORS = {
    "analyze_sales": ("sales_agent", sales_agent_node),
    "analyze_user": ("user_agent", user_agent_node),
    "generate_content": ("content_agent", content_agent_node),
    "optimize_detail": ("content_agent", content_agent_node),
    "optimize_budget": ("advertising_agent", advertising_agent_node),
    "optimize_ads": ("advertising_agent", advertising_agent_node),
    "create_campaign": ("advertising_agent", advertising_agent_node),
    "analyze_competitor": ("competitive_agent", competitive_agent_node),
    "generate_strategy": ("strategy_agent", strategy_agent_node),
}


def executor_agent_node(state: GrowthState) -> GrowthState:
    """
    Executor Agent 节点

    依次执行增长计划中的所有任务

    Args:
        state: 当前 GrowthState

    Returns:
        更新后的 GrowthState，包含执行结果
    """
    logger.info("[ExecutorAgent] 开始执行增长计划...")

    try:
        plan_id = state.get("plan_id", "")
        plan_tasks = state.get("plan_tasks", [])

        if not plan_tasks:
            logger.warning("[ExecutorAgent] 没有待执行的任务")
            return {
                **state,
                "execution_status": TaskStatus.COMPLETED,
                "execution_results": [],
            }

        execution_results = []
        failed_tasks = []

        # 更新计划状态为执行中
        growth_db.update_plan_status(plan_id, PlanStatus.EXECUTING)

        # 逐个执行任务
        for i, task in enumerate(plan_tasks):
            task_id = task.get("id", "")
            task_type = task.get("task_type", "")
            task_name = task.get("task_name", "")
            approval_required = task.get("approval_required", False)

            logger.info(
                f"[ExecutorAgent] 执行任务 {i+1}/{len(plan_tasks)}: "
                f"{task_name} (type={task_type})"
            )

            # 检查审批状态
            if approval_required:
                db_task = growth_db.get_task(task_id)
                if db_task and db_task["status"] != TaskStatus.APPROVED:
                    logger.warning(
                        f"[ExecutorAgent] 任务 {task_name} 需要审批但未通过，跳过"
                    )
                    failed_tasks.append({
                        "task_id": task_id,
                        "task_name": task_name,
                        "reason": "需要审批但未通过",
                    })
                    continue

            # 执行任务
            result = _execute_single_task(task)

            execution_results.append(result)

            # 更新任务状态
            if result["status"] == TaskStatus.COMPLETED:
                growth_db.update_task(
                    task_id,
                    status=TaskStatus.COMPLETED,
                    output_data=result.get("output_data", {}),
                    result_summary=result.get("result_summary", ""),
                )
                logger.info(
                    f"[ExecutorAgent] 任务完成: {task_name}, "
                    f"耗时: {result.get('duration_ms', 0)}ms"
                )
            else:
                growth_db.update_task(
                    task_id,
                    status=TaskStatus.FAILED,
                    error_message=result.get("error_message", ""),
                )
                failed_tasks.append({
                    "task_id": task_id,
                    "task_name": task_name,
                    "error": result.get("error_message", ""),
                })
                logger.error(
                    f"[ExecutorAgent] 任务失败: {task_name}, "
                    f"原因: {result.get('error_message', '')}"
                )

        # 更新计划进度
        completed_count = len([
            r for r in execution_results
            if r["status"] == TaskStatus.COMPLETED
        ])
        progress = (completed_count / len(plan_tasks)) * 100 if plan_tasks else 0

        if failed_tasks:
            growth_db.update_plan_status(plan_id, PlanStatus.FAILED, progress)
        else:
            growth_db.update_plan_status(plan_id, PlanStatus.COMPLETED, progress)

        logger.info(
            f"[ExecutorAgent] 计划执行完成: 计划={plan_id}, "
            f"成功={completed_count}, 失败={len(failed_tasks)}, "
            f"进度={progress:.0f}%"
        )

        return {
            **state,
            "execution_results": execution_results,
            "execution_status": (
                TaskStatus.COMPLETED
                if not failed_tasks
                else TaskStatus.FAILED
            ),
            "failed_tasks": failed_tasks,
        }

    except Exception as e:
        logger.error(f"[ExecutorAgent] 执行失败: {e}")
        return {
            **state,
            "execution_status": TaskStatus.FAILED,
            "error": f"Executor Agent 执行失败: {str(e)}",
        }


def _execute_single_task(task: GrowthTask) -> dict:
    """
    执行单个任务

    根据任务类型选择对应的 Agent 执行

    Returns:
        执行结果字典
    """
    task_type = task.get("task_type", "")
    task_name = task.get("task_name", "")
    input_data = task.get("input_data", {})
    agent_name = task.get("agent_name", "")

    start_time = time.time()

    try:
        # 获取执行函数
        executor_info = TASK_EXECUTORS.get(task_type)
        if not executor_info:
            logger.warning(
                f"[ExecutorAgent] 未知任务类型: {task_type}, "
                f"使用通用执行方式"
            )
            executor_info = (agent_name or "unknown", _generic_executor)

        agent_id, executor_func = executor_info

        # 构建 AgentState
        agent_state = _build_agent_state(task, input_data)

        # 调用 Agent 执行
        result_state = executor_func(agent_state)

        duration_ms = int((time.time() - start_time) * 1000)

        # 提取结果
        output_data = _extract_result_data(result_state, agent_id)
        result_summary = _generate_result_summary(output_data, task_name)

        # 记录到 Dashboard 日志
        log_agent_execution(
            agent_name=agent_id,
            task=task_name,
            status="success",
            duration_ms=duration_ms,
            input_summary=str(input_data)[:200],
            output_summary=result_summary[:200],
            result_data=output_data,
        )

        return {
            "task_id": task.get("id", ""),
            "task_name": task_name,
            "agent_name": agent_id,
            "status": TaskStatus.COMPLETED,
            "duration_ms": duration_ms,
            "output_data": output_data,
            "result_summary": result_summary,
        }

    except Exception as e:
        duration_ms = int((time.time() - start_time) * 1000)
        logger.error(f"[ExecutorAgent] 任务执行异常: {task_name}, 错误: {e}")

        log_agent_execution(
            agent_name=agent_name,
            task=task_name,
            status="failed",
            duration_ms=duration_ms,
            error_message=str(e),
        )

        return {
            "task_id": task.get("id", ""),
            "task_name": task_name,
            "agent_name": agent_name,
            "status": TaskStatus.FAILED,
            "duration_ms": duration_ms,
            "error_message": str(e),
        }


def _build_agent_state(task: GrowthTask, input_data: dict) -> AgentState:
    """构建 AgentState 用于调用子Agent"""
    task_type = task.get("task_type", "")

    # 基础状态
    state = create_initial_state(
        user_query=input_data.get("goal", task.get("task_name", "")),
    )

    # 根据任务类型设置特定字段
    type_field_map = {
        "analyze_sales": {"task_type": "sales_analysis"},
        "analyze_user": {"task_type": "user_analysis"},
        "generate_content": {
            "task_type": "content_marketing",
            "content_product": input_data.get("goal", ""),
            "content_goal": "生成优化内容",
        },
        "optimize_detail": {
            "task_type": "content_marketing",
            "content_product": input_data.get("goal", ""),
            "content_goal": "优化商品详情页",
        },
        "optimize_budget": {
            "task_type": "advertising_optimization",
            "ad_date_range": "last_7_days",
        },
        "optimize_ads": {
            "task_type": "advertising_optimization",
            "ad_date_range": "last_7_days",
        },
        "create_campaign": {
            "task_type": "advertising_optimization",
            "ad_campaign": "new_campaign",
        },
        "analyze_competitor": {
            "task_type": "competitive_analysis",
            "target_product": input_data.get("goal", ""),
        },
        "generate_strategy": {
            "task_type": "growth_strategy",
        },
    }

    # 应用类型特定字段
    type_config = type_field_map.get(task_type, {})
    for key, value in type_config.items():
        state[key] = value

    # 设置额外上下文
    state["extra_input"] = input_data

    return state


def _extract_result_data(result_state: AgentState, agent_name: str) -> dict:
    """从 AgentState 中提取执行结果"""
    result_map = {
        "sales_agent": "sales_result",
        "user_agent": "user_result",
        "content_agent": "content_result",
        "advertising_agent": "advertising_result",
        "competitive_agent": "competitive_result",
        "strategy_agent": "strategy_result",
    }

    result_key = result_map.get(agent_name, "")
    if result_key and result_state.get(result_key):
        return result_state[result_key]

    # 回退：收集所有非空结果
    collected = {}
    for key, value in result_state.items():
        if isinstance(value, dict) and value and key.endswith("_result"):
            collected[key] = value
            if len(collected) >= 2:
                break

    return collected or {"status": "completed", "summary": "任务执行完成"}


def _generate_result_summary(output_data: dict, task_name: str) -> str:
    """生成结果摘要"""
    if not output_data:
        return f"{task_name} 执行完成"

    # 尝试提取关键字段
    summary_parts = [f"{task_name} 执行完成"]

    for key in ("summary", "strategy_summary", "content_summary", "advertising_summary"):
        if key in output_data and output_data[key]:
            summary_parts.append(str(output_data[key])[:100])
            break

    for key in ("recommendations", "problems", "tasks"):
        if key in output_data and output_data[key]:
            items = output_data[key]
            if isinstance(items, list):
                summary_parts.append(f"共{len(items)}项")
            break

    return " | ".join(summary_parts)


def _generic_executor(state: AgentState) -> AgentState:
    """通用执行器 - 处理未知任务类型"""
    logger.info("[ExecutorAgent] 使用通用执行器")
    return {
        **state,
        "final_report": f"任务 '{state.get('task_type', 'unknown')}' 已接收，等待具体Agent执行",
    }
