"""
Recommendation Agent - AI 推荐Agent

职责：
1. 基于预测结果和当前状态，生成可执行的增长策略
2. 结合 Agent 历史分析（Insight、Strategy、Competitive 等）
3. 输出带优先级的行动建议
4. 支持自动决策（Agent Decides）和人工审核（Human-in-the-loop）

输出格式：
{
    "strategy": "growth_plan",
    "recommendations": [
        {
            "action": "optimize_ad_bidding",
            "target": "high_risk_users",
            "priority": "high",
            "reason": "ROI 下降且有优化空间",
            "expected_impact": {
                "metric": "ROI",
                "value": "+15%"
            },
            "implementation_steps": [...]
        }
    ],
    "decision_summary": "...",
    "confidence": 0.85
}
"""

from datetime import datetime
from typing import Optional

from app.logger import logger
from states.agent_state import AgentState


class RecommendationAgent:
    """AI 推荐Agent - 智能策略推荐"""

    # 策略模板库
    STRATEGY_LIBRARY = {
        "sales_decline": {
            "name": "销售下滑应对",
            "triggers": ["销售下降", "GMV下降", "销量下滑", "strong_down", "down"],
            "recommendations": [
                {
                    "action": "优化广告出价策略",
                    "target": "搜索广告",
                    "priority": "high",
                    "description": "降低高CPC词出价，提升ROI",
                    "implementation": [
                        "分析TOP20高消耗低转化关键词",
                        "降低出价15-25%",
                        "增加长尾词投放",
                    ],
                    "expected_impact": {"ctr": "+5%", "cpc": "-15%", "roi": "+20%"},
                    "risk_level": "medium",
                },
                {
                    "action": "推出限时促销",
                    "target": "全渠道",
                    "priority": "high",
                    "description": "发起满减/折扣活动刺激转化",
                    "implementation": [
                        "设计促销活动页面",
                        "设置优惠规则（满199减30）",
                        "同步投放广告素材",
                    ],
                    "expected_impact": {"gmv": "+20-35%", "orders": "+15-25%"},
                    "risk_level": "low",
                },
            ],
        },
        "churn_risk": {
            "name": "用户流失应对",
            "triggers": ["流失", "churn", "risk_user", "沉默用户"],
            "recommendations": [
                {
                    "action": "发送召回优惠券",
                    "target": "高风险用户",
                    "priority": "high",
                    "description": "为流失风险用户发放专属优惠券",
                    "implementation": [
                        "筛选高风险用户名单",
                        "发放专属优惠券（平均消费额20%）",
                        "设置7天有效期",
                    ],
                    "expected_impact": {"recall_rate": "15-25%"},
                    "risk_level": "low",
                },
                {
                    "action": "召回广告投放",
                    "target": "中高风险用户",
                    "priority": "high",
                    "description": "向流失用户投放召回广告",
                    "implementation": [
                        "创建召回广告活动",
                        "定向过去30天活跃用户",
                        "展示新品和优惠信息",
                    ],
                    "expected_impact": {"recall_rate": "10-15%"},
                    "risk_level": "medium",
                },
            ],
        },
        "product_opportunity": {
            "name": "商品增长机会",
            "triggers": ["爆款", "潜力", "机会", "增长机会", "growth_opportunity"],
            "recommendations": [
                {
                    "action": "扩大推广资源",
                    "target": "潜力商品",
                    "priority": "high",
                    "description": "加大潜力商品的广告投放和曝光",
                    "implementation": [
                        "增加20-30%广告预算",
                        "创建专属推广计划",
                        "优化商品详情页",
                    ],
                    "expected_impact": {"sales": "+30-50%"},
                    "risk_level": "medium",
                },
                {
                    "action": "扩展销售渠道",
                    "target": "潜力商品",
                    "priority": "medium",
                    "description": "将潜力商品推向更多销售渠道",
                    "implementation": [
                        "评估新渠道可行性",
                        "准备渠道素材",
                        "制定渠道策略",
                    ],
                    "expected_impact": {"revenue": "+15-25%"},
                    "risk_level": "medium",
                },
            ],
        },
        "low_roi": {
            "name": "ROI优化",
            "triggers": ["ROI下降", "低ROI", "低效广告"],
            "recommendations": [
                {
                    "action": "暂停低效广告",
                    "target": "低效广告组",
                    "priority": "high",
                    "description": "暂停表现最差的20%广告，集中预算在高效广告",
                    "implementation": [
                        "分析所有广告ROI",
                        "暂停ROI<0.5的广告",
                        "将预算重新分配到ROI>2的广告",
                    ],
                    "expected_impact": {"roi": "+30-50%"},
                    "risk_level": "low",
                },
            ],
        },
        "content_improvement": {
            "name": "内容优化",
            "triggers": ["内容", "文案", "转化率低", "点击率低"],
            "recommendations": [
                {
                    "action": "A/B测试新文案",
                    "target": "营销内容",
                    "priority": "high",
                    "description": "生成多版本文案进行A/B测试",
                    "implementation": [
                        "生成3-5个版本的营销文案",
                        "设置A/B测试（各50%流量）",
                        "24-48小时后分析结果",
                    ],
                    "expected_impact": {"ctr": "+10-30%"},
                    "risk_level": "low",
                },
            ],
        },
    }

    def __init__(self):
        self._strategy_cache = {}

    def recommend(
        self,
        prediction_result: Optional[dict] = None,
        insight_result: Optional[dict] = None,
        strategy_result: Optional[dict] = None,
        competitive_result: Optional[dict] = None,
        context: Optional[dict] = None,
    ) -> dict:
        """
        根据多源分析结果生成推荐策略

        Args:
            prediction_result: 预测Agent结果
            insight_result: Insight Agent结果
            strategy_result: Strategy Agent结果
            competitive_result: Competitive Agent结果
            context: 其他上下文

        Returns:
            推荐策略结果
        """
        logger.info("[RecommendationAgent] 开始生成推荐策略...")

        try:
            all_recommendations = []

            # 1. 从预测结果生成推荐
            if prediction_result:
                pred_recs = self._generate_from_prediction(prediction_result)
                all_recommendations.extend(pred_recs)

            # 2. 从洞察结果生成推荐
            if insight_result:
                insight_recs = self._generate_from_insight(insight_result)
                all_recommendations.extend(insight_recs)

            # 3. 从策略结果生成推荐
            if strategy_result:
                strategy_recs = self._generate_from_strategy(strategy_result)
                all_recommendations.extend(strategy_recs)

            # 4. 去重和排序
            sorted_recs = self._deduplicate_and_sort(all_recommendations)

            # 5. 构建结果
            result = {
                "strategy": "ai_growth_recommendations",
                "recommendations": sorted_recs,
                "total_count": len(sorted_recs),
                "high_priority_count": sum(
                    1 for r in sorted_recs if r.get("priority") == "high"
                ),
                "confidence": self._calc_overall_confidence(sorted_recs),
                "decision_summary": self._build_decision_summary(sorted_recs),
                "generated_at": datetime.now().isoformat(),
                "agent_status": "success",
            }

            logger.info(
                f"[RecommendationAgent] 推荐完成: {result['total_count']}条建议, "
                f"{result['high_priority_count']}高优先级"
            )
            return result

        except Exception as e:
            logger.error(f"[RecommendationAgent] 推荐失败: {e}")
            return {
                "strategy": "error",
                "recommendations": [],
                "total_count": 0,
                "confidence": 0,
                "decision_summary": f"推荐失败: {e}",
                "agent_status": "error",
            }

    # ==================== 推荐生成方法 ====================

    def _generate_from_prediction(self, prediction: dict) -> list:
        """从预测结果生成推荐"""
        recs = []
        pred_type = prediction.get("type", "")
        pred_data = prediction.get("prediction", {})

        # 检查销售相关
        if pred_type == "sales_forecast":
            trend = pred_data.get("trend", "")
            if trend in ("strong_down", "down"):
                recs.extend(self._get_strategy_recs("sales_decline"))
            if pred_data.get("confidence", 0) < 0.6:
                recs.append({
                    "action": "补充销售数据",
                    "priority": "medium",
                    "description": "当前预测置信度较低，建议补充更多历史数据",
                    "source": "prediction_confidence_low",
                })

        # 检查流失相关
        if pred_type == "churn_prediction":
            risk_count = pred_data.get("summary", {}).get("high_risk_count", 0)
            if risk_count > 0:
                recs.extend(self._get_strategy_recs("churn_risk"))

        # 检查商品相关
        if pred_type == "product_growth_prediction":
            opportunities = pred_data.get("growth_opportunities", [])
            if opportunities:
                recs.extend(self._get_strategy_recs("product_opportunity"))

        return recs

    def _generate_from_insight(self, insight: dict) -> list:
        """从洞察结果生成推荐"""
        recs = []
        insights = insight.get("insights", [])

        for ins in insights:
            ins_type = ins.get("type", "")
            if "sales" in ins_type and "drop" in ins_type:
                recs.extend(self._get_strategy_recs("sales_decline"))
            elif "churn" in ins_type:
                recs.extend(self._get_strategy_recs("churn_risk"))
            elif "roi" in ins_type and "drop" in ins_type:
                recs.extend(self._get_strategy_recs("low_roi"))

        return recs

    def _generate_from_strategy(self, strategy: dict) -> list:
        """从策略结果生成推荐"""
        recs = []
        action_plan = strategy.get("action_plan", [])

        for action in action_plan:
            if isinstance(action, dict) and action.get("name"):
                recs.append({
                    "action": action["name"],
                    "priority": action.get("priority", "medium"),
                    "description": action.get("description", ""),
                    "source": "strategy_agent",
                })

        return recs

    def _get_strategy_recs(self, strategy_key: str) -> list:
        """获取策略模板推荐"""
        strategy = self.STRATEGY_LIBRARY.get(strategy_key)
        if not strategy:
            return []

        recs = []
        for template in strategy.get("recommendations", []):
            rec = {
                "action": template["action"],
                "target": template["target"],
                "priority": template["priority"],
                "description": template["description"],
                "implementation": template.get("implementation", []),
                "expected_impact": template.get("expected_impact", {}),
                "risk_level": template.get("risk_level", "medium"),
                "source": f"strategy_{strategy_key}",
            }
            recs.append(rec)

        return recs

    # ==================== 排序和去重 ====================

    def _deduplicate_and_sort(self, recommendations: list) -> list:
        """去重并按优先级排序"""
        seen = set()
        unique = []

        # 去重（基于action + target组合）
        for rec in recommendations:
            key = f"{rec.get('action', '')}_{rec.get('target', '')}"
            if key not in seen:
                seen.add(key)
                unique.append(rec)

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        unique.sort(key=lambda r: priority_order.get(r.get("priority", "low"), 2))

        return unique

    def _calc_overall_confidence(self, recommendations: list) -> float:
        """计算整体置信度"""
        if not recommendations:
            return 0.0

        # 高优先级建议越多，置信度越高
        high_count = sum(1 for r in recommendations if r.get("priority") == "high")
        total = len(recommendations)

        base_confidence = 0.6
        confidence_boost = min(high_count * 0.05, 0.2)

        return min(0.95, round(base_confidence + confidence_boost, 2))

    def _build_decision_summary(self, recommendations: list) -> str:
        """构建决策摘要"""
        if not recommendations:
            return "当前无需要处理的问题，系统运行正常"

        high = [r for r in recommendations if r.get("priority") == "high"]
        medium = [r for r in recommendations if r.get("priority") == "medium"]

        parts = [f"共生成 {len(recommendations)} 条建议"]

        if high:
            actions = [r["action"] for r in high[:3]]
            parts.append(f"高优先级: {', '.join(actions)}")

        if medium:
            actions = [r["action"] for r in medium[:2]]
            parts.append(f"中优先级: {', '.join(actions)}")

        parts.append("建议优先处理高优先级事项")

        return "; ".join(parts)


