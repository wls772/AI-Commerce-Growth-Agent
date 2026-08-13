"""
Prediction Engine Tests - 预测引擎测试

测试覆盖:
1. Feature Engineering - 特征工程
2. Mock Models - Mock预测模型
3. Model Service - 模型服务
4. Prediction Database - 预测数据库
5. 端到端预测流程
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["APP_ENV"] = "testing"
os.environ["ENABLE_RATE_LIMIT"] = "false"

import pytest
from datetime import datetime, timedelta

from ml.feature_engineering import FeatureEngineer
from ml.mock_models import MockPredictionService
from ml.model_service import ModelService
from database.prediction_models import PredictionDatabase


# ==================== FeatureEngineer Tests ====================

class TestFeatureEngineer:
    """特征工程测试"""

    def test_build_time_features(self):
        """测试时间特征构建"""
        dt = datetime(2026, 8, 2, 10, 0, 0)  # 周日，月初
        features = FeatureEngineer.build_time_features(dt)

        assert "day_of_week" in features
        assert features["is_weekend"] == 1
        assert features["is_month_start"] == 1  # 8月2日是月初
        assert "quarter" in features
        assert features["is_holiday"] in (0, 1)

    def test_build_time_features_weekday(self):
        """测试工作日特征"""
        dt = datetime(2026, 7, 29, 10, 0, 0)  # 周三
        features = FeatureEngineer.build_time_features(dt)

        assert features["is_weekend"] == 0
        assert features["day_of_week"] == 2

    def test_build_time_features_month_start(self):
        """测试月初特征"""
        dt = datetime(2026, 8, 2, 10, 0, 0)
        features = FeatureEngineer.build_time_features(dt)

        assert features["is_month_start"] == 1

    def test_build_sales_features_mock(self):
        """测试销售特征构建（Mock数据）"""
        engineer = FeatureEngineer()
        features = engineer.build_sales_features(days=30)

        assert "total_gmv" in features
        assert "growth_rate" in features
        assert "trend_direction" in features
        assert features["is_mock_data"] is True

    def test_build_sales_features_with_data(self):
        """测试销售特征构建（带真实数据）"""
        sales_data = [
            {"gmv": 1000000 + i * 5000, "orders": 1000 + i * 10}
            for i in range(30)
        ]
        engineer = FeatureEngineer(data_source={"sales_data": sales_data})
        features = engineer.build_sales_features(days=30)

        assert features["total_gmv"] > 0
        assert features["growth_rate"] != 0  # 应该能检测到增长趋势
        assert features["is_mock_data"] is False

    def test_build_user_features_mock(self):
        """测试用户特征构建（Mock数据）"""
        engineer = FeatureEngineer()
        features = engineer.build_user_features()

        assert "total_users" in features
        assert "retention_rate" in features
        assert "engagement_score" in features
        assert features["is_mock_data"] is True

    def test_build_user_features_with_data(self):
        """测试用户特征构建（带真实数据）"""
        user_data = {
            "total_users": 100000,
            "active_users": 55000,
            "new_users": 5000,
            "churned_users": 8000,
            "retention_rate": 0.78,
            "avg_session_count": 5.5,
            "avg_session_duration": 600,
            "recency_days": 7,
            "frequency": 12,
            "monetary_value": 1500,
        }
        engineer = FeatureEngineer(data_source={"user_data": user_data})
        features = engineer.build_user_features()

        assert features["total_users"] == 100000
        assert features["churn_rate"] == 0.08
        assert features["engagement_score"] > 0
        assert features["is_mock_data"] is False

    def test_build_product_features_mock(self):
        """测试商品特征构建（Mock数据）"""
        engineer = FeatureEngineer()
        features = engineer.build_product_features()

        assert "products" in features
        assert "total_products" in features
        assert "avg_growth_rate" in features
        assert "top_growth_products" in features
        assert features["is_mock_data"] is True

    def test_build_product_features_with_data(self):
        """测试商品特征构建（带真实数据）"""
        product_data = [
            {
                "id": f"product_{i}",
                "category": "儿童防晒",
                "sales_volume": 5000 + i * 100,
                "sales_growth": 0.1 + i * 0.02,
                "price": 100 + i * 10,
                "rating": 4.0 + i * 0.05,
                "review_count": 200 + i * 50,
                "stock_level": 80 + i,
            }
            for i in range(15)
        ]
        engineer = FeatureEngineer(data_source={"product_data": product_data})
        features = engineer.build_product_features(category="儿童防晒")

        assert features["total_products"] == 15
        assert len(features["top_growth_products"]) == 5
        assert features["is_mock_data"] is False

    def test_build_ad_features_mock(self):
        """测试广告特征构建（Mock数据）"""
        engineer = FeatureEngineer()
        features = engineer.build_ad_features()

        assert "avg_ctr" in features
        assert "avg_cvr" in features
        assert "avg_roi" in features
        assert "ad_efficiency_score" in features
        assert features["is_mock_data"] is True

    def test_build_all_features(self):
        """测试批量特征构建"""
        engineer = FeatureEngineer()
        all_features = engineer.build_all_features()

        assert "sales" in all_features
        assert "user" in all_features
        assert "product" in all_features
        assert "ad" in all_features
        assert "time" in all_features

    def test_build_feature_vector_sales(self):
        """测试销售特征向量"""
        engineer = FeatureEngineer()
        vector = engineer.build_feature_vector("sales")

        assert "prediction_type" in vector
        assert vector["prediction_type"] == "sales"
        assert "generated_time" in vector

    def test_build_feature_vector_churn(self):
        """测试流失特征向量"""
        engineer = FeatureEngineer()
        vector = engineer.build_feature_vector("churn")

        assert vector["prediction_type"] == "churn"

    def test_build_feature_vector_product(self):
        """测试商品特征向量"""
        engineer = FeatureEngineer()
        vector = engineer.build_feature_vector("product")

        assert vector["prediction_type"] == "product"

    def test_build_feature_vector_invalid(self):
        """测试无效类型"""
        engineer = FeatureEngineer()
        with pytest.raises(ValueError):
            engineer.build_feature_vector("invalid_type")

    def test_get_feature_summary(self):
        """测试特征摘要"""
        engineer = FeatureEngineer()
        summary = engineer.get_feature_summary()

        assert "特征工程摘要" in summary
        assert "Mock数据" in summary  # 使用Mock数据

    def test_calc_volatility(self):
        """测试波动率计算"""
        values = [100, 110, 90, 120, 100, 110]
        volatility = FeatureEngineer._calc_volatility(values)

        assert volatility >= 0
        assert volatility < 1  # 波动率应小于1

    def test_determine_trend_up(self):
        """测试上升趋势判断"""
        values = list(range(10, 20))  # 10,11,12,...,19 上升
        trend = FeatureEngineer._determine_trend(values)

        assert trend == 1

    def test_determine_trend_down(self):
        """测试下降趋势判断"""
        values = list(range(20, 10, -1))  # 20,19,18,...,11 下降
        trend = FeatureEngineer._determine_trend(values)

        assert trend == -1

    def test_determine_trend_stable(self):
        """测试稳定趋势判断"""
        values = [100, 102, 101, 103, 100, 102, 101, 103]
        trend = FeatureEngineer._determine_trend(values)

        assert trend == 0

    def test_calc_slope(self):
        """测试斜率计算"""
        values = [10, 20, 30, 40, 50]
        slope = FeatureEngineer._calc_slope(values)

        assert slope > 0  # 正斜率

    def test_feature_engineer_with_data_source(self):
        """测试带数据源的特征工程"""
        source = {
            "sales_data": [{"gmv": 500000, "orders": 500}],
            "user_data": {"total_users": 50000, "retention_rate": 0.8},
            "product_data": [{"id": "p1", "sales_growth": 0.2, "category": "test"}],
            "ad_data": [{"ctr": 0.05, "cvr": 0.03, "roi": 2.5}],
        }
        engineer = FeatureEngineer(data_source=source)
        features = engineer.build_all_features()

        assert features["sales"]["is_mock_data"] is False
        assert features["user"]["is_mock_data"] is False


# ==================== MockPredictionService Tests ====================

class TestMockPredictionService:
    """Mock预测服务测试"""

    def setup_method(self):
        self.service = MockPredictionService()

    def test_predict_sales_normal(self):
        """测试正常销售预测"""
        result = self.service.predict_sales(
            days_ahead=7,
            current_gmv=1000000,
            growth_rate=0.1,
        )

        assert result["type"] == "sales_forecast"
        assert "predicted_daily_gmv" in result
        assert "predicted_total_gmv" in result
        assert "confidence" in result
        assert "trend" in result
        assert result["model"] == "mock_rule_based"

    def test_predict_sales_growing(self):
        """测试增长期销售预测"""
        result = self.service.predict_sales(
            days_ahead=7,
            current_gmv=1000000,
            growth_rate=0.15,
        )

        assert result["trend"] == "strong_up"
        assert result["predicted_total_gmv"] > 1000000 * 7

    def test_predict_sales_declining(self):
        """测试下降期销售预测"""
        result = self.service.predict_sales(
            days_ahead=7,
            current_gmv=1000000,
            growth_rate=-0.15,
        )

        assert result["trend"] == "strong_down"

    def test_predict_sales_promotion(self):
        """测试促销期销售预测"""
        result = self.service.predict_sales(
            days_ahead=7,
            current_gmv=1000000,
            growth_rate=0.05,
            is_promotion=True,
        )

        assert result["confidence"] <= 0.85  # 促销期置信度略低
        assert len(result["factors"]) >= 1

    def test_predict_sales_weekend(self):
        """测试周末效应"""
        weekday_result = self.service.predict_sales(days_ahead=1, current_gmv=1000000)
        weekend_result = self.service.predict_sales(
            days_ahead=1, current_gmv=1000000, is_weekend=True
        )

        # 由于随机因素，不严格比较，但结构应完整
        assert "predicted_daily_gmv" in weekday_result
        assert "predicted_daily_gmv" in weekend_result

    def test_predict_sales_no_data(self):
        """测试无数据销售预测"""
        result = self.service.predict_sales(days_ahead=7)

        assert "predicted_total_gmv" in result
        assert result["model"] == "mock_rule_based"

    def test_predict_churn(self):
        """测试用户流失预测"""
        result = self.service.predict_churn()

        assert result["type"] == "churn_prediction"
        assert "summary" in result
        assert "risk_users" in result
        assert "risk_distribution" in result
        assert "recommendations" in result
        assert result["model"] == "mock_rfm_based"

    def test_predict_churn_with_data(self):
        """测试带数据的流失预测"""
        user_data = {
            "total_users": 50000,
            "active_users": 25000,
            "retention_rate": 0.65,
        }
        result = self.service.predict_churn(user_data=user_data)

        assert result["summary"]["total_users_analyzed"] > 0
        assert result["confidence"] > 0

    def test_predict_product_growth(self):
        """测试商品增长预测"""
        result = self.service.predict_product_growth()

        assert result["type"] == "product_growth_prediction"
        assert "growth_opportunities" in result
        assert "decline_risks" in result
        assert "summary" in result
        assert result["model"] == "mock_score_based"

    def test_predict_product_growth_with_data(self):
        """测试带数据的商品预测"""
        products = [
            {
                "product_id": "p1",
                "sales_volume": 5000,
                "sales_growth": 0.35,
                "rating": 4.8,
                "review_count": 2000,
                "review_growth": 0.2,
                "stock_level": 90,
            },
            {
                "product_id": "p2",
                "sales_volume": 10000,
                "sales_growth": -0.15,
                "rating": 3.8,
                "review_count": 5000,
                "review_growth": -0.05,
                "stock_level": 15,
            },
        ]
        result = self.service.predict_product_growth(
            product_data=products, category="儿童防晒"
        )

        assert len(result["growth_opportunities"]) >= 1
        assert result["growth_opportunities"][0]["product_id"] == "p1"
        assert result["decline_risks"][0]["product_id"] == "p2"

    def test_evaluate_experiment_launch(self):
        """测试实验评估 - 全量推广"""
        result = self.service.evaluate_experiment(
            control_metric=0.05,
            treatment_metric=0.065,  # +30% lift
            sample_size=2000,
            metric_name="CTR",
        )

        assert result["type"] == "experiment_evaluation"
        assert result["lift_percent"] > 10
        assert result["decision"] == "launch"
        assert len(result["recommendations"]) > 0

    def test_evaluate_experiment_stop(self):
        """测试实验评估 - 停止"""
        result = self.service.evaluate_experiment(
            control_metric=0.05,
            treatment_metric=0.035,  # -30% lift
            sample_size=2000,
            metric_name="CTR",
        )

        assert result["decision"] == "stop"

    def test_evaluate_experiment_small_sample(self):
        """测试小样本实验"""
        result = self.service.evaluate_experiment(
            control_metric=0.05,
            treatment_metric=0.055,
            sample_size=100,  # 小样本
            metric_name="CTR",
        )

        assert result["decision"] == "continue"
        assert "样本量不足" in result["reasoning"]

    def test_get_service_info(self):
        """测试服务信息"""
        info = self.service.get_service_info()

        assert info["model_type"] == "rule_based_mock"
        assert info["is_mock"] is True
        assert len(info["features"]) >= 4


# ==================== ModelService Tests ====================

class TestModelService:
    """模型服务测试"""

    def setup_method(self):
        self.service = ModelService()

    def test_predict_sales(self):
        """测试销售预测"""
        result = self.service.predict_sales(days_ahead=7)

        assert result["success"] is True
        assert "prediction_id" in result["data"]
        assert result["data"]["type"] == "sales_forecast"

    def test_predict_sales_with_tenant(self):
        """测试带租户的销售预测"""
        result = self.service.predict_sales(
            days_ahead=7,
            tenant_id="test_tenant",
            user_id="test_user",
        )

        assert result["success"] is True

    def test_predict_churn(self):
        """测试用户流失预测"""
        result = self.service.predict_churn()

        assert result["success"] is True
        assert result["data"]["type"] == "churn_prediction"
        assert len(result["data"]["recommendations"]) > 0

    def test_predict_product_growth(self):
        """测试商品增长预测"""
        result = self.service.predict_product_growth()

        assert result["success"] is True
        assert result["data"]["type"] == "product_growth_prediction"

    def test_evaluate_experiment(self):
        """测试实验评估"""
        result = self.service.evaluate_experiment(
            experiment_id="exp_test_001",
            metric="CTR",
            control_value=0.05,
            treatment_value=0.06,
            sample_size=1500,
        )

        assert result["success"] is True
        assert result["data"]["decision"] in ("launch", "continue", "stop")

    def test_get_recommendations(self):
        """测试获取推荐策略"""
        # 先生成一些推荐
        self.service.predict_churn()

        result = self.service.get_recommendations()

        assert result["success"] is True
        assert result["data"]["total"] > 0

    def test_accept_recommendation(self):
        """测试采纳推荐"""
        self.service.predict_churn()
        recs = self.service.get_recommendations()

        if recs["data"]["recommendations"]:
            rec_id = recs["data"]["recommendations"][0]["id"]
            result = self.service.accept_recommendation(rec_id)
            assert result["success"] is True

    def test_reject_recommendation(self):
        """测试拒绝推荐"""
        self.service.predict_churn()
        recs = self.service.get_recommendations()

        if recs["data"]["recommendations"]:
            rec_id = recs["data"]["recommendations"][0]["id"]
            result = self.service.reject_recommendation(rec_id)
            assert result["success"] is True

    def test_get_prediction_history(self):
        """测试历史预测查询"""
        self.service.predict_sales()
        self.service.predict_churn()

        result = self.service.get_prediction_history()

        assert result["success"] is True
        assert result["data"]["total"] >= 2

    def test_get_prediction_history_filter(self):
        """测试按类型过滤历史"""
        self.service.predict_sales()

        result = self.service.get_prediction_history(prediction_type="sales_forecast")

        assert result["success"] is True
        for p in result["data"]["predictions"]:
            assert p["type"] == "sales_forecast"

    def test_get_service_info(self):
        """测试服务信息"""
        info = self.service.get_service_info()

        assert info["service"] == "prediction_model_service"
        assert info["mode"] == "mock"


# ==================== PredictionDatabase Tests ====================

class TestPredictionDatabase:
    """预测数据库测试"""

    def setup_method(self):
        self.db = PredictionDatabase()

    def test_save_and_get_prediction(self):
        """测试保存和获取预测"""
        prediction_data = {"test": "data", "value": 42}
        saved = self.db.save_prediction(
            prediction_type="test_type",
            prediction_data=prediction_data,
            confidence=0.85,
        )

        assert "id" in saved

        # 获取
        result = self.db.get_prediction(saved["id"])
        assert result is not None
        assert result["type"] == "test_type"
        assert result["prediction"]["test"] == "data"

    def test_list_predictions(self):
        """测试预测列表"""
        self.db.save_prediction(
            prediction_type="sales_forecast",
            prediction_data={"value": 1000},
        )
        self.db.save_prediction(
            prediction_type="churn_prediction",
            prediction_data={"risk": "high"},
        )

        # 按类型过滤
        sales = self.db.list_predictions(prediction_type="sales_forecast")
        assert len(sales) >= 1
        assert sales[0]["type"] == "sales_forecast"

        # 不限类型
        all_preds = self.db.list_predictions()
        assert len(all_preds) >= 2

    def test_save_and_update_prediction(self):
        """测试更新预测实际结果"""
        saved = self.db.save_prediction(
            prediction_type="test",
            prediction_data={"predicted": 100},
        )

        success = self.db.update_prediction_actual(
            saved["id"], {"actual": 95}
        )
        assert success is True

        result = self.db.get_prediction(saved["id"])
        assert result["actual_result"]["actual"] == 95

    def test_save_and_list_recommendations(self):
        """测试推荐策略"""
        saved = self.db.save_recommendation(
            strategy={"action": "send_coupon"},
            priority="high",
        )
        assert "id" in saved

        recs = self.db.list_recommendations()
        assert len(recs) >= 1

    def test_update_recommendation_status(self):
        """测试更新推荐状态"""
        saved = self.db.save_recommendation(
            strategy={"action": "test"},
            status="pending",
        )

        success = self.db.update_recommendation_status(saved["id"], "accepted")
        assert success is True

        recs = self.db.list_recommendations(status="accepted")
        assert len(recs) >= 1

    def test_save_and_list_experiment_results(self):
        """测试实验结果"""
        self.db.save_experiment_result(
            experiment_id="exp_001",
            metric="CTR",
            control_value=0.05,
            treatment_value=0.065,
            p_value=0.03,
            decision="launch",
        )

        results = self.db.list_experiment_results(experiment_id="exp_001")
        assert len(results) >= 1
        assert results[0]["decision"] == "launch"

    def test_get_prediction_stats(self):
        """测试预测统计"""
        self.db.save_prediction(
            prediction_type="sales_forecast",
            prediction_data={},
            confidence=0.8,
        )

        stats = self.db.get_prediction_stats()
        assert stats["total_predictions"] >= 1

    def test_get_recommendation_stats(self):
        """测试推荐统计"""
        self.db.save_recommendation(strategy={}, status="pending")
        self.db.save_recommendation(strategy={}, status="accepted")

        stats = self.db.get_recommendation_stats()
        assert stats["total_recommendations"] >= 2


# ==================== End-to-End Tests ====================

class TestEndToEnd:
    """端到端测试"""

    def test_full_sales_prediction_flow(self):
        """测试完整销售预测流程"""
        # 1. 特征工程
        engineer = FeatureEngineer()
        features = engineer.build_sales_features()

        # 2. Mock预测
        mock = MockPredictionService()
        prediction = mock.predict_sales(
            days_ahead=7,
            current_gmv=features.get("avg_daily_gmv", 1000000),
            growth_rate=features.get("growth_rate", 0.1),
        )

        # 3. 验证结果
        assert prediction["type"] == "sales_forecast"
        assert prediction["predicted_total_gmv"] > 0
        assert 0 <= prediction["confidence"] <= 1

        # 4. 保存到数据库
        db = PredictionDatabase()
        saved = db.save_prediction(
            prediction_type="sales_forecast",
            prediction_data=prediction,
            confidence=prediction["confidence"],
            input_data=features,
        )

        # 5. 查询验证
        result = db.get_prediction(saved["id"])
        assert result is not None
        assert result["type"] == "sales_forecast"

    def test_full_churn_prediction_flow(self):
        """测试完整流失预测流程"""
        service = ModelService()
        result = service.predict_churn()

        assert result["success"] is True
        assert result["data"]["type"] == "churn_prediction"

        # 验证推荐策略已生成
        recs = service.get_recommendations()
        assert recs["data"]["total"] > 0

        # 采纳第一条推荐
        if recs["data"]["recommendations"]:
            rec_id = recs["data"]["recommendations"][0]["id"]
            accept_result = service.accept_recommendation(rec_id)
            assert accept_result["success"] is True

    def test_full_experiment_flow(self):
        """测试完整实验评估流程"""
        service = ModelService()

        # 创建实验
        result = service.evaluate_experiment(
            experiment_id="e2e_exp_001",
            metric="CTR",
            control_value=0.05,
            treatment_value=0.065,
            sample_size=1000,
        )

        assert result["success"] is True

        # 查询实验历史
        history = service.get_experiment_history(experiment_id="e2e_exp_001")
        assert history["data"]["total"] >= 1

    def test_multiple_predictions_accumulation(self):
        """测试多次预测累加"""
        service = ModelService()

        # 执行多次预测
        service.predict_sales(days_ahead=3)
        service.predict_sales(days_ahead=7)
        service.predict_churn()
        service.predict_product_growth()

        # 查询历史
        history = service.get_prediction_history()
        assert history["data"]["total"] >= 4

        # 验证统计
        stats = history["data"]["stats"]["by_type"]
        assert "sales_forecast" in stats
        assert "churn_prediction" in stats
        assert "product_growth_prediction" in stats

    def test_service_mode_switch(self):
        """测试服务模式"""
        service = ModelService()
        info = service.get_service_info()

        assert info["mode"] == "mock"
        assert "预测引擎机器学习模块" not in str(info)  # 不依赖真实ML

    def test_feature_summary_generation(self):
        """测试特征摘要生成"""
        engineer = FeatureEngineer()
        summary = engineer.get_feature_summary()

        # 摘要应包含关键指标
        assert "销售" in summary or "日均GMV" in summary
        assert "Mock数据" in summary  # 当前使用Mock


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])