"""
Growth State - 自主增长系统状态定义

扩展 AgentState，支持自主增长闭环：
Data Monitor → Insight → Planner → Approval → Executor → Evaluator → Memory Update
"""

from typing import TypedDict, Optional, Any


class GrowthState(TypedDict, total=False):
    """
    自主增长状态定义

    字段分层：
    - 触发层: 触发增长流程的来源
    - 洞察层: Insight Agent 的分析结果
    - 规划层: Planner Agent 生成的增长计划
    - 审批层: 人类审批状态
    - 执行层: Executor Agent 的执行结果
    - 评估层: Evaluator Agent 的评估结果
    - 反馈层: Memory 更新和知识沉淀
    """

    # ==================== 触发层 ====================
    trigger_source: str           # 触发来源: manual/insight/alert/schedule
    trigger_query: str            # 触发时的用户查询或数据异常描述
    insight_id: str               # 关联的 Insight ID
    alert_id: str                 # 关联的 Alert ID

    # ==================== 洞察层 ====================
    insight_data: Optional[dict]  # Insight Agent 输出
    insight_type: str             # 洞察类型: sales_drop/ctr_drop/roi_drop...
    insight_level: str            # 洞察级别: critical/warning/opportunity
    insight_reason: str           # 洞察原因分析

    # ==================== 规划层 ====================
    growth_plan: Optional[dict]   # Planner Agent 生成的增长计划
    plan_id: str                  # 计划 ID
    plan_goal: str                # 计划目标
    plan_reason: str              # 计划原因
    plan_tasks: list[dict]        # 计划任务列表
    plan_status: str              # 计划状态: pending/approved/executing/completed/failed

    # ==================== 审批层 ====================
    approval_required: bool       # 是否需要审批
    approval_status: str          # 审批状态: not_required/pending/approved/rejected
    approval_comment: str         # 审批意见
    approver: str                 # 审批人

    # ==================== 执行层 ====================
    execution_results: list[dict]  # 各任务执行结果
    execution_status: str          # 执行状态: pending/running/completed/failed
    failed_tasks: list[dict]      # 失败任务列表

    # ==================== 评估层 ====================
    evaluation_result: Optional[dict]  # Evaluator Agent 评估结果
    effect_score: float           # 效果评分 (0-100)
    effect_summary: str           # 效果摘要
    metrics_before: dict          # 执行前指标
    metrics_after: dict           # 执行后指标

    # ==================== 反馈层 ====================
    feedback_summary: str          # 反馈摘要
    lessons_learned: list[str]    # 经验教训
    strategy_memory_id: str       # 写入策略记忆的 ID
    knowledge_updated: bool       # 知识库是否已更新

    # ==================== 通用 ====================
    error: Optional[str]
    created_time: str


class GrowthTask(TypedDict, total=False):
    """增长任务定义"""
    id: str
    task_name: str
    agent_name: str               # 执行的Agent: content_agent/advertising_agent/...
    task_type: str                # 任务类型: generate_content/optimize_budget/...
    priority: str                 # 优先级: high/medium/low
    status: str                   # 状态: pending/approved/running/completed/failed
    approval_required: bool       # 是否需要审批
    input_data: dict              # 任务输入
    output_data: dict             # 任务输出
    result_summary: str           # 结果摘要
    created_time: str
    completed_time: str
    error_message: str


class GrowthPlan(TypedDict, total=False):
    """增长计划定义"""
    id: str
    goal: str                     # 计划目标
    reason: str                   # 计划原因
    trigger_source: str           # 触发来源
    insight_id: str               # 关联 Insight
    tasks: list[GrowthTask]       # 任务列表
    status: str                   # 状态: pending/approved/executing/completed/failed
    progress: float               # 进度 (0-100)
    created_time: str
    approved_time: str
    completed_time: str


class Experiment(TypedDict, total=False):
    """增长实验定义"""
    id: str
    experiment_name: str
    hypothesis: str               # 假设
    strategy: str                 # 策略描述
    metrics: list[str]            # 衡量指标
    variant_a: dict               # A版本 (对照组)
    variant_b: dict               # B版本 (实验组)
    result: dict                  # 实验结果
    status: str                   # 状态: draft/running/completed
    winner: str                   # 胜出版本: A/B/inconclusive
    confidence: float             # 置信度
    created_time: str
    start_time: str
    end_time: str


class StrategyMemory(TypedDict, total=False):
    """策略记忆定义"""
    id: str
    strategy_type: str            # 策略类型
    strategy_name: str            # 策略名称
    strategy: dict                # 策略详情
    result: dict                  # 执行结果
    outcome: str                  # 结果: success/failure/partial
    score: float                  # 效果评分
    lessons: list[str]            # 经验教训
    tags: list[str]               # 标签
    created_time: str


class ApprovalRecord(TypedDict, total=False):
    """审批记录定义"""
    id: str
    task_id: str
    task_name: str
    approver: str
    decision: str                 # approved/rejected
    comment: str
    risk_level: str               # low/medium/high
    created_time: str


# ==================== 状态常量 ====================

class PlanStatus:
    PENDING = "pending"
    APPROVED = "approved"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskStatus:
    PENDING = "pending"
    APPROVED = "approved"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ApprovalStatus:
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class TaskPriority:
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RiskLevel:
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TriggerSource:
    MANUAL = "manual"
    INSIGHT = "insight"
    ALERT = "alert"
    SCHEDULE = "schedule"


# ==================== 任务类型 -> Agent 映射 ====================

TASK_TYPE_TO_AGENT = {
    "generate_content": "content_agent",
    "optimize_budget": "advertising_agent",
    "analyze_competitor": "competitive_agent",
    "analyze_sales": "sales_agent",
    "analyze_user": "user_agent",
    "generate_report": "report_generator",
    "generate_strategy": "strategy_agent",
    "optimize_ads": "advertising_agent",
    "create_campaign": "advertising_agent",
    "generate_titles": "content_agent",
    "optimize_detail": "content_agent",
    "xiaohongshu_post": "content_agent",
}

# 需要人工审批的高风险操作
HIGH_RISK_TASKS = {
    "optimize_budget",
    "create_campaign",
    "change_price",
    "modify_inventory",
    "delete_product",
}

MEDIUM_RISK_TASKS = {
    "optimize_ads",
    "analyze_competitor",
    "generate_strategy",
}


def create_initial_growth_state(
    trigger_source: str = "manual",
    trigger_query: str = "",
    insight_id: str = "",
    alert_id: str = "",
) -> GrowthState:
    """创建初始增长状态"""
    from datetime import datetime

    return {
        "trigger_source": trigger_source,
        "trigger_query": trigger_query,
        "insight_id": insight_id,
        "alert_id": alert_id,
        "insight_data": None,
        "insight_type": "",
        "insight_level": "",
        "insight_reason": "",
        "growth_plan": None,
        "plan_id": "",
        "plan_goal": "",
        "plan_reason": "",
        "plan_tasks": [],
        "plan_status": PlanStatus.PENDING,
        "approval_required": False,
        "approval_status": ApprovalStatus.NOT_REQUIRED,
        "approval_comment": "",
        "approver": "",
        "execution_results": [],
        "execution_status": TaskStatus.PENDING,
        "failed_tasks": [],
        "evaluation_result": None,
        "effect_score": 0.0,
        "effect_summary": "",
        "metrics_before": {},
        "metrics_after": {},
        "feedback_summary": "",
        "lessons_learned": [],
        "strategy_memory_id": "",
        "knowledge_updated": False,
        "error": None,
        "created_time": datetime.now().isoformat(),
    }
