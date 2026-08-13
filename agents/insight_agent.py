"""
Insight Agent - AI 洞察分析 Agent

职责：
1. 自动分析经营数据变化
2. 发现异常并生成结构化洞察
3. 输出 AI 建议和行动方案
4. 可以独立运行或集成到 LangGraph 工作流

输出格式：
{
    "insights": [
        {
            "type": "sales_drop",
            "level": "critical",
            "title": "GMV 严重下滑",
            "reason": "GMV 日环比下降 30%",
            "suggestion": "立即排查库存和广告投放",
            "metric_value": -30,
            "threshold": -15,
        }
    ],
    "summary": "今日发现 X 条异常，建议立即关注...",
    "agent_status": "success" | "partial" | "error",
}
"""

from datetime import datetime
from typing import Optional

from app.logger import logger
from states.agent_state import AgentState
from dashboard.insight_service import InsightService
from dashboard.alert_service import AlertService


def insight_agent_node(state: AgentState) -> AgentState:
    """
    Insight Agent 节点 - AI 洞察分析

    当用户请求分析经营状况、查看数据洞察时触发
    """
    logger.info("[InsightAgent] 开始执行洞察分析...")

    user_query = state.get("user_query", "")
    task_type = state.get("task_type", "")

    try:
        insight_service = InsightService()
        alert_service = AlertService()

        triggered_alerts = alert_service.check_all_alerts()

        insights = insight_service.analyze_and_generate()

        insights.extend([
            {
                "type": f"alert_{alert['metric_type']}",
                "level": alert["level"],
                "title": alert["message"].split(":")[0] if ":" in alert["message"] else alert["message"],
                "reason": alert["message"],
                "suggestion": "",
                "metric_value": alert["metric_value"],
                "threshold": alert["threshold"],
                "source": "alert",
            }
            for alert in triggered_alerts
        ])

        insights_summary = _generate_insights_summary(insights)

        state["insight_result"] = {
            "insights": insights,
            "triggered_alerts": len(triggered_alerts),
            "total_insights": len(insights),
            "summary": insights_summary,
            "agent_status": "success",
            "analyzed_at": datetime.now().isoformat(),
        }

        logger.info(
            f"[InsightAgent] 完成: {len(insights)} 条洞察, "
            f"{len(triggered_alerts)} 条告警"
        )

    except Exception as e:
        logger.error(f"[InsightAgent] 执行失败: {e}")
        state["insight_result"] = {
            "insights": [],
            "triggered_alerts": 0,
            "total_insights": 0,
            "summary": f"洞察分析失败: {str(e)}",
            "agent_status": "error",
        }

    return state


def _generate_insights_summary(insights: list[dict]) -> str:
    """生成洞察摘要"""
    if not insights:
        return "✅ 今日经营状况良好，未发现明显异常。"

    critical = [i for i in insights if i.get("level") == "critical"]
    warning = [i for i in insights if i.get("level") == "warning"]
    opportunity = [i for i in insights if i.get("level") == "opportunity"]

    parts = []
    parts.append(f"📊 今日共发现 {len(insights)} 条洞察：")

    if critical:
        parts.append(f"  🔴 严重问题 {len(critical)} 条：")
        for ins in critical:
            parts.append(f"    - {ins.get('title', '')}")

    if warning:
        parts.append(f"  🟡 警告 {len(warning)} 条：")
        for ins in warning[:3]:
            parts.append(f"    - {ins.get('title', '')}")
        if len(warning) > 3:
            parts.append(f"    ... 还有 {len(warning) - 3} 条")

    if opportunity:
        parts.append(f"  🟢 增长机会 {len(opportunity)} 条：")
        for ins in opportunity:
            parts.append(f"    - {ins.get('title', '')}")

    return "\n".join(parts)


def run_insight_analysis(query: str = "") -> dict:
    """
    独立运行洞察分析（供 Dashboard API 调用）

    Args:
        query: 用户查询（可选）

    Returns:
        洞察结果
    """
    insight_service = InsightService()
    alert_service = AlertService()

    triggered_alerts = alert_service.check_all_alerts()
    insights = insight_service.analyze_and_generate()

    insights.extend([
        {
            "type": f"alert_{alert['metric_type']}",
            "level": alert["level"],
            "title": alert["message"].split(":")[0] if ":" in alert["message"] else alert["message"],
            "reason": alert["message"],
            "suggestion": "",
            "metric_value": alert["metric_value"],
            "threshold": alert["threshold"],
            "source": "alert",
        }
        for alert in triggered_alerts
    ])

    return {
        "insights": insights,
        "triggered_alerts": len(triggered_alerts),
        "total_insights": len(insights),
        "summary": _generate_insights_summary(insights),
        "analyzed_at": datetime.now().isoformat(),
    }