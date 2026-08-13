"""
Prediction Agent - AI 预测Agent

职责：
1. 理解用户意图，识别预测类型（销售/流失/商品）
2. 调用 ModelService 执行预测
3. 生成结构化预测报告
4. 可以独立运行或集成到 LangGraph 工作流

预测类型识别：
- "销售"/"GMV"/"预测"/"趋势" -> sales_forecast
- "流失"/"用户"/"召回"/"风险" -> churn_prediction
- "商品"/"爆款"/"潜力"/"增长" -> product_growth_prediction

输出格式：
{
    "prediction": {...},
    "insights": [...],
    "confidence": 0.85,
    "recommendations": [...],
    "agent_status": "success",
}
"""

from datetime import datetime
from typing import Optional

from app.logger import logger
from states.agent_state import AgentState
from ml.model_service import ModelService


class PredictionAgent:
    """AI 预测Agent"""

    PREDICTION_KEYWORDS = {
        "sales": ["销售", "gmv", "销售预测", "销售趋势", "销量", "业绩预测", "增长预测", "预测销售"],
        "churn": ["流失", "召回", "用户风险", "用户流失", "客户流失", "留存", "活跃用户", "沉默用户"],
        "product": ["爆款", "潜力", "商品预测", "增长机会", "重点推广", "热销", "潜力商品", "增长商品"],
    }

    def __init__(self, model_service: Optional[ModelService] = None):
        self.model_service = model_service or ModelService()

    def detect_prediction_type(self, query: str) -> str:
        """
        识别用户意图对应的预测类型

        Args:
            query: 用户输入

        Returns:
            预测类型: sales / churn / product / combined
        """
        query_lower = query.lower().lower()

        scores = {}
        for ptype, keywords in self.PREDICTION_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw.lower() in query_lower)
            scores[ptype] = score

        max_score = max(scores.values()) if scores else 0
        if max_score == 0:
            return "combined"

        # 所有达到阈值的类型（>=1）
        matched = [k for k, v in scores.items() if v >= 1]

        if len(matched) >= 2:
            return "combined"
        return matched[0]

    def predict(
        self,
        query: str = "",
        prediction_type: str = "",
        tenant_id: str = "",
        user_id: str = "",
        trace_id: str = "",
    ) -> dict:
        """
        执行预测

        Args:
            query: 用户输入
            prediction_type: 预测类型（可选，不指定则自动识别）
            tenant_id: 租户ID
            user_id: 用户ID
            trace_id: Trace ID

        Returns:
            预测结果
        """
        logger.info(f"[PredictionAgent] 开始预测: query='{query[:50]}...', type={prediction_type or 'auto'}")

        if not prediction_type:
            prediction_type = self.detect_prediction_type(query)

        try:
            if prediction_type == "sales":
                result = self._predict_sales(query, tenant_id, user_id, trace_id)
            elif prediction_type == "churn":
                result = self._predict_churn(tenant_id, user_id, trace_id)
            elif prediction_type == "product":
                result = self._predict_product(query, tenant_id, user_id, trace_id)
            elif prediction_type == "combined":
                result = self._predict_combined(query, tenant_id, user_id, trace_id)
            else:
                result = self._predict_sales(query, tenant_id, user_id, trace_id)

            logger.info(f"[PredictionAgent] 预测完成: type={prediction_type}, confidence={result.get('confidence', 0):.2f}")
            return result

        except Exception as e:
            logger.error(f"[PredictionAgent] 预测失败: {e}")
            return {
                "type": prediction_type,
                "prediction": None,
                "error": str(e),
                "confidence": 0,
                "insights": [],
                "recommendations": [],
                "agent_status": "error",
            }

    def _predict_sales(self, query: str, tenant_id: str, user_id: str, trace_id: str) -> dict:
        """执行销售预测"""
        # 解析预测天数
        days = self._extract_days(query)
        days = max(1, min(days, 30))

        result = self.model_service.predict_sales(
            days_ahead=days,
            tenant_id=tenant_id,
            user_id=user_id,
            trace_id=trace_id,
        )

        if not result["success"]:
            return self._build_error_result("sales", result.get("error", ""))

        prediction = result["data"]
        insights = prediction.get("factors", [])

        return {
            "type": "sales_forecast",
            "prediction": prediction,
            "prediction_type": "sales",
            "forecast": prediction.get("forecast", ""),
            "trend": prediction.get("trend", ""),
            "confidence": prediction.get("confidence", 0),
            "insights": insights,
            "recommendations": self._build_sales_recommendations(prediction),
            "agent_status": "success",
            "summary": self._build_sales_summary(prediction),
        }

    def _predict_churn(self, tenant_id: str, user_id: str, trace_id: str) -> dict:
        """执行用户流失预测"""
        result = self.model_service.predict_churn(
            tenant_id=tenant_id,
            user_id=user_id,
            trace_id=trace_id,
        )

        if not result["success"]:
            return self._build_error_result("churn", result.get("error", ""))

        prediction = result["data"]
        summary = prediction.get("summary", {})

        return {
            "type": "churn_prediction",
            "prediction": prediction,
            "prediction_type": "churn",
            "confidence": prediction.get("confidence", 0),
            "insights": self._build_churn_insights(summary),
            "recommendations": prediction.get("recommendations", []),
            "risk_segments": prediction.get("risk_segments", []),
            "overall_risk": prediction.get("overall_risk", {"risk_level": "unknown"}),
            "agent_status": "success",
            "summary": self._build_churn_summary(prediction),
        }

    def _predict_product(self, query: str, tenant_id: str, user_id: str, trace_id: str) -> dict:
        """执行商品增长预测"""
        category = self._extract_category(query)

        result = self.model_service.predict_product_growth(
            category=category,
            tenant_id=tenant_id,
            user_id=user_id,
            trace_id=trace_id,
        )

        if not result["success"]:
            return self._build_error_result("product", result.get("error", ""))

        prediction = result["data"]

        return {
            "type": "product_growth_prediction",
            "prediction": prediction,
            "prediction_type": "product",
            "top_opportunities": prediction.get("growth_opportunities", []),
            "declining_products": prediction.get("decline_risks", []),
            "confidence": prediction.get("confidence", 0),
            "insights": self._build_product_insights(prediction),
            "recommendations": self._build_product_recommendations(prediction),
            "agent_status": "success",
            "summary": self._build_product_summary(prediction),
        }

    def _predict_combined(self, query: str, tenant_id: str, user_id: str, trace_id: str) -> dict:
        """执行组合预测"""
        results = {}

        # 并行执行三类预测
        sales_result = self._predict_sales(query, tenant_id, user_id, trace_id)
        churn_result = self._predict_churn(tenant_id, user_id, trace_id)
        product_result = self._predict_product(query, tenant_id, user_id, trace_id)

        all_insights = []
        all_recommendations = []

        for rtype, r in [("sales", sales_result), ("churn", churn_result), ("product", product_result)]:
            if r.get("agent_status") == "success":
                results[rtype] = r
                all_insights.extend(r.get("insights", []))
                all_recommendations.extend(r.get("recommendations", []))

        # 按置信度排序推荐
        confidence = sum(
            r.get("confidence", 0) for r in results.values()
        ) / max(len(results), 1)

        return {
            "type": "combined_prediction",
            "predictions": results,
            "prediction": {
                "sales": sales_result.get("prediction"),
                "churn": churn_result.get("prediction"),
                "product": product_result.get("prediction"),
            },
            "confidence": round(confidence, 2),
            "insights": all_insights[:10],
            "recommendations": all_recommendations[:10],
            "agent_status": "success",
            "summary": f"综合预测完成：{len(results)}项预测成功，发现{len(all_insights)}条洞察，{len(all_recommendations)}条建议",
        }

    # ==================== 辅助方法 ====================

    @staticmethod
    def _extract_days(query: str) -> int:
        """从查询中提取天数"""
        import re

        # "7天"、"一周"、"一个月"、"30天"
        if "一周" in query or "7天" in query or "一周" in query:
            return 7
        if "两周" in query or "14天" in query:
            return 14
        if "一个月" in query or "30天" in query or "下月" in query or "下个月" in query:
            return 30
        if "3天" in query:
            return 3

        # 尝试匹配数字
        match = re.search(r"(\d+)\s*天", query)
        if match:
            days = int(match.group(1))
            return max(1, min(days, 30))

        return 7  # 默认7天

    @staticmethod
    def _extract_category(query: str) -> str:
        """从查询中提取商品分类"""
        categories = ["防晒", "母婴", "辅食", "洗护", "用品", "零食", "童装"]
        for cat in categories:
            if cat in query:
                return cat
        return ""

    @staticmethod
    def _build_error_result(prediction_type: str, error: str) -> dict:
        """构建错误结果"""
        return {
            "type": prediction_type,
            "prediction": None,
            "error": error,
            "confidence": 0,
            "insights": [],
            "recommendations": [],
            "agent_status": "error",
            "summary": f"预测失败: {error}",
        }

    @staticmethod
    def _build_sales_summary(prediction: dict) -> str:
        """构建销售预测摘要"""
        total = prediction.get("predicted_total_gmv", 0)
        trend_desc = prediction.get("trend_description", "")
        confidence = prediction.get("confidence", 0)
        period = prediction.get("period", "")

        if total:
            return f"{period}预计GMV {total:,.0f}元，{trend_desc}，置信度{confidence:.0%}"
        return "销售预测完成"

    @staticmethod
    def _build_sales_recommendations(prediction: dict) -> list:
        """构建销售预测建议"""
        recs = []
        trend = prediction.get("trend", "")

        if trend in ("strong_down", "down"):
            recs.append({
                "action": "优化广告投放",
                "priority": "high",
                "reason": "销售呈下降趋势，需及时调整策略",
            })
            recs.append({
                "action": "推出限时促销",
                "priority": "medium",
                "reason": "通过折扣刺激购买",
            })

        if prediction.get("confidence", 0) < 0.6:
            recs.append({
                "action": "收集更多数据",
                "priority": "medium",
                "reason": "预测置信度较低，建议补充数据后重新预测",
            })

        return recs

    @staticmethod
    def _build_churn_insights(summary: dict) -> list:
        """构建流失洞察"""
        insights = []
        high = summary.get("high_risk_count", 0)
        medium = summary.get("medium_risk_count", 0)
        rate = summary.get("estimated_churn_rate", 0)

        if high > 0:
            insights.append({
                "type": "high_churn_risk",
                "level": "critical",
                "title": f"{high} 名高风险用户",
                "description": f"流失概率>70%，需立即召回",
            })

        if medium > 0:
            insights.append({
                "type": "medium_churn_risk",
                "level": "warning",
                "title": f"{medium} 名中风险用户",
                "description": f"流失概率40-70%，建议关注",
            })

        if rate > 0.1:
            insights.append({
                "type": "high_churn_rate",
                "level": "warning",
                "title": f"预估流失率 {rate:.1%}",
                "description": "流失率较高，需加强用户运营",
            })

        return insights

    @staticmethod
    def _build_churn_summary(prediction: dict) -> str:
        """构建流失预测摘要"""
        summary = prediction.get("summary", {})
        high = summary.get("high_risk_count", 0)
        total = summary.get("total_users_analyzed", 0)

        return f"分析 {total} 名用户，{high} 名高风险，建议立即启动召回"

    @staticmethod
    def _build_product_insights(prediction: dict) -> list:
        """构建商品洞察"""
        insights = []
        opportunities = prediction.get("growth_opportunities", [])
        risks = prediction.get("decline_risks", [])

        if opportunities:
            top = opportunities[0]
            insights.append({
                "type": "growth_opportunity",
                "level": "positive",
                "title": f"爆款潜力商品: {top.get('name', top.get('product_id', '未知'))}",
                "description": f"增长分 {top.get('growth_score', 0):.0%}，建议重点推广",
            })

        if risks:
            top = risks[0]
            insights.append({
                "type": "decline_risk",
                "level": "warning",
                "title": f"下降风险商品: {top.get('name', top.get('product_id', '未知'))}",
                "description": f"需分析原因并采取措施",
            })

        return insights

    @staticmethod
    def _build_product_recommendations(prediction: dict) -> list:
        """构建商品建议"""
        recs = []
        opportunities = prediction.get("growth_opportunities", [])

        for opp in opportunities[:2]:
            recs.append({
                "product_id": opp.get("product_id", ""),
                "action": "增加库存+推广",
                "priority": "high",
                "reason": f"{opp.get('name', '')} 增长潜力高",
                "recommendations": opp.get("recommendations", [])[:2],
            })

        return recs

    @staticmethod
    def _build_product_summary(prediction: dict) -> str:
        """构建商品预测摘要"""
        opportunities = prediction.get("growth_opportunities", [])
        risks = prediction.get("decline_risks", [])
        total = len(opportunities) + len(risks)

        return f"发现 {len(opportunities)} 个增长机会，{len(risks)} 个下降风险商品"


