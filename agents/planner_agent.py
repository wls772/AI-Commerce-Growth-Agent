"""
Planner Agent - 增长规划Agent

职责：根据 AI Insight 或用户查询，生成可执行的增长计划

输入：
- AI Insight (type, level, reason, suggestion)
- 或用户查询 (text)
- 历史策略记忆

输出：
- Growth Plan (goal, reason, tasks)
- 每个 Task 包含：任务名、执行Agent、优先级、审批要求

设计原则：
1. 问题导向：围绕 Insight 发现的问题制定目标
2. 可执行：每个任务明确指定执行 Agent
3. 风险分级：高风险操作标记需要人工审批
4. 历史参考：优先参考策略记忆中的成功案例
"""

import uuid
from typing import Optional

from states.growth_state import (
    GrowthState, GrowthTask, GrowthPlan,
    TASK_TYPE_TO_AGENT, HIGH_RISK_TASKS, MEDIUM_RISK_TASKS,
    PlanStatus, TaskPriority, TaskStatus, RiskLevel, TriggerSource,
)
from database.growth_models import growth_db
from app.logger import logger


def planner_agent_node(state: GrowthState) -> GrowthState:
    """
    Planner Agent 节点

    根据当前状态中的 Insight 信息，生成增长计划

    Args:
        state: 当前 GrowthState

    Returns:
        更新后的 GrowthState，包含 growth_plan
    """
    logger.info("[PlannerAgent] 开始生成增长计划...")

    try:
        trigger_source = state.get("trigger_source", TriggerSource.MANUAL)
        trigger_query = state.get("trigger_query", "")
        insight_data = state.get("insight_data")
        insight_type = state.get("insight_type", "")
        insight_level = state.get("insight_level", "")

        # 1. 分析问题，确定目标
        goal, reason = _analyze_and_set_goal(
            trigger_query=trigger_query,
            insight_data=insight_data,
            insight_type=insight_type,
        )

        # 2. 生成任务列表
        tasks = _generate_tasks(
            goal=goal,
            reason=reason,
            insight_data=insight_data,
            insight_type=insight_type,
            trigger_source=trigger_source,
        )

        # 3. 检查是否需要审批
        approval_required = _check_approval_required(tasks)

        # 4. 创建增长计划
        plan_id = growth_db.add_plan(
            goal=goal,
            reason=reason,
            trigger_source=trigger_source,
            insight_id=state.get("insight_id", ""),
            alert_id=state.get("alert_id", ""),
            tasks=tasks,
            approval_required=approval_required,
        )

        # 5. 为每个任务创建数据库记录，获取真实DB ID
        db_tasks = []
        for task in tasks:
            db_task_id = growth_db.add_task(
                plan_id=plan_id,
                task_name=task.get("task_name", ""),
                agent_name=task.get("agent_name", ""),
                task_type=task.get("task_type", ""),
                priority=task.get("priority", TaskPriority.MEDIUM),
                approval_required=task.get("approval_required", False),
                input_data=task.get("input_data", {}),
            )
            db_task = GrowthTask(
                id=db_task_id,
                task_name=task.get("task_name", ""),
                agent_name=task.get("agent_name", ""),
                task_type=task.get("task_type", ""),
                priority=task.get("priority", TaskPriority.MEDIUM),
                status=TaskStatus.PENDING,
                approval_required=task.get("approval_required", False),
                input_data=task.get("input_data", {}),
                created_time=task.get("created_time", _now_iso()),
            )
            db_tasks.append(db_task)

        # 6. 如果需要审批，创建审批记录（使用真实DB任务ID）
        if approval_required:
            _create_approval_records(plan_id, db_tasks)

        # 7. 构建完整 GrowthPlan（使用真实DB任务）
        growth_plan = GrowthPlan(
            id=plan_id,
            goal=goal,
            reason=reason,
            trigger_source=trigger_source,
            insight_id=state.get("insight_id", ""),
            tasks=db_tasks,
            status=PlanStatus.PENDING,
            progress=0.0,
            created_time=state.get("created_time", ""),
        )

        logger.info(
            f"[PlannerAgent] 增长计划生成完成: {plan_id}, "
            f"目标: {goal}, 任务数: {len(tasks)}, 需审批: {approval_required}"
        )

        return {
            **state,
            "growth_plan": growth_plan,
            "plan_id": plan_id,
            "plan_goal": goal,
            "plan_reason": reason,
            "plan_tasks": tasks,
            "plan_status": PlanStatus.PENDING,
            "approval_required": approval_required,
            "approval_status": (
                "pending" if approval_required else "not_required"
            ),
        }

    except Exception as e:
        logger.error(f"[PlannerAgent] 执行失败: {e}")
        return {
            **state,
            "error": f"Planner Agent 执行失败: {str(e)}",
            "plan_status": PlanStatus.FAILED,
        }


