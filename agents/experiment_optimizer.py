"""
Experiment Optimizer - 实验优化器Agent

职责：
1. 分析A/B测试结果
2. 自动判断实验继续/停止/全量推广
3. 优化实验参数（样本量、周期、指标）
4. 生成实验报告和决策建议

输出格式：
{
    "experiment_id": "...",
    "status": "decision_made",
    "decision": "launch|continue|stop|expand",
    "confidence": 0.85,
    "analysis": {
        "metric_results": {...},
        "statistical_significance": {...},
        "segment_analysis": {...}
    },
    "recommendations": [...]
}
"""

import uuid
import json
from datetime import datetime
from typing import Optional

from app.logger import logger
from states.agent_state import AgentState
from ml.model_service import ModelService
from database.prediction_models import PredictionDatabase


class ExperimentOptimizer:
    """实验优化器"""

    # 决策阈值
    LAUNCH_LIFT_THRESHOLD = 0.10  # 10% lift 全量推广
    CONTINUE_LIFT_THRESHOLD = 0.02  # 2% lift 继续观察
    P_VALUE_THRESHOLD = 0.05  # 统计显著性水平
    MIN_SAMPLE_SIZE = 300  # 最小样本量
    MAX_EXPERIMENT_DAYS = 14  # 最长实验天数

    def __init__(self, model_service: Optional[ModelService] = None):
        self.model_service = model_service or ModelService()
        self.db = PredictionDatabase()

    def analyze_experiment(
        self,
        experiment_id: str = "",
        experiment_name: str = "",
        metric: str = "CTR",
        control_value: float = 0,
        treatment_value: float = 0,
        control_users: int = 0,
        treatment_users: int = 0,
        experiment_data: Optional[dict] = None,
        tenant_id: str = "",
        user_id: str = "",
    ) -> dict:
        """
        分析A/B实验并做出决策

        Args:
            experiment_id: 实验ID
            experiment_name: 实验名称
            metric: 指标名称
            control_value: 对照组指标值
            treatment_value: 实验组指标值
            control_users: 对照组用户数
            treatment_users: 实验组用户数
            experiment_data: 额外实验数据
            tenant_id: 租户ID
            user_id: 用户ID

        Returns:
            实验分析结果
        """
        logger.info(
            f"[ExperimentOptimizer] 开始分析实验: "
            f"id={experiment_id or 'new'}, metric={metric}"
        )

        try:
            # 1. 生成实验ID（如果没有）
            if not experiment_id:
                experiment_id = f"exp_{datetime.now().strftime('%Y%m%d%H%M%S')}_{str(uuid.uuid4())[:6]}"

            # 2. 计算统计数据
            sample_size = control_users + treatment_users
            lift = (treatment_value - control_value) / max(control_value, 0.001)

            # 3. 调用 ModelService 评估
            result = self.model_service.evaluate_experiment(
                experiment_id=experiment_id,
                metric=metric,
                control_value=control_value,
                treatment_value=treatment_value,
                sample_size=sample_size,
                tenant_id=tenant_id,
                user_id=user_id,
            )

            if result["success"]:
                evaluation = result["data"]
            else:
                # 使用内置评估
                evaluation = self._fallback_evaluation(
                    metric, control_value, treatment_value, sample_size
                )

            # 4. 生成完整分析报告
            analysis = {
                "experiment_id": experiment_id,
                "experiment_name": experiment_name or experiment_id,
                "metric": metric,
                "status": "decision_made",
                "created_at": datetime.now().isoformat(),
                "analysis": {
                    "control": {
                        "value": round(control_value, 4),
                        "users": control_users,
                        "confidence_interval": self._calc_confidence_interval(
                            control_value, control_users
                        ),
                    },
                    "treatment": {
                        "value": round(treatment_value, 4),
                        "users": treatment_users,
                        "confidence_interval": self._calc_confidence_interval(
                            treatment_value, treatment_users
                        ),
                    },
                    "lift_percent": round(lift * 100, 2),
                    "sample_size": sample_size,
                    "p_value": evaluation.get("p_value", 1.0),
                    "is_significant": evaluation.get("p_value", 1.0) < self.P_VALUE_THRESHOLD,
                    "has_enough_data": sample_size >= self.MIN_SAMPLE_SIZE,
                },
                "decision": {
                    "type": evaluation.get("decision", "continue"),
                    "reasoning": evaluation.get("reasoning", ""),
                    "confidence": evaluation.get("confidence", 0),
                },
                "recommendations": self._build_recommendations(
                    evaluation, metric, experiment_data or {}
                ),
                "next_actions": self._build_next_actions(
                    evaluation, experiment_data or {}
                ),
            }

            logger.info(
                f"[ExperimentOptimizer] 实验分析完成: "
                f"decision={analysis['decision']['type']}, "
                f"lift={analysis['analysis']['lift_percent']}%"
            )

            return analysis

        except Exception as e:
            logger.error(f"[ExperimentOptimizer] 实验分析失败: {e}")
            return {
                "experiment_id": experiment_id or "unknown",
                "status": "error",
                "decision": {"type": "error", "reasoning": str(e)},
                "error": str(e),
            }

    def create_experiment_plan(
        self,
        hypothesis: str,
        metric: str = "CTR",
        target_days: int = 7,
        expected_lift: float = 0.10,
        traffic_split: float = 0.5,
    ) -> dict:
        """
        创建实验计划

        Args:
            hypothesis: 假设
            metric: 关键指标
            target_days: 目标实验天数
            expected_lift: 预期提升幅度
            traffic_split: 流量分配比例

        Returns:
            实验计划
        """
        experiment_id = f"exp_plan_{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 计算所需样本量（简化版）
        base_sample = self.MIN_SAMPLE_SIZE
        if expected_lift > 0.15:
            base_sample = max(200, int(300 / expected_lift))

        return {
            "experiment_id": experiment_id,
            "status": "planned",
            "hypothesis": hypothesis,
            "metric": metric,
            "expected_lift": expected_lift,
            "sample_size_needed": base_sample,
            "traffic_split": traffic_split,
            "duration_days": min(target_days, self.MAX_EXPERIMENT_DAYS),
            "decision_threshold": {
                "p_value": self.P_VALUE_THRESHOLD,
                "lift_launch": self.LAUNCH_LIFT_THRESHOLD,
                "lift_continue": self.CONTINUE_LIFT_THRESHOLD,
            },
            "created_at": datetime.now().isoformat(),
        }

    # ==================== 辅助方法 ====================

    def _fallback_evaluation(
        self,
        metric: str,
        control_value: float,
        treatment_value: float,
        sample_size: int,
    ) -> dict:
        """降级评估（不依赖ModelService）"""
        lift = (treatment_value - control_value) / max(control_value, 0.001)

        if sample_size >= self.MIN_SAMPLE_SIZE and lift > self.LAUNCH_LIFT_THRESHOLD:
            decision = "launch"
            reasoning = f"效果显著，建议全量推广"
        elif sample_size >= self.MIN_SAMPLE_SIZE and lift > self.CONTINUE_LIFT_THRESHOLD:
            decision = "continue"
            reasoning = f"有正向效果，继续观察"
        elif sample_size < self.MIN_SAMPLE_SIZE:
            decision = "continue"
            reasoning = f"样本量不足（{sample_size}<{self.MIN_SAMPLE_SIZE}），需继续收集数据"
        else:
            decision = "stop"
            reasoning = f"效果不显著或为负，建议停止"

        return {
            "decision": decision,
            "reasoning": reasoning,
            "p_value": 0.05 if sample_size >= self.MIN_SAMPLE_SIZE else 1.0,
            "confidence": min(0.95, sample_size / (self.MIN_SAMPLE_SIZE * 2)),
        }

    @staticmethod
    def _calc_confidence_interval(value: float, users: int) -> dict:
        """计算置信区间（简化版）"""
        if users <= 0:
            return {"lower": 0, "upper": 0, "width": 0}

        # 95% 置信区间（假设正态分布）
        margin = 1.96 * max(value * 0.1, 0.001) / (users ** 0.5)
        return {
            "lower": round(value - margin, 4),
            "upper": round(value + margin, 4),
            "width": round(margin * 2, 4),
        }

    def _build_recommendations(
        self, evaluation: dict, metric: str, experiment_data: dict
    ) -> list:
        """构建实验建议"""
        decision = evaluation.get("decision", "continue")
        lift = evaluation.get("lift_percent", 0)

        recs = []

        if decision == "launch":
            recs.extend([
                {
                    "action": "全量推广",
                    "priority": "high",
                    "description": f"实验组{metric}提升{lift:.1f}%，已达全量标准",
                    "steps": [
                        "将实验组配置应用到全量用户",
                        "设置监控告警",
                        "记录成功经验",
                    ],
                },
                {
                    "action": "更新营销策略",
                    "priority": "medium",
                    "description": "将实验成功方案作为营销策略的一部分",
                },
            ])
        elif decision == "continue":
            recs.extend([
                {
                    "action": "延长实验",
                    "priority": "medium",
                    "description": "当前样本量不足，建议继续收集数据",
                    "steps": [
                        "设置数据截止时间",
                        "每日监控关键指标",
                    ],
                },
            ])
        elif decision == "stop":
            recs.extend([
                {
                    "action": "停止实验",
                    "priority": "low",
                    "description": "效果未达预期，建议调整方案",
                    "steps": [
                        "分析失败原因",
                        "总结经验教训",
                        "设计新方案",
                    ],
                },
            ])

        return recs

    def _build_next_actions(
        self, evaluation: dict, experiment_data: dict
    ) -> list:
        """构建下一步行动"""
        decision = evaluation.get("decision", "continue")

        actions = [
            {"timeframe": "立即", "action": "通知相关团队实验结果"},
        ]

        if decision == "launch":
            actions.append({
                "timeframe": "1-3天",
                "action": "完成全量推广部署",
            })
            actions.append({
                "timeframe": "1周内",
                "action": "创建后续监控看板",
            })
        elif decision == "continue":
            actions.append({
                "timeframe": "每日",
                "action": "检查实验数据是否达到显著性",
            })
        elif decision == "stop":
            actions.append({
                "timeframe": "3天内",
                "action": "召开实验复盘会议",
            })

        return actions


