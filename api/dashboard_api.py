"""
Dashboard API - 仪表盘 RESTful API

端点：
- GET  /api/dashboard/overview           今日经营概览
- GET  /api/dashboard/overview/trend      指标趋势
- GET  /api/dashboard/insights            AI 洞察列表
- GET  /api/dashboard/insights/{id}       单条洞察详情
- GET  /api/dashboard/reports/daily       获取最新日报
- POST /api/dashboard/reports/daily/generate 手动生成日报
- GET  /api/dashboard/reports/{date}      指定日期日报
- GET  /api/dashboard/agents/logs         Agent 执行日志
- POST /api/dashboard/agents/logs         记录 Agent 日志
- GET  /api/dashboard/alerts              当前告警
- GET  /api/dashboard/alerts/rules        告警规则
- POST /api/dashboard/alerts/check        手动触发告警检查
- GET  /api/dashboard/tasks               策略任务列表
- PUT  /api/dashboard/tasks/{id}          更新任务状态
# Sprint 11 新增：
- GET  /api/dashboard/prediction/trends   未来趋势预测（销售/GMV）
- GET  /api/dashboard/prediction/risks    用户风险中心（流失用户）
- GET  /api/dashboard/prediction/opportunities 增长机会中心（商品爆款）
- GET  /api/dashboard/prediction/experiments 实验中心（A/B测试）
- GET  /api/dashboard/prediction/summary   预测总览
"""

import time
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.logger import logger
from dashboard.metrics_service import MetricsService
from dashboard.insight_service import InsightService
from dashboard.report_service import ReportService
from dashboard.alert_service import AlertService
from database.dashboard_models import DashboardDatabase
from ml.model_service import ModelService
from database.prediction_models import PredictionDatabase

router = APIRouter(prefix="/dashboard", tags=["Dashboard 仪表盘"])

metrics_service = MetricsService()
insight_service = InsightService()
report_service = ReportService()
alert_service = AlertService()
dashboard_db = DashboardDatabase()
model_service = ModelService()
prediction_db = PredictionDatabase()


# ==================== 请求/响应模型 ====================

class AgentLogRequest(BaseModel):
    agent_name: str
    task: str = ""
    status: str = "success"
    duration_ms: int = 0
    input_summary: str = ""
    output_summary: str = ""
    result_data: Optional[dict] = None
    error_message: str = ""


class TaskUpdateRequest(BaseModel):
    status: str


class AlertRuleRequest(BaseModel):
    rule_name: str
    metric_type: str
    condition: str
    threshold: float
    level: str = "warning"
    description: str = ""


class AlertRuleUpdateRequest(BaseModel):
    enabled: bool


# ==================== 概览 ====================