def _analyze_and_set_goal(
    trigger_query: str,
    insight_data: Optional[dict],
    insight_type: str,
) -> tuple[str, str]:
    """
    分析问题并设定增长目标

    Returns:
        (goal, reason) 目标和原因
    """
    # 基于 Insight 类型的目标映射
    insight_goal_map = {
        "sales": {
            "goal": "提升销售表现",
            "templates": [
                "GMV下降{value}%，主要原因{reason}",
                "订单量下降{value}%，需要优化转化",
                "客单价低于预期，需要提升产品价值感",
            ],
        },
        "advertising": {
            "goal": "优化广告投放效果",
            "templates": [
                "CTR下降{value}%，需要优化广告素材",
                "ROI低于1，需要调整投放策略",
                "CPC过高，需要优化关键词出价",
            ],
        },
        "competitor": {
            "goal": "应对竞争压力",
            "templates": [
                "竞品降价{value}%，需要调整价格策略",
                "竞品推出新产品，需要加强差异化",
                "市场份额受到威胁，需要加强推广",
            ],
        },
        "user": {
            "goal": "提升用户价值",
            "templates": [
                "用户留存下降{value}%，需要加强运营",
                "复购率低于预期，需要建立会员体系",
                "新客转化率低，需要优化首次体验",
            ],
        },
        "content": {
            "goal": "优化内容营销",
            "templates": [
                "内容曝光下降{value}%，需要调整内容策略",
                "互动率低，需要优化内容形式",
                "内容转化率低，需要加强CTA引导",
            ],
        },
    }

    # 尝试从 Insight 数据中提取信息
    if insight_data and insight_type in insight_goal_map:
        mapping = insight_goal_map[insight_type]
        title = insight_data.get("title", "")
        reason = insight_data.get("reason", "")
        suggestion = insight_data.get("suggestion", "")

        goal = mapping["goal"]
        reason_text = title or reason or f"{goal} - 需要采取行动"

        return goal, reason_text

    # 基于用户查询的目标设定
    if trigger_query:
        query_goal_map = [
            (["销量", "销售", "gmv", "订单"], "提升销售表现"),
            (["广告", "投放", "ctr", "cpc", "roi"], "优化广告效果"),
            (["用户", "留存", "复购", "会员"], "提升用户价值"),
            (["竞品", "竞争", "市场份额"], "应对竞争压力"),
            (["内容", "文案", "素材", "小红书"], "优化内容营销"),
            (["转化", "下单", "购买"], "提升转化率"),
            (["品牌", "知名度", "曝光"], "提升品牌影响力"),
        ]

        query_lower = trigger_query.lower()
        for keywords, goal in query_goal_map:
            for kw in keywords:
                if kw in query_lower:
                    return goal, trigger_query

    # 通用目标
    return "持续增长优化", trigger_query or "需要分析和优化的业务场景"


def _generate_tasks(
    goal: str,
    reason: str,
    insight_data: Optional[dict],
    insight_type: str,
    trigger_source: str,
) -> list[GrowthTask]:
    """
    根据目标和问题生成可执行的任务列表

    核心逻辑：
    1. 根据 insight_type 选择任务模板
    2. 每个模板指定执行 Agent 和风险等级
    3. 为每个任务分配优先级
    """
    # 任务模板库（按问题类型分类）
    task_templates = _get_task_templates()

    # 根据 Insight 类型选择模板
    if insight_type and insight_type in task_templates:
        templates = task_templates[insight_type]
    else:
        templates = task_templates["general"]

    # 参考历史策略记忆，调整任务
    relevant_memory = _get_relevant_strategy_memory(goal, insight_type)

    tasks = []
    for i, template in enumerate(templates):
        task = GrowthTask(
            id=f"task_{uuid.uuid4().hex[:12]}",
            task_name=template["task_name"],
            agent_name=template["agent_name"],
            task_type=template["task_type"],
            priority=template.get("priority", TaskPriority.MEDIUM),
            status=TaskStatus.PENDING,
            approval_required=template.get("approval_required", False),
            input_data={
                "goal": goal,
                "reason": reason,
                "insight_type": insight_type,
                "context": trigger_source,
            },
            created_time=_now_iso(),
        )
        tasks.append(task)

    # 如果有成功的历史策略，追加参考任务
    if relevant_memory:
        for mem in relevant_memory[:1]:
            tasks.append(GrowthTask(
                id=f"task_{uuid.uuid4().hex[:12]}",
                task_name=f"参考历史成功策略: {mem.get('strategy_name', '')}",
                agent_name="strategy_agent",
                task_type="generate_strategy",
                priority=TaskPriority.LOW,
                status=TaskStatus.PENDING,
                approval_required=False,
                input_data={
                    "reference_memory_id": mem.get("id", ""),
                    "reference_strategy": mem.get("strategy", {}),
                    "outcome": mem.get("outcome", ""),
                    "lessons": mem.get("lessons", []),
                },
                created_time=_now_iso(),
            ))

    return tasks