# ==================== LangGraph 节点 ====================

def recommendation_agent_node(state: AgentState) -> AgentState:
    """
    Recommendation Agent 节点 - 智能策略推荐

    Args:
        state: 当前 AgentState

    Returns:
        更新后的 AgentState
    """
    logger.info("[RecommendationAgentNode] 开始生成推荐策略...")

    try:
        agent = RecommendationAgent()

        prediction_result = state.get("prediction_result")
        insight_result = state.get("insight_result")
        strategy_result = state.get("strategy_result")
        competitive_result = state.get("competitive_result")

        result = agent.recommend(
            prediction_result=prediction_result,
            insight_result=insight_result,
            strategy_result=strategy_result,
            competitive_result=competitive_result,
            context={
                "user_query": state.get("user_query", ""),
                "task_type": state.get("task_type", ""),
            },
        )

        state["recommendation_result"] = result
        state["agents_used"] = state.get("agents_used", []) + ["recommendation_agent"]

        logger.info(f"[RecommendationAgentNode] 推荐策略生成完成")
        return state

    except Exception as e:
        logger.error(f"[RecommendationAgentNode] 推荐策略生成失败: {e}")
        state["recommendation_result"] = {
            "strategy": "error",
            "error": str(e),
            "agent_status": "error",
        }
        return state