@router.get("/overview")
async def get_overview():
    """获取今日经营概览"""
    start = time.time()
    try:
        overview = metrics_service.get_overview_metrics()
        elapsed = round((time.time() - start) * 1000, 1)
        return {
            "code": 0,
            "message": "success",
            "data": overview,
            "elapsed_ms": elapsed,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取概览失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/overview/trend")
async def get_trend(days: int = Query(default=7, ge=1, le=90)):
    """获取指标趋势"""
    try:
        trend = metrics_service.get_trend_metrics(days=days)
        return {
            "code": 0,
            "message": "success",
            "data": {
                "days": days,
                "trend": trend,
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取趋势失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== AI 洞察 ====================

@router.get("/insights")
async def get_insights(
    level: str = Query(default="", description="过滤级别: critical/warning/opportunity"),
    type: str = Query(default="", description="洞察类型"),
    limit: int = Query(default=20, ge=1, le=100),
):
    """获取 AI 洞察列表"""
    try:
        insights = insight_service.get_insights(
            level=level,
            insight_type=type,
            limit=limit,
        )
        return {
            "code": 0,
            "message": "success",
            "data": {
                "total": len(insights),
                "insights": insights,
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取洞察失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/insights/analyze")
async def trigger_insight_analysis():
    """手动触发洞察分析"""
    try:
        insights = insight_service.analyze_and_generate()
        alert_results = alert_service.check_all_alerts()
        return {
            "code": 0,
            "message": "success",
            "data": {
                "insights_generated": len(insights),
                "alerts_triggered": len(alert_results),
                "insights": insights,
                "alerts": alert_results,
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 触发洞察分析失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 日报 ====================

@router.get("/reports/daily")
async def get_daily_report():
    """获取最新日报"""
    try:
        report = report_service.get_daily_report()
        if not report:
            return {
                "code": 0,
                "message": "暂无日报，请先生成",
                "data": None,
                "timestamp": datetime.now().isoformat(),
            }
        return {
            "code": 0,
            "message": "success",
            "data": report,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取日报失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reports/daily/generate")
async def generate_daily_report(report_date: str = ""):
    """手动触发日报生成"""
    try:
        result = report_service.generate_daily_report(report_date)
        return {
            "code": 0,
            "message": "日报生成成功",
            "data": result,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 生成日报失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reports/{report_date}")
async def get_report_by_date(report_date: str):
    """获取指定日期日报"""
    try:
        report = report_service.get_daily_report(report_date)
        if not report:
            raise HTTPException(status_code=404, detail=f"未找到 {report_date} 的日报")
        return {
            "code": 0,
            "message": "success",
            "data": report,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取日报失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Agent 日志 ====================

@router.get("/agents/logs")
async def get_agent_logs(
    agent_name: str = Query(default="", description="Agent 名称过滤"),
    status: str = Query(default="", description="状态过滤"),
    hours: int = Query(default=24, ge=0, description="查询小时数，0表示不限"),
    limit: int = Query(default=50, ge=1, le=200),
):
    """获取 Agent 执行日志"""
    try:
        logs = dashboard_db.get_execution_logs(
            agent_name=agent_name,
            status=status,
            limit=limit,
            hours=hours,
        )
        stats = dashboard_db.get_execution_stats(hours=hours or 24)
        return {
            "code": 0,
            "message": "success",
            "data": {
                "logs": logs,
                "stats": stats,
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取日志失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agents/logs")
async def record_agent_log(request: AgentLogRequest):
    """记录 Agent 执行日志"""
    try:
        log_id = dashboard_db.add_execution_log(
            agent_name=request.agent_name,
            task=request.task,
            status=request.status,
            duration_ms=request.duration_ms,
            input_summary=request.input_summary,
            output_summary=request.output_summary,
            result_data=request.result_data,
            error_message=request.error_message,
        )
        return {
            "code": 0,
            "message": "日志记录成功",
            "data": {
                "log_id": log_id,
            },
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 记录日志失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 告警 ====================

@router.get("/alerts")
async def get_alerts(
    unresolved_only: bool = Query(default=True),
    alert_level: str = Query(default="", description="告警级别过滤"),
    limit: int = Query(default=20, ge=1, le=100),
):
    """获取告警列表"""
    try:
        alerts = alert_service.get_alerts(
            unresolved_only=unresolved_only,
            alert_level=alert_level,
            limit=limit,
        )
        summary = alert_service.get_alert_summary()
        return {
            "code": 0,
            "message": "success",
            "data": {
                "alerts": alerts,
                "summary": summary,
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取告警失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts/rules")
async def get_alert_rules(enabled_only: bool = Query(default=False)):
    """获取告警规则"""
    try:
        rules = alert_service.get_alert_rules()
        if enabled_only:
            rules = [r for r in rules if r.get("enabled")]
        return {
            "code": 0,
            "message": "success",
            "data": {
                "rules": rules,
                "total": len(rules),
            },
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取规则失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alerts/check")
async def check_alerts():
    """手动触发告警检查"""
    try:
        triggered = alert_service.check_all_alerts()
        return {
            "code": 0,
            "message": "告警检查完成",
            "data": {
                "triggered_count": len(triggered),
                "alerts": triggered,
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 告警检查失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 策略任务 ====================

@router.get("/tasks")
async def get_strategy_tasks(
    status: str = Query(default="", description="状态过滤: pending/in_progress/completed"),
    priority: str = Query(default="", description="优先级: high/medium/low"),
    limit: int = Query(default=50, ge=1, le=200),
):
    """获取策略任务列表"""
    try:
        tasks = dashboard_db.get_strategy_tasks(
            status=status,
            priority=priority,
            limit=limit,
        )
        return {
            "code": 0,
            "message": "success",
            "data": {
                "tasks": tasks,
                "total": len(tasks),
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/tasks/{task_id}")
async def update_task(task_id: str, request: TaskUpdateRequest):
    """更新任务状态"""
    valid_statuses = {"pending", "in_progress", "completed", "cancelled"}
    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"无效的状态值，有效值: {valid_statuses}",
        )

    try:
        success = dashboard_db.update_task_status(task_id, request.status)
        if not success:
            raise HTTPException(status_code=404, detail=f"任务 {task_id} 不存在")
        return {
            "code": 0,
            "message": "任务状态更新成功",
            "data": {
                "task_id": task_id,
                "status": request.status,
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[DashboardAPI] 更新任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks")
async def create_strategy_task(request: AlertRuleRequest):
    """创建策略任务（从洞察建议）"""
    try:
        task_id = dashboard_db.add_strategy_task(
            title=request.rule_name,
            description=request.description,
            priority=request.level,
        )
        return {
            "code": 0,
            "message": "任务创建成功",
            "data": {
                "task_id": task_id,
            },
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 创建任务失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 预测可视化端点 (Sprint 11) ====================

@router.get("/prediction/summary")
async def get_prediction_summary(tenant_id: str = Query(default="default")):
    """获取预测总览 - 汇总所有预测指标"""
    try:
        predictions = prediction_db.list_predictions(
            tenant_id=tenant_id, limit=10
        )
        recommendations = prediction_db.list_recommendations(
            tenant_id=tenant_id, limit=10
        )
        stats = prediction_db.get_prediction_stats(tenant_id=tenant_id)

        recent_predictions = []
        for p in predictions[:5]:
            recent_predictions.append({
                "id": p.get("id"),
                "type": p.get("type"),
                "confidence": p.get("confidence", 0),
                "status": p.get("status", ""),
                "created_at": p.get("created_time", ""),
            })

        accepted_recs = [r for r in recommendations if r.get("status") == "accepted"]
        pending_recs = [r for r in recommendations if r.get("status") == "pending"]

        return {
            "code": 0,
            "message": "success",
            "data": {
                "total_predictions": stats.get("total_predictions", 0),
                "total_recommendations": stats.get("total_recommendations", 0),
                "recent_predictions": recent_predictions,
                "accepted_recommendations": len(accepted_recs),
                "pending_recommendations": len(pending_recs),
                "prediction_breakdown": stats.get("by_type", {}),
                "avg_confidence": stats.get("avg_confidence", 0),
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取预测总览失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/prediction/trends")
async def get_prediction_trends(
    days: int = Query(default=7, ge=1, le=30),
    tenant_id: str = Query(default="default"),
):
    """未来趋势预测 - 销售/GMV 预测数据"""
    try:
        result = model_service.predict_sales(days_ahead=days)

        predictions = prediction_db.list_predictions(
            prediction_type="sales_forecast",
            tenant_id=tenant_id,
            limit=10,
        )

        history = []
        for p in predictions[:5]:
            pred_data = p.get("prediction", {})
            history.append({
                "id": p.get("id"),
                "forecast": pred_data.get("forecast", ""),
                "trend": pred_data.get("trend", ""),
                "confidence": p.get("confidence", 0),
                "gmv_predicted": pred_data.get("predicted_gmv", 0),
                "created_at": p.get("created_time", ""),
            })

        return {
            "code": 0,
            "message": "success",
            "data": {
                "days": days,
                "current_prediction": result,
                "prediction_history": history,
                "trend_summary": {
                    "direction": result.get("trend", "stable"),
                    "confidence": result.get("confidence", 0),
                    "forecast": result.get("forecast", ""),
                },
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取趋势预测失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/prediction/risks")
async def get_prediction_risks(tenant_id: str = Query(default="default")):
    """用户风险中心 - 流失用户分析"""
    try:
        result = model_service.predict_churn()

        predictions = prediction_db.list_predictions(
            prediction_type="churn_prediction",
            tenant_id=tenant_id,
            limit=5,
        )

        risk_users = result.get("risk_users", [])
        risk_distribution = result.get("risk_distribution", {})
        overall_risk = result.get("overall_risk", {})

        return {
            "code": 0,
            "message": "success",
            "data": {
                "total_analyzed": result.get("summary", {}).get("total_users_analyzed", 0),
                "risk_distribution": risk_distribution,
                "overall_risk": overall_risk,
                "risk_users": risk_users[:10],
                "recommendations": result.get("recommendations", []),
                "prediction_count": len(predictions),
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取风险中心失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/prediction/opportunities")
async def get_prediction_opportunities(
    category: str = Query(default="", description="商品分类过滤"),
    tenant_id: str = Query(default="default"),
):
    """增长机会中心 - 商品爆款潜力预测"""
    try:
        result = model_service.predict_product_growth(category=category)

        predictions = prediction_db.list_predictions(
            prediction_type="product_growth_prediction",
            tenant_id=tenant_id,
            limit=5,
        )

        opportunities = result.get("opportunities", [])
        top_products = result.get("top_products", [])
        risks = result.get("risks", [])

        return {
            "code": 0,
            "message": "success",
            "data": {
                "opportunities_count": len(opportunities),
                "risks_count": len(risks),
                "top_products": top_products[:10],
                "opportunities": opportunities[:5],
                "risks": risks[:5],
                "prediction_count": len(predictions),
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取增长机会失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/prediction/experiments")
async def get_prediction_experiments(
    status: str = Query(default="", description="实验状态: active/paused/completed"),
    limit: int = Query(default=20, ge=1, le=100),
    tenant_id: str = Query(default="default"),
):
    """实验中心 - A/B测试结果和优化建议"""
    try:
        experiments = prediction_db.list_experiment_results(
            tenant_id=tenant_id, limit=limit
        )

        recommendations = prediction_db.list_recommendations(
            tenant_id=tenant_id,
            limit=10,
        )

        filtered = []
        for exp in experiments:
            if not status or exp.get("decision") == status:
                filtered.append(exp)

        decisions = {}
        for exp in experiments:
            decision = exp.get("decision", "unknown")
            decisions[decision] = decisions.get(decision, 0) + 1

        return {
            "code": 0,
            "message": "success",
            "data": {
                "experiments": filtered,
                "total": len(experiments),
                "decision_summary": decisions,
                "recent_recommendations": recommendations[:5],
            },
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"[DashboardAPI] 获取实验中心失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))