def _get_task_templates() -> dict:
    """获取任务模板库"""
    return {
        "sales": [
            {
                "task_name": "分析销售数据，定位下降根因",
                "agent_name": "sales_agent",
                "task_type": "analyze_sales",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "生成新的广告素材提升转化",
                "agent_name": "content_agent",
                "task_type": "generate_content",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "优化广告预算分配",
                "agent_name": "advertising_agent",
                "task_type": "optimize_budget",
                "priority": TaskPriority.HIGH,
                "approval_required": True,
            },
            {
                "task_name": "生成增长策略报告",
                "agent_name": "strategy_agent",
                "task_type": "generate_strategy",
                "priority": TaskPriority.MEDIUM,
                "approval_required": False,
            },
        ],
        "advertising": [
            {
                "task_name": "分析广告数据，找出低效环节",
                "agent_name": "advertising_agent",
                "task_type": "optimize_ads",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "生成新的广告文案和素材",
                "agent_name": "content_agent",
                "task_type": "generate_content",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "优化关键词出价和人群定向",
                "agent_name": "advertising_agent",
                "task_type": "optimize_budget",
                "priority": TaskPriority.MEDIUM,
                "approval_required": True,
            },
            {
                "task_name": "监控A/B测试效果",
                "agent_name": "strategy_agent",
                "task_type": "generate_strategy",
                "priority": TaskPriority.LOW,
                "approval_required": False,
            },
        ],
        "competitor": [
            {
                "task_name": "深入分析竞品动态",
                "agent_name": "competitive_agent",
                "task_type": "analyze_competitor",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "调整产品定位和卖点",
                "agent_name": "content_agent",
                "task_type": "optimize_detail",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "制定差异化竞争策略",
                "agent_name": "strategy_agent",
                "task_type": "generate_strategy",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
        ],
        "user": [
            {
                "task_name": "分析用户行为数据",
                "agent_name": "user_agent",
                "task_type": "analyze_user",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "优化用户运营策略",
                "agent_name": "strategy_agent",
                "task_type": "generate_strategy",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "生成个性化内容",
                "agent_name": "content_agent",
                "task_type": "generate_content",
                "priority": TaskPriority.MEDIUM,
                "approval_required": False,
            },
        ],
        "content": [
            {
                "task_name": "分析内容表现数据",
                "agent_name": "content_agent",
                "task_type": "generate_content",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "生成新的内容素材",
                "agent_name": "content_agent",
                "task_type": "generate_content",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "优化商品详情页",
                "agent_name": "content_agent",
                "task_type": "optimize_detail",
                "priority": TaskPriority.MEDIUM,
                "approval_required": False,
            },
        ],
        "general": [
            {
                "task_name": "分析相关业务数据",
                "agent_name": "sales_agent",
                "task_type": "analyze_sales",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "生成优化建议",
                "agent_name": "strategy_agent",
                "task_type": "generate_strategy",
                "priority": TaskPriority.HIGH,
                "approval_required": False,
            },
            {
                "task_name": "执行内容优化",
                "agent_name": "content_agent",
                "task_type": "generate_content",
                "priority": TaskPriority.MEDIUM,
                "approval_required": False,
            },
        ],
    }


def _check_approval_required(tasks: list[GrowthTask]) -> bool:
    """检查是否需要人工审批"""
    return any(task.get("approval_required", False) for task in tasks)


def _create_approval_records(plan_id: str, tasks: list[GrowthTask]):
    """为需要审批的任务创建审批记录"""
    for task in tasks:
        if task.get("approval_required", False):
            growth_db.add_approval(
                task_id=task["id"],
                task_name=task.get("task_name", ""),
                decision="pending",
                risk_level=RiskLevel.HIGH,
            )
            logger.info(
                f"[PlannerAgent] 审批记录已创建: 任务={task['task_name']}"
            )


def _get_relevant_strategy_memory(
    goal: str,
    insight_type: str,
    limit: int = 2,
) -> list[dict]:
    """检索相关历史策略记忆"""
    try:
        memories = growth_db.search_strategy_memory(
            query=goal,
            strategy_type=insight_type,
            outcome="success",
            limit=limit,
        )
        if memories:
            logger.info(
                f"[PlannerAgent] 找到 {len(memories)} 条相关历史策略"
            )
        return memories
    except Exception as e:
        logger.warning(f"[PlannerAgent] 检索策略记忆失败: {e}")
        return []


def _now_iso() -> str:
    """获取当前ISO时间"""
    from datetime import datetime
    return datetime.now().isoformat()