# ==================== LangGraph 节点 ====================

def experiment_optimizer_node(state: AgentState) -> AgentState:
    """
    Experiment Optimizer 节点 - 实验优化分析

    Args:
        state: 当前 AgentState

    Returns:
        更新后的 AgentState
    """
    logger.info("[ExperimentOptimizerNode] 开始实验优化分析...")

    try:
        optimizer = ExperimentOptimizer()

        experiment_data = state.get("experiment_data", {})
        experiment_id = state.get("experiment_id", "")
        user_query = state.get("user_query", "")

        # 如果查询涉及实验
        experiment_keywords = ["实验", "ab测试", "a/b", "对照组", "实验组"]
        is_experiment_query = any(kw in user_query.lower() for kw in experiment_keywords)

        if not is_experiment_query and not experiment_data:
            # 不是实验相关查询，跳过
            state["experiment_result"] = {
                "status": "skipped",
                "reason": "当前查询不涉及实验分析",
            }
            return state

        # 分析实验
        result = optimizer.analyze_experiment(
            experiment_id=experiment_id,
            experiment_name=experiment_data.get("name", ""),
            metric=experiment_data.get("metric", "CTR"),
            control_value=experiment_data.get("control_value", 0),
            treatment_value=experiment_data.get("treatment_value", 0),
            control_users=experiment_data.get("control_users", 0),
            treatment_users=experiment_data.get("treatment_users", 0),
            experiment_data=experiment_data,
            tenant_id=state.get("tenant_id", ""),
            user_id=state.get("user_id", ""),
        )

        state["experiment_result"] = result
        state["agents_used"] = state.get("agents_used", []) + ["experiment_optimizer"]

        logger.info(f"[ExperimentOptimizerNode] 实验分析完成: {result.get('decision', {}).get('type')}")
        return state

    except Exception as e:
        logger.error(f"[ExperimentOptimizerNode] 实验分析失败: {e}")
        state["experiment_result"] = {
            "status": "error",
            "error": str(e),
        }
        return state


# ==================== 便捷函数 ====================

def run_experiment_analysis(
    control_value: float,
    treatment_value: float,
    sample_size: int,
    metric: str = "CTR",
) -> dict:
    """便捷的实验分析调用"""
    optimizer = ExperimentOptimizer()
    return optimizer.analyze_experiment(
        metric=metric,
        control_value=control_value,
        treatment_value=treatment_value,
        control_users=sample_size // 2,
        treatment_users=sample_size // 2,
    )