# ==================== LangGraph 节点 ====================

def prediction_agent_node(state: AgentState) -> AgentState:
    """
    Prediction Agent 节点 - AI 预测分析

    集成到 LangGraph 工作流中

    Args:
        state: 当前 AgentState

    Returns:
        更新后的 AgentState
    """
    logger.info("[PredictionAgentNode] 开始执行预测分析...")

    user_query = state.get("user_query", "")
    task_type = state.get("task_type", "")

    try:
        agent = PredictionAgent()

        # 从任务类型推断预测类型
        prediction_type = ""
        if "predict" in task_type or "forecast" in task_type:
            prediction_type = task_type.replace("predict_", "").replace("forecast_", "")
        elif "sales" in task_type:
            prediction_type = "sales"
        elif "churn" in task_type or "user" in task_type:
            prediction_type = "churn"
        elif "product" in task_type:
            prediction_type = "product"

        result = agent.predict(
            query=user_query,
            prediction_type=prediction_type,
            tenant_id=state.get("tenant_id", ""),
            user_id=state.get("user_id", ""),
            trace_id=state.get("trace_id", ""),
        )

        state["prediction_result"] = result
        state["agents_used"] = state.get("agents_used", []) + ["prediction_agent"]

        # 更新最终报告
        summary = result.get("summary", "")
        if summary:
            existing_report = state.get("final_report", "")
            if existing_report:
                state["final_report"] = f"{existing_report}\n\n## 预测分析\n{summary}"
            else:
                state["final_report"] = f"## 预测分析\n{summary}"

        logger.info(f"[PredictionAgentNode] 预测分析完成: {result.get('agent_status')}")
        return state

    except Exception as e:
        logger.error(f"[PredictionAgentNode] 预测分析失败: {e}")
        state["prediction_result"] = {
            "type": "unknown",
            "error": str(e),
            "agent_status": "error",
        }
        state["error"] = str(e)
        return state


# ==================== 便捷函数 ====================

def run_prediction(
    query: str,
    prediction_type: str = "",
    tenant_id: str = "",
) -> dict:
    """便捷的预测调用"""
    agent = PredictionAgent()
    return agent.predict(
        query=query,
        prediction_type=prediction_type,
        tenant_id=tenant_id,
    )