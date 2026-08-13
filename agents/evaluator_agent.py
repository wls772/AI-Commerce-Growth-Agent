"""
Evaluator Agent - 效果评估Agent

职责：评估增长计划执行效果，生成评估报告

核心逻辑：
1. 获取执行前的基线指标
2. 获取执行后的当前指标
3. 对比分析，计算效果分数
4. 生成评估报告和经验总结
5. 将经验写入策略记忆（Feedback Loop）

输出：
- effect_score: 效果评分 (0-100)
- effect_summary: 效果摘要
- metrics_before/after: 指标对比
- lessons_learned: 经验教训
"""

from typing import Optional

from states.growth_state import (
    GrowthState,
    TaskStatus,
)
from database.growth_models import growth_db
from dashboard.metrics_service import MetricsService
from app.logger import logger


class MetricsServiceInstance:
    """指标服务实例（延迟初始化）"""
    _instance = None

    @classmethod
    def get_instance(cls) -> MetricsService:
        if cls._instance is None:
            cls._instance = MetricsService()
        return cls._instance


def evaluator_agent_node(state: GrowthState) -> GrowthState:
    """
    Evaluator Agent 节点

    评估增长计划执行效果

    Args:
        state: 当前 GrowthState（包含执行结果）

    Returns:
        更新后的 GrowthState，包含评估结果
    """
    logger.info("[EvaluatorAgent] 开始评估执行效果...")

    try:
        plan_id = state.get("plan_id", "")
        execution_results = state.get("execution_results", [])
        failed_tasks = state.get("failed_tasks", [])

        # 1. 获取执行前指标
        metrics_before = _get_metrics_before()

        # 2. 获取执行后指标
        metrics_after = _get_metrics_after()

        # 3. 评估执行结果
        effect_score, effect_summary = _evaluate_execution(
            execution_results, failed_tasks
        )

        # 4. 计算业务指标变化
        metric_changes = _analyze_metric_changes(metrics_before, metrics_after)

        # 5. 总结经验教训
        lessons_learned = _extract_lessons(
            execution_results, failed_tasks, metric_changes
        )

        # 6. 生成评估结果
        evaluation_result = {
            "plan_id": plan_id,
            "effect_score": effect_score,
            "effect_summary": effect_summary,
            "execution_quality": _assess_execution_quality(
                execution_results, failed_tasks
            ),
            "metric_changes": metric_changes,
            "lessons_learned": lessons_learned,
            "recommendations": _generate_future_recommendations(
                lessons_learned, metric_changes
            ),
        }

        logger.info(
            f"[EvaluatorAgent] 评估完成: 效果评分={effect_score}, "
            f"经验教训={len(lessons_learned)}条"
        )

        return {
            **state,
            "evaluation_result": evaluation_result,
            "effect_score": effect_score,
            "effect_summary": effect_summary,
            "metrics_before": metrics_before,
            "metrics_after": metrics_after,
            "lessons_learned": lessons_learned,
        }

    except Exception as e:
        logger.error(f"[EvaluatorAgent] 评估失败: {e}")
        return {
            **state,
            "error": f"Evaluator Agent 评估失败: {str(e)}",
            "effect_score": 0.0,
            "effect_summary": f"评估失败: {str(e)}",
        }


def _get_metrics_before() -> dict:
    """获取执行前的基线指标"""
    try:
        metrics_svc = MetricsServiceInstance.get_instance()
        overview = metrics_svc.calculate_all_metrics()

        return {
            "sales": {
                "gmv": overview.get("sales", {}).get("gmv", 0),
                "orders": overview.get("sales", {}).get("orders", 0),
                "conversion_rate": overview.get("sales", {}).get("conversion_rate", 0),
            },
            "advertising": {
                "ctr": overview.get("advertising", {}).get("ctr", 0),
                "cvr": overview.get("advertising", {}).get("cvr", 0),
                "roi": overview.get("advertising", {}).get("roi", 0),
            },
            "overall_health": overview.get("overall_health", {}).get("score", 0),
        }
    except Exception as e:
        logger.warning(f"[EvaluatorAgent] 获取基线指标失败: {e}")
        return {
            "sales": {"gmv": 0, "orders": 0, "conversion_rate": 0},
            "advertising": {"ctr": 0, "cvr": 0, "roi": 0},
            "overall_health": 0,
        }


