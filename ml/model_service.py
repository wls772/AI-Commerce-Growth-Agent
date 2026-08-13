"""
Model Service - 预测模型统一服务

职责：
1. 提供统一的预测接口
2. 协调特征工程和预测模型
3. 管理预测结果持久化
4. 支持模型切换（Mock / ML）
"""

from datetime import datetime
from typing import Optional

from app.logger import logger
from ml.feature_engineering import FeatureEngineer
from ml.mock_models import MockPredictionService
from database.prediction_models import PredictionDatabase


class ModelService:
    """预测模型统一服务"""

    def __init__(self, data_source: Optional[dict] = None):
        """
        初始化模型服务

        Args:
            data_source: 数据源字典
        """
        self.feature_engineer = FeatureEngineer(data_source=data_source)
        self.mock_service = MockPredictionService()
        self.db = PredictionDatabase()
        self._use_ml = False  # 暂未启用ML模型

    # ==================== 销售预测 ====================

    def predict_sales(
        self,
        days_ahead: int = 7,
        tenant_id: str = "",
        user_id: str = "",
        trace_id: str = "",
    ) -> dict:
        """
        销售预测

        Args:
            days_ahead: 预测天数
            tenant_id: 租户ID
            user_id: 用户ID
            trace_id: Trace ID

        Returns:
            预测结果
        """
        logger.info(f"[ModelService] 开始销售预测: days={days_ahead}")

        try:
            # 1. 构建特征
            features = self.feature_engineer.build_sales_features(days=30)
            time_features = self.feature_engineer.build_time_features()
            ad_features = self.feature_engineer.build_ad_features()

            # 2. 调用Mock预测
            prediction = self.mock_service.predict_sales(
                days_ahead=days_ahead,
                current_gmv=features.get("avg_daily_gmv", 0),
                growth_rate=features.get("growth_rate", 0),
                is_weekend=time_features.get("is_weekend", 0) == 1,
                is_promotion=time_features.get("is_promotion_season", 0) == 1,
            )

            # 3. 保存预测记录
            saved = self.db.save_prediction(
                prediction_type="sales_forecast",
                prediction_data=prediction,
                confidence=prediction.get("confidence", 0),
                input_data=features,
                model_version=prediction.get("model", "mock_v1"),
                user_id=user_id,
                tenant_id=tenant_id,
                trace_id=trace_id,
            )

            prediction["prediction_id"] = saved.get("id", "")
            prediction["features_used"] = {
                "sales_features_count": len([k for k in features if not k.startswith("_")]),
                "is_mock_data": features.get("is_mock_data", False),
            }

            logger.info(
                f"[ModelService] 销售预测完成: "
                f"GMV={prediction.get('predicted_total_gmv', 0):.0f}, "
                f"趋势={prediction.get('trend', 'N/A')}"
            )

            return {
                "success": True,
                "data": prediction,
            }

        except Exception as e:
            logger.error(f"[ModelService] 销售预测失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": None,
            }

    # ==================== 用户流失预测 ====================

    def predict_churn(
        self,
        segment: str = "",
        tenant_id: str = "",
        user_id: str = "",
        trace_id: str = "",
    ) -> dict:
        """
        用户流失预测

        Args:
            segment: 用户分群
            tenant_id: 租户ID
            user_id: 用户ID
            trace_id: Trace ID

        Returns:
            预测结果
        """
        logger.info(f"[ModelService] 开始用户流失预测: segment={segment}")

        try:
            # 1. 构建特征
            user_features = self.feature_engineer.build_user_features()

            # 2. 调用Mock预测
            prediction = self.mock_service.predict_churn(user_data=user_features)

            # 3. 生成推荐策略
            for rec in prediction.get("recommendations", []):
                self.db.save_recommendation(
                    strategy=rec,
                    agent_name="prediction_agent",
                    priority=rec.get("priority", "medium"),
                    action_items=[rec.get("action", "")],
                    user_id=user_id,
                    tenant_id=tenant_id,
                    trace_id=trace_id,
                )

            # 4. 保存预测记录
            saved = self.db.save_prediction(
                prediction_type="churn_prediction",
                prediction_data=prediction,
                confidence=prediction.get("confidence", 0),
                input_data=user_features,
                model_version=prediction.get("model", "mock_v1"),
                user_id=user_id,
                tenant_id=tenant_id,
                trace_id=trace_id,
            )

            prediction["prediction_id"] = saved.get("id", "")

            logger.info(
                f"[ModelService] 用户流失预测完成: "
                f"高风险={prediction.get('summary', {}).get('high_risk_count', 0)}, "
                f"置信度={prediction.get('confidence', 0):.2f}"
            )

            return {
                "success": True,
                "data": prediction,
            }

        except Exception as e:
            logger.error(f"[ModelService] 用户流失预测失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": None,
            }

    # ==================== 商品增长预测 ====================

    def predict_product_growth(
        self,
        category: str = "",
        tenant_id: str = "",
        user_id: str = "",
        trace_id: str = "",
    ) -> dict:
        """
        商品增长预测

        Args:
            category: 商品分类
            tenant_id: 租户ID
            user_id: 用户ID
            trace_id: Trace ID

        Returns:
            预测结果
        """
        logger.info(f"[ModelService] 开始商品增长预测: category={category}")

        try:
            # 1. 构建特征
            product_features = self.feature_engineer.build_product_features(category=category)

            # 2. 调用Mock预测
            prediction = self.mock_service.predict_product_growth(
                product_data=product_features.get("products", []),
                category=category,
            )

            # 3. 保存预测记录
            saved = self.db.save_prediction(
                prediction_type="product_growth_prediction",
                prediction_data=prediction,
                confidence=prediction.get("confidence", 0),
                input_data=product_features,
                model_version=prediction.get("model", "mock_v1"),
                user_id=user_id,
                tenant_id=tenant_id,
                trace_id=trace_id,
            )

            prediction["prediction_id"] = saved.get("id", "")

            logger.info(
                f"[ModelService] 商品增长预测完成: "
                f"机会={len(prediction.get('growth_opportunities', []))}, "
                f"风险={len(prediction.get('decline_risks', []))}"
            )

            return {
                "success": True,
                "data": prediction,
            }

        except Exception as e:
            logger.error(f"[ModelService] 商品增长预测失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": None,
            }

    # ==================== 实验评估 ====================

    def evaluate_experiment(
        self,
        experiment_id: str,
        metric: str,
        control_value: float,
        treatment_value: float,
        sample_size: int = 1000,
        tenant_id: str = "",
        user_id: str = "",
        trace_id: str = "",
    ) -> dict:
        """
        评估A/B实验

        Args:
            experiment_id: 实验ID
            metric: 指标名称
            control_value: 对照组值
            treatment_value: 实验组值
            sample_size: 样本量
            tenant_id: 租户ID
            user_id: 用户ID
            trace_id: Trace ID

        Returns:
            评估结果
        """
        logger.info(
            f"[ModelService] 开始实验评估: "
            f"experiment={experiment_id}, metric={metric}"
        )

        try:
            # 调用Mock评估
            result = self.mock_service.evaluate_experiment(
                control_metric=control_value,
                treatment_metric=treatment_value,
                sample_size=sample_size,
                metric_name=metric,
            )

            # 保存实验结果
            self.db.save_experiment_result(
                experiment_id=experiment_id,
                metric=metric,
                control_value=control_value,
                treatment_value=treatment_value,
                sample_size=sample_size,
                p_value=result.get("p_value", 1),
                confidence=result.get("confidence", 0),
                decision=result.get("decision", ""),
                reasoning=result.get("reasoning", ""),
                tenant_id=tenant_id,
                trace_id=trace_id,
            )

            # 保存为预测记录
            self.db.save_prediction(
                prediction_type="experiment_evaluation",
                prediction_data=result,
                confidence=result.get("confidence", 0),
                input_data={
                    "experiment_id": experiment_id,
                    "metric": metric,
                    "control": control_value,
                    "treatment": treatment_value,
                },
                model_version=result.get("model", "mock_v1"),
                user_id=user_id,
                tenant_id=tenant_id,
                trace_id=trace_id,
            )

            logger.info(
                f"[ModelService] 实验评估完成: "
                f"决策={result.get('decision', 'N/A')}, "
                f"lift={result.get('lift_percent', 0):.2f}%"
            )

            return {
                "success": True,
                "data": result,
            }

        except Exception as e:
            logger.error(f"[ModelService] 实验评估失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "data": None,
            }

    # ==================== 推荐策略生成 ====================

    def get_recommendations(
        self,
        tenant_id: str = "",
        status: Optional[str] = None,
        limit: int = 20,
    ) -> dict:
        """
        获取推荐策略列表

        Args:
            tenant_id: 租户ID
            status: 状态过滤
            limit: 数量限制

        Returns:
            推荐策略列表
        """
        recommendations = self.db.list_recommendations(
            status=status, tenant_id=tenant_id, limit=limit
        )

        # 按优先级排序
        priority_order = {"high": 0, "medium": 1, "low": 2}
        recommendations.sort(
            key=lambda x: priority_order.get(x.get("priority", "low"), 2)
        )

        stats = self.db.get_recommendation_stats(tenant_id=tenant_id)

        return {
            "success": True,
            "data": {
                "recommendations": recommendations,
                "total": len(recommendations),
                "stats": stats,
            },
        }

    def accept_recommendation(self, recommendation_id: str) -> dict:
        """采纳推荐策略"""
        success = self.db.update_recommendation_status(recommendation_id, "accepted")
        return {
            "success": success,
            "message": "推荐策略已采纳" if success else "采纳失败",
        }

    def reject_recommendation(self, recommendation_id: str) -> dict:
        """拒绝推荐策略"""
        success = self.db.update_recommendation_status(recommendation_id, "rejected")
        return {
            "success": success,
            "message": "推荐策略已拒绝" if success else "拒绝失败",
        }

    # ==================== 历史预测查询 ====================

    def get_prediction_history(
        self,
        prediction_type: Optional[str] = None,
        tenant_id: str = "",
        limit: int = 20,
    ) -> dict:
        """查询历史预测"""
        predictions = self.db.list_predictions(
            prediction_type=prediction_type,
            tenant_id=tenant_id,
            limit=limit,
        )

        stats = self.db.get_prediction_stats(tenant_id=tenant_id)

        return {
            "success": True,
            "data": {
                "predictions": predictions,
                "total": len(predictions),
                "stats": stats,
            },
        }

    def get_experiment_history(
        self,
        experiment_id: Optional[str] = None,
        decision: Optional[str] = None,
        tenant_id: str = "",
        limit: int = 20,
    ) -> dict:
        """查询实验历史"""
        results = self.db.list_experiment_results(
            experiment_id=experiment_id,
            decision=decision,
            tenant_id=tenant_id,
            limit=limit,
        )

        return {
            "success": True,
            "data": {
                "results": results,
                "total": len(results),
            },
        }

    # ==================== 服务信息 ====================

    def get_service_info(self) -> dict:
        """获取服务信息"""
        return {
            "service": "prediction_model_service",
            "version": "1.0.0",
            "mode": "mock",
            "features": self.mock_service.get_service_info()["features"],
            "feature_summary": self.feature_engineer.get_feature_summary(),
        }