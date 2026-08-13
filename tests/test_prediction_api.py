"""
Sprint 11: Prediction Engine API集成测试

测试预测引擎API端点
"""
import pytest
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["APP_ENV"] = "testing"
os.environ["ENABLE_RATE_LIMIT"] = "false"

from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


class TestPredictionAPI:
    """预测引擎API集成测试"""

    def test_01_prediction_health(self, client):
        """测试预测引擎健康检查"""
        resp = client.get("/api/predict/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["status"] == "healthy"
        print(f"  [OK] 健康检查: {data['data']['mode']}")

    def test_02_predict_sales(self, client):
        """测试销售预测API"""
        resp = client.post("/api/predict/sales", json={"days_ahead": 7})
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["prediction_type"] == "sales"
        assert "forecast" in data["data"]
        print(f"  [OK] 销售预测: {data['data']['forecast'][:50]}...")

    def test_03_predict_churn(self, client):
        """测试流失预测API"""
        resp = client.post("/api/predict/churn", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["prediction_type"] == "churn"
        print(f"  [OK] 流失预测: {data['data']['overall_risk']['risk_level']}")

    def test_04_predict_products(self, client):
        """测试商品预测API"""
        resp = client.post("/api/predict/products", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert "top_opportunities" in data["data"]
        print(f"  [OK] 商品预测: {len(data['data']['top_opportunities'])} opportunities")

    def test_05_predict_combined(self, client):
        """测试组合预测API"""
        resp = client.post("/api/predict/combined", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert "sales" in data["data"]
        print(f"  [OK] 组合预测: sales+churn+product")

    def test_06_get_recommendations(self, client):
        """测试获取推荐策略"""
        resp = client.get("/api/recommendations")
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        print(f"  [OK] 推荐策略: {len(data['data']['recommendations'])} items")

    def test_07_get_predictions(self, client):
        """测试获取预测历史"""
        resp = client.get("/api/predictions")
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        print(f"  [OK] 预测历史: {len(data['data']['predictions'])} items")

    def test_08_get_prediction_stats(self, client):
        """测试获取预测统计"""
        resp = client.get("/api/predictions/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        print(f"  [OK] 预测统计: total={data['data']['total_predictions']}")

    def test_09_evaluate_experiment(self, client):
        """测试实验评估API"""
        resp = client.post("/api/experiment/evaluate", json={
            "experiment_id": "exp_test_001",
            "experiment_name": "新CTR测试",
            "metric": "CTR",
            "control_value": 0.05,
            "treatment_value": 0.06,
            "control_users": 1000,
            "treatment_users": 1000,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert "decision" in data["data"]
        print(f"  [OK] 实验评估: decision={data['data']['decision']}")

    def test_10_create_experiment_plan(self, client):
        """测试创建实验计划"""
        resp = client.post("/api/experiment/plan", json={
            "hypothesis": "新标题能提升点击率",
            "metric": "CTR",
            "target_days": 7,
            "expected_lift": 0.15,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        print(f"  [OK] 实验计划: {data['data']['status']}")

    def test_11_get_experiments(self, client):
        """测试获取实验历史"""
        resp = client.get("/api/experiments")
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        print(f"  [OK] 实验历史: {len(data['data']['experiments'])} items")


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-v", "--tb=short", "-s"]))