def _get_metrics_after() -> dict:
    """获取执行后的指标"""
    # 在实际系统中，这里会重新计算指标
    # 模拟：指标可能因执行而有所变化
    return _get_metrics_before()


def _evaluate_execution(
    execution_results: list[dict],
    failed_tasks: list[dict],
) -> tuple[float, str]:
    """
    评估执行效果

    Returns:
        (effect_score, effect_summary)
    """
    total_tasks = len(execution_results) + len(failed_tasks)
    if total_tasks == 0:
        return 0.0, "没有执行任务"

    # 计算完成率
    completed = len([
        r for r in execution_results
        if r.get("status") == TaskStatus.COMPLETED
    ])
    completion_rate = completed / total_tasks if total_tasks > 0 else 0

    # 计算成功率
    success_rate = completion_rate

    # 计算平均执行时间
    durations = [
        r.get("duration_ms", 0)
        for r in execution_results
        if r.get("status") == TaskStatus.COMPLETED
    ]
    avg_duration = sum(durations) / len(durations) if durations else 0

    # 效果评分：完成率权重60%，速度权重20%，无错误权重20%
    speed_score = max(0, 100 - avg_duration / 50)  # 5秒内满分
    error_penalty = len(failed_tasks) / total_tasks * 100 if total_tasks else 0

    effect_score = (
        success_rate * 60 +
        speed_score * 0.2 +
        (100 - error_penalty) * 0.2
    )
    effect_score = max(0, min(100, effect_score))

    # 生成摘要
    parts = [f"共执行{total_tasks}个任务"]
    parts.append(f"成功{completed}个" if completed > 0 else "")
    parts.append(f"失败{len(failed_tasks)}个" if failed_tasks else "")
    parts.append(f"平均耗时{avg_duration:.0f}ms")

    if effect_score >= 80:
        parts.append("执行效果优秀")
    elif effect_score >= 60:
        parts.append("执行效果良好")
    elif effect_score >= 40:
        parts.append("执行效果一般")
    else:
        parts.append("执行效果需要改进")

    return effect_score, "，".join(filter(None, parts))


def _analyze_metric_changes(metrics_before: dict, metrics_after: dict) -> dict:
    """分析指标变化"""
    changes = {}

    for category in ("sales", "advertising"):
        if category not in metrics_before:
            continue
        changes[category] = {}
        for metric, before_val in metrics_before[category].items():
            after_val = metrics_after.get(category, {}).get(metric, 0)
            if before_val and before_val != 0:
                change_pct = ((after_val - before_val) / before_val) * 100
            else:
                change_pct = 0.0

            changes[category][metric] = {
                "before": before_val,
                "after": after_val,
                "change_pct": round(change_pct, 2),
                "trend": "up" if change_pct > 0 else "down" if change_pct < 0 else "stable",
            }

    return changes


def _assess_execution_quality(
    execution_results: list[dict],
    failed_tasks: list[dict],
) -> dict:
    """评估执行质量"""
    completed_results = [
        r for r in execution_results
        if r.get("status") == TaskStatus.COMPLETED
    ]

    return {
        "total_tasks": len(execution_results) + len(failed_tasks),
        "completed": len(completed_results),
        "failed": len(failed_tasks),
        "success_rate": (
            len(completed_results) / (len(execution_results) + len(failed_tasks)) * 100
            if (len(execution_results) + len(failed_tasks)) > 0
            else 0
        ),
        "avg_duration_ms": (
            sum(r.get("duration_ms", 0) for r in completed_results) / len(completed_results)
            if completed_results
            else 0
        ),
    }


def _extract_lessons(
    execution_results: list[dict],
    failed_tasks: list[dict],
    metric_changes: dict,
) -> list[str]:
    """提取经验教训"""
    lessons = []

    # 从成功任务中学习
    for result in execution_results:
        if result.get("status") == TaskStatus.COMPLETED:
            agent_name = result.get("agent_name", "")
            duration = result.get("duration_ms", 0)

            if duration < 100:
                lessons.append(f"{agent_name} 执行速度极快（{duration}ms），可优先使用")
            elif duration > 5000:
                lessons.append(f"{agent_name} 执行耗时较长（{duration}ms），考虑优化")

    # 从失败任务中学习
    for failed in failed_tasks:
        reason = failed.get("reason", failed.get("error", "未知原因"))
        if "审批" in str(reason):
            lessons.append("高风险任务需要提前准备审批流程")
        elif "超时" in str(reason):
            lessons.append("任务执行可能超时，需要设置合理的超时时间")

    # 从指标变化中学习
    for category, metrics in metric_changes.items():
        for metric, data in metrics.items():
            if data.get("trend") == "up" and data.get("change_pct", 0) > 5:
                lessons.append(f"{category}.{metric} 上升 {data['change_pct']}%，策略有效")
            elif data.get("trend") == "down" and data.get("change_pct", 0) < -5:
                lessons.append(f"{category}.{metric} 下降 {data['change_pct']}%，需要进一步优化")

    # 通用经验
    if not lessons:
        lessons.append("本次执行无明显经验教训，建议持续监控")

    return lessons


