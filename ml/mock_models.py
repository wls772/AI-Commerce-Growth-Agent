"""
Mock Models - 预测模型降级方案

当无真实训练数据或ML库不可用时，使用基于规则的预测模型
保证系统在任何环境下都能正常工作

策略：
1. 销售预测：基于当前趋势 + 季节性因子 + 随机波动
2. 用户流失：基于RFM模型简化版
3. 商品增长：基于评分、评论增长、销量趋势加权
"""

import math
import random
from datetime import datetime, timedelta
from typing import Optional

from app.logger import logger


class MockPredictionService:
    """Mock预测服务 - 基于规则的预测模型"""

    def __init__(self):
        self._prediction_cache = {}

    # ==================== 销售预测 ====================

    def predict_sales(
        self,
        days_ahead: int = 7,
        current_gmv: float = 0,
        growth_rate: float = 0,
        is_weekend: bool = False,
        is_promotion: bool = False,
    ) -> dict:
        """
        销售预测（Mock版）

        Args:
            days_ahead: 预测天数
            current_gmv: 当前日均GMV
            growth_rate: 当前增长率
            is_weekend: 是否为周末
            is_promotion: 是否为促销期

        Returns:
            预测结果字典
        """
        # 基础预测
        base_factor = 1.0 + growth_rate * days_ahead

        # 周末效应
        if is_weekend:
            base_factor *= random.uniform(1.05, 1.15)

        # 促销效应
        if is_promotion:
            base_factor *= random.uniform(1.15, 1.35)

        # 随机波动（±10%）
        noise = random.uniform(0.9, 1.1)
        base_factor *= noise

        # 计算预测值
        predicted_daily_gmv = current_gmv * base_factor if current_gmv > 0 else random.uniform(800000, 1500000)
        predicted_total_gmv = predicted_daily_gmv * days_ahead

        # 趋势判断
        if growth_rate > 0.1:
            trend = "strong_up"
            trend_desc = "强劲上升趋势"
        elif growth_rate > 0.03:
            trend = "up"
            trend_desc = "温和上升趋势"
        elif growth_rate > -0.03:
            trend = "stable"
            trend_desc = "稳定趋势"
        elif growth_rate > -0.1:
            trend = "down"
            trend_desc = "温和下降趋势"
        else:
            trend = "strong_down"
            trend_desc = "明显下降趋势"

        # 置信度计算
        confidence = self._calc_confidence(
            base_data_good=current_gmv > 0,
            days_ahead=days_ahead,
            is_promotion=is_promotion,
        )

        # 影响因素分析
        factors = self._analyze_sales_factors(
            growth_rate, is_weekend, is_promotion, days_ahead
        )

        return {
            "type": "sales_forecast",
            "period": f"next_{days_ahead}_days",
            "predicted_daily_gmv": round(predicted_daily_gmv, 2),
            "predicted_total_gmv": round(predicted_total_gmv, 2),
            "growth_rate_change": round(growth_rate * 100, 2),
            "trend": trend,
            "trend_description": trend_desc,
            "forecast": f"未来{days_ahead}天预计GMV {predicted_total_gmv:,.0f}元，{trend_desc}",
            "confidence": round(confidence, 2),
            "factors": factors,
            "predicted_at": datetime.now().isoformat(),
            "model": "mock_rule_based",
        }

    def _analyze_sales_factors(
        self, growth_rate: float, is_weekend: bool,
        is_promotion: bool, days: int
    ) -> list:
        """分析销售影响因素"""
        factors = []

        if is_promotion:
            factors.append({
                "name": "促销活动",
                "impact": "positive",
                "description": "促销活动期间GMV预计提升15-35%",
            })

        if is_weekend:
            factors.append({
                "name": "周末效应",
                "impact": "positive",
                "description": "周末流量通常比工作日高5-15%",
            })

        if abs(growth_rate) > 0.1:
            direction = "上升" if growth_rate > 0 else "下降"
            factors.append({
                "name": f"近期{direction}趋势",
                "impact": "positive" if growth_rate > 0 else "negative",
                "description": f"近期增长率{growth_rate:+.1%}，预计将延续该趋势",
            })

        if days > 14:
            factors.append({
                "name": "长期预测",
                "impact": "neutral",
                "description": "长期预测不确定性较高，建议结合更多数据源",
            })

        if not factors:
            factors.append({
                "name": "平稳期",
                "impact": "neutral",
                "description": "未发现显著影响因素，预计保持当前水平",
            })

        return factors

    # ==================== 用户流失预测 ====================

    def predict_churn(
        self,
        user_data: Optional[dict] = None,
    ) -> dict:
        """
        用户流失预测（Mock版）

        Args:
            user_data: 用户数据

        Returns:
            流失预测结果
        """
        data = user_data or {}

        total_users = data.get("total_users", 100000)
        active_users = data.get("active_users", int(total_users * 0.5))
        new_users = data.get("new_users", int(total_users * 0.05))
        retention_rate = data.get("retention_rate", 0.75)

        # RFM评分（简化版）
        risk_users = []
        high_risk_count = 0
        medium_risk_count = 0
        low_risk_count = 0

        for i in range(min(20, total_users // 100)):
            risk_score = random.random()
            user = {
                "user_id": f"user_{i}_{datetime.now().strftime('%Y%m%d')}",
                "risk_score": round(risk_score, 2),
                "risk_level": "",
                "last_active_days_ago": random.randint(1, 60),
                "purchase_count": random.randint(0, 15),
                "total_spent": round(random.uniform(0, 5000), 2),
                "engagement_score": round(random.uniform(0.1, 1.0), 2),
            }

            # 风险分级
            if risk_score > 0.7:
                user["risk_level"] = "high"
                high_risk_count += 1
            elif risk_score > 0.4:
                user["risk_level"] = "medium"
                medium_risk_count += 1
            else:
                user["risk_level"] = "low"
                low_risk_count += 1

            risk_users.append(user)

        # 统计
        total_at_risk = high_risk_count + medium_risk_count
        churn_probability = total_at_risk / max(len(risk_users), 1)

        return {
            "type": "churn_prediction",
            "summary": {
                "total_users_analyzed": len(risk_users),
                "high_risk_count": high_risk_count,
                "medium_risk_count": medium_risk_count,
                "low_risk_count": low_risk_count,
                "estimated_churn_rate": round(churn_probability, 2),
            },
            "risk_users": risk_users[:10],
            "risk_distribution": {
                "high": high_risk_count,
                "medium": medium_risk_count,
                "low": low_risk_count,
            },
            "risk_segments": [
                {"segment": "high_risk", "count": high_risk_count, "description": "流失概率>70%"},
                {"segment": "medium_risk", "count": medium_risk_count, "description": "流失概率40-70%"},
                {"segment": "low_risk", "count": low_risk_count, "description": "流失概率<40%"},
            ],
            "overall_risk": {
                "risk_level": "high" if high_risk_count > 5 else ("medium" if high_risk_count > 2 else "low"),
                "churn_rate": round(churn_probability, 2),
                "total_at_risk": total_at_risk,
            },
            "confidence": round(random.uniform(0.75, 0.92), 2),
            "recommendations": self._generate_churn_recommendations(
                high_risk_count, medium_risk_count
            ),
            "predicted_at": datetime.now().isoformat(),
            "model": "mock_rfm_based",
        }

    def _generate_churn_recommendations(self, high_risk: int, medium_risk: int) -> list:
        """生成用户召回建议"""
        recommendations = []

        if high_risk > 0:
            recommendations.append({
                "target": "high_risk_users",
                "action": "send_coupon",
                "description": "向高风险用户发送专属优惠券，优惠券金额建议为其平均消费额的20%",
                "priority": "high",
                "expected_impact": "预计可召回15-25%的高风险用户",
            })

            recommendations.append({
                "target": "high_risk_users",
                "action": "retargeting_ad",
                "description": "针对高风险用户投放召回广告，重点展示新品和优惠活动",
                "priority": "high",
                "expected_impact": "预计可触达80%的高风险用户",
            })

        if medium_risk > 0:
            recommendations.append({
                "target": "medium_risk_users",
                "action": "push_notification",
                "description": "向中风险用户推送个性化内容和活动通知",
                "priority": "medium",
                "expected_impact": "预计可降低10%的流失率",
            })

        recommendations.append({
            "target": "all_users",
            "action": "engagement_campaign",
            "description": "开展用户互动活动（签到、积分、社群活动），提升用户粘性",
            "priority": "medium",
            "expected_impact": "预计提升整体留存率3-5%",
        })

        return recommendations

    # ==================== 商品增长预测 ====================

    def predict_product_growth(
        self,
        product_data: Optional[list] = None,
        category: Optional[str] = None,
    ) -> dict:
        """
        商品增长预测（Mock版）

        Args:
            product_data: 商品数据列表
            category: 商品分类

        Returns:
            商品增长预测结果
        """
        products = product_data or [
            {
                "product_id": f"mock_{i}",
                "name": f"模拟商品{i}",
                "sales_volume": random.randint(100, 10000),
                "sales_growth": random.uniform(-0.2, 0.4),
                "rating": random.uniform(3.5, 5.0),
                "review_count": random.randint(10, 5000),
                "review_growth": random.uniform(-0.1, 0.3),
                "stock_level": random.randint(10, 100),
                "category": category or "儿童防晒",
            }
            for i in range(10)
        ]

        growth_opportunities = []
        decline_risks = []

        for product in products:
            # 计算增长潜力分
            growth_score = self._calc_growth_score(product)
            product["growth_score"] = growth_score

            # 判断分类
            if growth_score > 0.7:
                growth_opportunities.append({
                    **product,
                    "opportunity_level": "high",
                    "recommendations": self._generate_product_rec(product, "opportunity"),
                })
            elif growth_score < 0.3:
                decline_risks.append({
                    **product,
                    "risk_level": "high",
                    "recommendations": self._generate_product_rec(product, "risk"),
                })

        # 排序
        growth_opportunities.sort(key=lambda x: x["growth_score"], reverse=True)
        decline_risks.sort(key=lambda x: x["growth_score"])

        return {
            "type": "product_growth_prediction",
            "analysis_period": datetime.now().strftime("%Y-%m-%d"),
            "total_products_analyzed": len(products),
            "growth_opportunities": growth_opportunities[:5],
            "decline_risks": decline_risks[:5],
            "summary": {
                "high_potential_count": len(growth_opportunities),
                "risk_count": len(decline_risks),
                "category": category or "all",
            },
            "confidence": round(random.uniform(0.7, 0.9), 2),
            "predicted_at": datetime.now().isoformat(),
            "model": "mock_score_based",
        }

    @staticmethod
    def _calc_growth_score(product: dict) -> float:
        """计算商品增长潜力分（0-1）"""
        score = 0.5  # 基础分

        sales_growth = product.get("sales_growth", 0)
        rating = product.get("rating", 4.0)
        review_growth = product.get("review_growth", 0)
        stock = product.get("stock_level", 50)

        # 销量增长贡献
        score += max(-0.2, min(0.3, sales_growth * 0.5))

        # 评分贡献
        score += (rating - 4.0) * 0.15

        # 评论增长贡献
        score += max(-0.1, min(0.15, review_growth * 0.3))

        # 库存充足度
        if stock > 80:
            score += 0.05
        elif stock < 20:
            score -= 0.1

        return max(0.0, min(1.0, score))

    @staticmethod
    def _generate_product_rec(product: dict, rec_type: str) -> list:
        """生成商品推荐"""
        if rec_type == "opportunity":
            return [
                "增加库存备货，避免断货",
                "优化广告投放，加大推广力度",
                "扩展销售渠道，进入更多平台",
                "优化商品详情页，提升转化率",
            ]
        else:
            return [
                "分析下降原因（竞品/季节性/自身问题）",
                "调整定价策略，提升竞争力",
                "优化商品卖点描述",
                "考虑清仓或转型策略",
            ]

    # ==================== 实验评估 ====================

    def evaluate_experiment(
        self,
        control_metric: float,
        treatment_metric: float,
        sample_size: int = 1000,
        metric_name: str = "CTR",
    ) -> dict:
        """
        评估A/B实验（Mock版）

        Args:
            control_metric: 对照组指标
            treatment_metric: 实验组指标
            sample_size: 样本量
            metric_name: 指标名称

        Returns:
            实验评估结果
        """
        # 计算lift
        lift = (treatment_metric - control_metric) / max(control_metric, 0.001)

        # 计算p-value（简化版）
        # 样本量越大，p-value越小
        se = math.sqrt(abs(control_metric) * (1 - abs(control_metric)) / max(sample_size, 1))
        z_score = abs(treatment_metric - control_metric) / max(se, 0.0001)
        p_value = 2 * (1 - self._normal_cdf(z_score))

        # 置信度
        confidence = 1 - p_value

        # 决策
        decision, reasoning = self._make_decision(
            lift, p_value, confidence, sample_size, metric_name
        )

        return {
            "type": "experiment_evaluation",
            "metric": metric_name,
            "control": {
                "value": round(control_metric, 4),
                "sample_size": sample_size,
            },
            "treatment": {
                "value": round(treatment_metric, 4),
                "sample_size": sample_size,
            },
            "lift_percent": round(lift * 100, 2),
            "p_value": round(p_value, 4),
            "confidence": round(confidence, 4),
            "decision": decision,
            "reasoning": reasoning,
            "recommendations": self._get_experiment_recommendations(decision, lift, metric_name),
            "evaluated_at": datetime.now().isoformat(),
            "model": "mock_statistical",
        }

    @staticmethod
    def _normal_cdf(x: float) -> float:
        """标准正态分布CDF近似"""
        return 0.5 * (1 + math.erf(x / math.sqrt(2)))

    def _make_decision(
        self,
        lift: float,
        p_value: float,
        confidence: float,
        sample_size: int,
        metric_name: str,
    ) -> tuple:
        """
        做出实验决策

        Returns:
            (decision, reasoning)
        """
        if p_value < 0.05 and lift > 0.1:
            return (
                "launch",
                f"效果显著且提升明显（lift={lift:.1%}, p={p_value:.4f}），建议全面推广"
            )
        elif p_value < 0.05 and lift > 0:
            return (
                "continue",
                f"效果显著但提升有限（lift={lift:.1%}, p={p_value:.4f}），建议继续观察并测试更大样本"
            )
        elif p_value < 0.05 and lift < 0:
            return (
                "stop",
                f"效果显著为负（lift={lift:.1%}, p={p_value:.4f}），建议立即停止此方案"
            )
        elif sample_size < 500:
            return (
                "continue",
                f"样本量不足（n={sample_size}），无法得出统计结论，建议继续收集数据"
            )
        else:
            return (
                "continue",
                f"p-value={p_value:.4f} > 0.05，效果不显著，建议延长实验或调整方案"
            )

    @staticmethod
    def _get_experiment_recommendations(
        decision: str, lift: float, metric: str
    ) -> list:
        """获取实验建议"""
        if decision == "launch":
            return [
                f"将{metric}优化方案全量推广至所有用户",
                "设置监控指标，持续观察全量效果",
                "记录成功经验用于未来实验设计",
            ]
        elif decision == "continue":
            return [
                "保持A/B测试继续运行",
                "考虑扩大样本量以获得更可靠结论",
                "设置数据收集截止时间",
            ]
        else:  # stop
            return [
                "停止当前实验方案",
                "分析失败原因，总结经验",
                "基于分析结果设计新方案",
            ]

    # ==================== 辅助方法 ====================

    @staticmethod
    def _calc_confidence(
        base_data_good: bool = True,
        days_ahead: int = 7,
        is_promotion: bool = False,
    ) -> float:
        """计算预测置信度"""
        confidence = 0.8  # 基础置信度

        if not base_data_good:
            confidence -= 0.2

        # 预测天数越长，置信度越低
        if days_ahead > 14:
            confidence -= 0.15
        elif days_ahead > 7:
            confidence -= 0.05

        # 促销期不确定性增加
        if is_promotion:
            confidence -= 0.05

        return max(0.3, min(0.95, confidence))

    def get_service_info(self) -> dict:
        """获取服务信息"""
        return {
            "model_type": "rule_based_mock",
            "version": "1.0.0",
            "features": [
                "sales_forecast",
                "churn_prediction",
                "product_growth_prediction",
                "experiment_evaluation",
            ],
            "is_mock": True,
            "status": "active",
        }