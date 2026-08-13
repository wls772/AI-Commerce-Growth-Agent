"""
Prediction API - 预测引擎API端点

端点:
- POST /api/predict/sales - 销售预测
- POST /api/predict/churn - 用户流失预测
- POST /api/predict/products - 商品增长预测
- GET /api/predictions - 获取预测历史
- GET /api/predictions/stats - 获取预测统计
- GET /api/recommendations - 获取推荐策略
- POST /api/recommendations/{id}/accept - 采纳推荐
- POST /api/recommendations/{id}/reject - 拒绝推荐
- POST /api/experiment/evaluate - 评估A/B实验
- GET /api/experiments - 获取实验历史
- GET /api/predict/health - 预测引擎健康检查
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

from ml.model_service import ModelService
from agents.prediction_agent import PredictionAgent
from agents.recommendation_agent import RecommendationAgent
from agents.experiment_optimizer import ExperimentOptimizer
from app.logger import logger

router = APIRouter(prefix="", tags=["Prediction Engine"])


# ==================== 请求模型 ====================

class SalesPredictRequest(BaseModel):
    days_ahead: int = Field(default=7, ge=1, le=60, description="预测天数")
    tenant_id: str = Field(default="", description="租户ID")
    include_recommendations: bool = Field(default=True, description="是否包含推荐")


class ChurnPredictRequest(BaseModel):
    segment: str = Field(default="", description="用户分群")
    tenant_id: str = Field(default="", description="租户ID")


class ProductPredictRequest(BaseModel):
    category: str = Field(default="", description="商品分类")
    tenant_id: str = Field(default="", description="租户ID")


class ExperimentEvaluateRequest(BaseModel):
    experiment_id: str = Field(default="", description="实验ID")
    experiment_name: str = Field(default="", description="实验名称")
    metric: str = Field(default="CTR", description="指标名称")
    control_value: float = Field(description="对照组指标值")
    treatment_value: float = Field(description="实验组指标值")
    control_users: int = Field(default=1000, ge=1, description="对照组用户数")
    treatment_users: int = Field(default=1000, ge=1, description="实验组用户数")


class ExperimentPlanRequest(BaseModel):
    hypothesis: str = Field(description="实验假设")
    metric: str = Field(default="CTR", description="关键指标")
    target_days: int = Field(default=7, ge=1, le=30, description="目标天数")
    expected_lift: float = Field(default=0.1, description="预期提升")


# ==================== 销售预测 ====================

@router.post("/predict/sales")
async def predict_sales(request: SalesPredictRequest):
    """销售预测"""
    try:
        agent = PredictionAgent()
        result = agent.predict(
            prediction_type="sales",
            tenant_id=request.tenant_id,
        )

        # 添加推荐
        if request.include_recommendations:
            svc = ModelService()
            recs_result = svc.get_recommendations(tenant_id=request.tenant_id)
            result["recommendations"] = recs_result["data"]["recommendations"]

        return {
            "code": 0,
            "message": "success",
            "data": result,
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 销售预测失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 用户流失预测 ====================

@router.post("/predict/churn")
async def predict_churn(request: ChurnPredictRequest):
    """用户流失预测"""
    try:
        agent = PredictionAgent()
        result = agent.predict(
            prediction_type="churn",
            tenant_id=request.tenant_id,
        )

        return {
            "code": 0,
            "message": "success",
            "data": result,
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 流失预测失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 商品增长预测 ====================

@router.post("/predict/products")
async def predict_products(request: ProductPredictRequest):
    """商品增长预测"""
    try:
        agent = PredictionAgent()
        result = agent.predict(
            prediction_type="product",
            tenant_id=request.tenant_id,
        )

        return {
            "code": 0,
            "message": "success",
            "data": result,
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 商品预测失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 组合预测 ====================

@router.post("/predict/combined")
async def predict_combined(request: SalesPredictRequest):
    """组合预测（销售+流失+商品）"""
    try:
        agent = PredictionAgent()
        result = agent.predict(
            prediction_type="combined",
            tenant_id=request.tenant_id,
        )

        combined_data = {
            "prediction_type": "combined",
            "sales": result.get("prediction", {}).get("sales", {}),
            "churn": result.get("prediction", {}).get("churn", {}),
            "product": result.get("prediction", {}).get("product", {}),
            "confidence": result.get("confidence", 0),
            "insights": result.get("insights", []),
            "recommendations": result.get("recommendations", []),
            "summary": result.get("summary", ""),
            "agent_status": result.get("agent_status", ""),
        }

        return {
            "code": 0,
            "message": "success",
            "data": combined_data,
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 组合预测失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 推荐策略 ====================

@router.get("/recommendations")
async def get_recommendations(
    status: Optional[str] = Query(None, description="状态过滤"),
    tenant_id: str = Query("", description="租户ID"),
    limit: int = Query(default=20, ge=1, le=100),
):
    """获取推荐策略列表"""
    try:
        svc = ModelService()
        result = svc.get_recommendations(
            status=status,
            tenant_id=tenant_id,
            limit=limit,
        )

        return {
            "code": 0,
            "message": "success",
            "data": result["data"],
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 获取推荐失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/recommendations/{recommendation_id}/accept")
async def accept_recommendation(recommendation_id: str):
    """采纳推荐策略"""
    try:
        svc = ModelService()
        result = svc.accept_recommendation(recommendation_id)

        return {
            "code": 0 if result["success"] else 1,
            "message": result["message"],
            "data": result,
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 采纳推荐失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/recommendations/{recommendation_id}/reject")
async def reject_recommendation(recommendation_id: str):
    """拒绝推荐策略"""
    try:
        svc = ModelService()
        result = svc.reject_recommendation(recommendation_id)

        return {
            "code": 0 if result["success"] else 1,
            "message": result["message"],
            "data": result,
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 拒绝推荐失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 预测历史 ====================

@router.get("/predictions")
async def get_predictions(
    prediction_type: Optional[str] = Query(None, description="预测类型"),
    tenant_id: str = Query("", description="租户ID"),
    limit: int = Query(default=20, ge=1, le=100),
):
    """获取预测历史"""
    try:
        svc = ModelService()
        result = svc.get_prediction_history(
            prediction_type=prediction_type,
            tenant_id=tenant_id,
            limit=limit,
        )

        return {
            "code": 0,
            "message": "success",
            "data": result["data"],
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 获取预测历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/predictions/stats")
async def get_prediction_stats(
    tenant_id: str = Query("", description="租户ID"),
):
    """获取预测统计"""
    try:
        svc = ModelService()
        result = svc.get_prediction_history(tenant_id=tenant_id)

        stats = result["data"]["stats"]
        return {
            "code": 0,
            "message": "success",
            "data": {
                "total_predictions": stats.get("total_predictions", 0),
                "total_recommendations": stats.get("total_recommendations", 0),
                "total_experiments": stats.get("total_experiments", 0),
                "by_type": stats.get("by_type", {}),
                "stats": stats,
            },
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 获取预测统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 实验评估 ====================

@router.post("/experiment/evaluate")
async def evaluate_experiment(request: ExperimentEvaluateRequest):
    """评估A/B实验"""
    try:
        optimizer = ExperimentOptimizer()
        result = optimizer.analyze_experiment(
            experiment_id=request.experiment_id,
            experiment_name=request.experiment_name,
            metric=request.metric,
            control_value=request.control_value,
            treatment_value=request.treatment_value,
            control_users=request.control_users,
            treatment_users=request.treatment_users,
        )

        return {
            "code": 0,
            "message": "success",
            "data": result,
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 实验评估失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/experiment/plan")
async def create_experiment_plan(request: ExperimentPlanRequest):
    """创建实验计划"""
    try:
        optimizer = ExperimentOptimizer()
        result = optimizer.create_experiment_plan(
            hypothesis=request.hypothesis,
            metric=request.metric,
            target_days=request.target_days,
            expected_lift=request.expected_lift,
        )

        return {
            "code": 0,
            "message": "success",
            "data": result,
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 创建实验计划失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/experiments")
async def get_experiments(
    experiment_id: Optional[str] = Query(None, description="实验ID"),
    decision: Optional[str] = Query(None, description="决策类型"),
    tenant_id: str = Query("", description="租户ID"),
    limit: int = Query(default=20, ge=1, le=100),
):
    """获取实验历史"""
    try:
        svc = ModelService()
        result = svc.get_experiment_history(
            experiment_id=experiment_id,
            decision=decision,
            tenant_id=tenant_id,
            limit=limit,
        )

        return {
            "code": 0,
            "message": "success",
            "data": {
                "experiments": result["data"]["results"],
                "total": result["data"]["total"],
            },
        }

    except Exception as e:
        logger.error(f"[PredictionAPI] 获取实验历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 健康检查 ====================

@router.get("/predict/health")
async def prediction_health_check():
    """预测引擎健康检查"""
    try:
        svc = ModelService()
        info = svc.get_service_info()

        return {
            "code": 0,
            "message": "success",
            "data": {
                "service": info["service"],
                "version": info["version"],
                "mode": info["mode"],
                "features": info["features"],
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
            },
        }

    except Exception as e:
        return {
            "code": 1,
            "message": str(e),
            "data": {"status": "unhealthy"},
        }