def _generate_future_recommendations(
    lessons: list[str],
    metric_changes: dict,
) -> list[str]:
    """生成未来建议"""
    recommendations = []

    # 基于经验的建议
    for lesson in lessons:
        if "审批" in lesson:
            recommendations.append("建立常规审批流程，预先审批高风险任务")
        elif "优化" in lesson:
            recommendations.append("持续优化Agent执行策略，提高效率")

    # 基于指标的建议
    for category, metrics in metric_changes.items():
        for metric, data in metrics.items():
            if data.get("trend") == "down":
                recommendations.append(f"重点关注{category}.{metric}的下降趋势")

    if not recommendations:
        recommendations.append("继续当前策略，保持监控")

    return recommendations


def feedback_loop(
    plan_id: str,
    evaluation_result: dict,
    plan_tasks: list[dict],
) -> str:
    """
    Feedback Loop - 将执行经验写入策略记忆

    这是自主增长闭环的关键：
    执行结果 → 评估 → 经验总结 → 写入Memory → 未来参考

    Args:
        plan_id: 计划ID
        evaluation_result: 评估结果
        plan_tasks: 计划任务列表

    Returns:
        策略记忆ID
    """
    try:
        # 提取策略信息
        strategy_type = _infer_strategy_type(plan_tasks)
        strategy_name = f"增长计划_{plan_id[:8]}"

        # 构建策略详情
        strategy = {
            "plan_id": plan_id,
            "tasks": [
                {"name": t.get("task_name", ""), "agent": t.get("agent_name", "")}
                for t in plan_tasks
            ],
            "goal": evaluation_result.get("plan_id", ""),
        }

        # 构建结果
        result = {
            "effect_score": evaluation_result.get("effect_score", 0),
            "effect_summary": evaluation_result.get("effect_summary", ""),
            "metric_changes": evaluation_result.get("metric_changes", {}),
        }

        # 判断结果
        effect_score = evaluation_result.get("effect_score", 0)
        outcome = "success" if effect_score >= 60 else "partial" if effect_score >= 30 else "failure"

        # 提取标签
        tags = _extract_tags_from_tasks(plan_tasks)

        # 写入策略记忆
        memory_id = growth_db.add_strategy_memory(
            strategy_type=strategy_type,
            strategy_name=strategy_name,
            strategy=strategy,
            result=result,
            outcome=outcome,
            score=effect_score,
            lessons=evaluation_result.get("lessons_learned", []),
            tags=tags,
        )

        logger.info(
            f"[FeedbackLoop] 策略记忆已更新: {memory_id}, "
            f"结果={outcome}, 评分={effect_score}"
        )

        return memory_id

    except Exception as e:
        logger.error(f"[FeedbackLoop] 写入策略记忆失败: {e}")
        return ""


def _infer_strategy_type(tasks: list[dict]) -> str:
    """从任务推断策略类型"""
    if not tasks:
        return "general"

    agent_types = set(t.get("agent_name", "") for t in tasks)

    if "sales_agent" in agent_types:
        return "sales_optimization"
    if "advertising_agent" in agent_types:
        return "advertising_optimization"
    if "content_agent" in agent_types:
        return "content_marketing"
    if "competitive_agent" in agent_types:
        return "competitive_response"
    if "user_agent" in agent_types:
        return "user_growth"

    return "general"


def _extract_tags_from_tasks(tasks: list[dict]) -> list[str]:
    """从任务提取标签"""
    tags = set()
    for task in tasks:
        task_type = task.get("task_type", "")
        agent_name = task.get("agent_name", "")
        if task_type:
            tags.add(task_type)
        if agent_name:
            tags.add(agent_name)
    return list(tags)
