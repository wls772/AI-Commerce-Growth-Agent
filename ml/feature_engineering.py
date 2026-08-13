"""
Feature Engineering - 特征工程模块

职责：
1. 从多源数据中提取预测特征
2. 构建销售、用户、商品三类特征集
3. 支持特征标准化、归一化
4. 输出可供模型使用的特征向量

特征分类：
- 时间特征：星期几、是否节假日、月初/月末
- 销售特征：GMV、订单量、客单价、环比增长率
- 用户特征：DAU、留存率、新用户数、流失率
- 广告特征：CTR、CVR、ROI、广告投入变化
- 商品特征：销量排名、价格变化、评分趋势
- 外部特征：竞品价格变化、行业趋势
"""

import json
import math
import random
from datetime import datetime, timedelta
from typing import Optional

from app.logger import logger


class FeatureEngineer:
    """特征工程引擎 - 从多源数据构建预测特征"""

    def __init__(self, data_source: Optional[dict] = None):
        """
        初始化特征工程引擎

        Args:
            data_source: 可选的数据源字典，包含:
                - sales_data: 销售数据列表
                - user_data: 用户数据字典
                - ad_data: 广告数据列表
                - product_data: 商品数据列表
                - competitor_data: 竞品数据列表
        """
        self.data_source = data_source or {}
        self._feature_cache = {}

    # ==================== 时间特征 ====================

    @staticmethod
    def build_time_features(target_date: Optional[datetime] = None) -> dict:
        """
        构建时间特征

        Args:
            target_date: 目标日期，默认为今天

        Returns:
            时间特征字典
        """
        dt = target_date or datetime.now()

        return {
            "day_of_week": dt.weekday(),
            "is_weekend": 1 if dt.weekday() >= 5 else 0,
            "is_month_start": 1 if dt.day <= 3 else 0,
            "is_month_end": 1 if dt.day >= 28 else 0,
            "day_of_month": dt.day,
            "month": dt.month,
            "quarter": (dt.month - 1) // 3 + 1,
            "is_holiday": FeatureEngineer._check_holiday(dt),
            "is_promotion_season": FeatureEngineer._check_promotion_season(dt),
            "week_of_year": dt.isocalendar()[1],
        }

    @staticmethod
    def _check_holiday(dt: datetime) -> int:
        """检查是否为节假日（简化版）"""
        # 中国主要节假日（简化）
        holidays = [
            (1, 1),   # 元旦
            (2, 14),  # 情人节
            (3, 8),   # 妇女节
            (5, 1),   # 劳动节
            (5, 4),   # 青年节
            (6, 1),   # 儿童节
            (7, 7),   # 七夕
            (9, 10),  # 教师节
            (10, 1),  # 国庆
            (12, 25), # 圣诞
        ]
        # 双十一、双十二
        big_promotions = [
            (11, 11), # 双十一
            (12, 12), # 双十二
            (6, 18),  # 618
        ]
        if (dt.month, dt.day) in holidays + big_promotions:
            return 1
        # 春节（简化为2月第4周）
        if dt.month == 2 and 15 <= dt.day <= 25:
            return 1
        return 0

    @staticmethod
    def _check_promotion_season(dt: datetime) -> int:
        """检查是否为促销季节"""
        promotion_months = [6, 11, 12]  # 618、双11、双12
        if dt.month in promotion_months:
            return 1
        # 月底最后一周
        if dt.day >= 25:
            return 1
        return 0

    # ==================== 销售特征 ====================

    def build_sales_features(self, days: int = 30) -> dict:
        """
        构建销售预测特征

        Args:
            days: 历史天数

        Returns:
            销售特征字典
        """
        sales_data = self.data_source.get("sales_data", [])

        if not sales_data:
            # 生成Mock特征
            return self._generate_mock_sales_features(days)

        # 从数据中提取特征
        recent = sales_data[-days:] if len(sales_data) >= days else sales_data

        total_gmv = sum(d.get("gmv", 0) for d in recent)
        total_orders = sum(d.get("orders", 0) for d in recent)
        avg_order_value = total_gmv / max(total_orders, 1)

        # 环比增长
        half = len(recent) // 2
        first_half_gmv = sum(d.get("gmv", 0) for d in recent[:half])
        second_half_gmv = sum(d.get("gmv", 0) for d in recent[half:])
        growth_rate = (second_half_gmv - first_half_gmv) / max(first_half_gmv, 1)

        # 波动率
        gmv_values = [d.get("gmv", 0) for d in recent]
        volatility = self._calc_volatility(gmv_values)

        # 趋势方向
        trend = self._determine_trend(gmv_values)

        time_features = self.build_time_features()

        features = {
            "total_gmv": total_gmv,
            "avg_daily_gmv": total_gmv / max(days, 1),
            "total_orders": total_orders,
            "avg_daily_orders": total_orders / max(days, 1),
            "avg_order_value": avg_order_value,
            "growth_rate": growth_rate,
            "volatility": volatility,
            "trend_direction": trend,
            "sales_volume_trend": self._calc_slope(gmv_values),
            **time_features,
            "is_mock_data": False,
        }

        logger.info(f"[FeatureEngineer] 销售特征构建完成: GMV={total_gmv:.0f}, 增长率={growth_rate:.2%}")
        return features

    def _generate_mock_sales_features(self, days: int) -> dict:
        """生成Mock销售特征（无真实数据时使用）"""
        time_features = self.build_time_features()

        base_gmv = 1000000
        growth = random.uniform(-0.05, 0.20)
        volatility = random.uniform(0.05, 0.25)

        return {
            "total_gmv": base_gmv * days,
            "avg_daily_gmv": base_gmv,
            "total_orders": int(days * random.uniform(800, 1500)),
            "avg_daily_orders": random.uniform(800, 1500),
            "avg_order_value": random.uniform(80, 150),
            "growth_rate": growth,
            "volatility": volatility,
            "trend_direction": 1 if growth > 0.05 else (-1 if growth < -0.05 else 0),
            "sales_volume_trend": growth * 100,
            **time_features,
            "is_mock_data": True,
        }

    # ==================== 用户特征 ====================

    def build_user_features(self) -> dict:
        """
        构建用户流失预测特征

        Returns:
            用户特征字典
        """
        user_data = self.data_source.get("user_data", {})

        if not user_data:
            return self._generate_mock_user_features()

        features = {
            "total_users": user_data.get("total_users", 0),
            "active_users": user_data.get("active_users", 0),
            "new_users": user_data.get("new_users", 0),
            "churned_users": user_data.get("churned_users", 0),
            "retention_rate": user_data.get("retention_rate", 0),
            "avg_session_count": user_data.get("avg_session_count", 0),
            "avg_session_duration": user_data.get("avg_session_duration", 0),
            "recency_days": user_data.get("recency_days", 0),
            "frequency": user_data.get("frequency", 0),
            "monetary_value": user_data.get("monetary_value", 0),
            "is_mock_data": False,
        }

        # 计算衍生特征
        features["churn_rate"] = features["churned_users"] / max(features["total_users"], 1)
        features["engagement_score"] = (
            features["avg_session_count"] * 0.3
            + features["retention_rate"] * 0.4
            + min(features["avg_session_duration"] / 3600, 1) * 0.3
        )

        logger.info(f"[FeatureEngineer] 用户特征构建完成: DAU={features['active_users']}, 留存率={features['retention_rate']:.2%}")
        return features

    def _generate_mock_user_features(self) -> dict:
        """生成Mock用户特征"""
        total_users = random.randint(50000, 200000)
        active_ratio = random.uniform(0.3, 0.6)

        return {
            "total_users": total_users,
            "active_users": int(total_users * active_ratio),
            "new_users": int(total_users * random.uniform(0.02, 0.08)),
            "churned_users": int(total_users * random.uniform(0.05, 0.15)),
            "retention_rate": random.uniform(0.6, 0.85),
            "avg_session_count": random.uniform(2, 8),
            "avg_session_duration": random.uniform(300, 1200),
            "recency_days": random.randint(1, 30),
            "frequency": random.uniform(5, 20),
            "monetary_value": random.uniform(500, 3000),
            "churn_rate": random.uniform(0.05, 0.15),
            "engagement_score": random.uniform(0.3, 0.8),
            "is_mock_data": True,
        }

    # ==================== 商品特征 ====================

    def build_product_features(self, category: Optional[str] = None) -> dict:
        """
        构建商品增长预测特征

        Args:
            category: 商品分类

        Returns:
            商品特征字典
        """
        product_data = self.data_source.get("product_data", [])

        if not product_data:
            return self._generate_mock_product_features(category)

        filtered = [p for p in product_data if not category or p.get("category") == category]
        if not filtered:
            return self._generate_mock_product_features(category)

        features_list = []
        for product in filtered[:20]:  # 取Top20商品
            features_list.append({
                "product_id": product.get("id", ""),
                "sales_volume": product.get("sales_volume", 0),
                "sales_growth": product.get("sales_growth", 0),
                "price": product.get("price", 0),
                "price_change": product.get("price_change", 0),
                "rating": product.get("rating", 0),
                "rating_change": product.get("rating_change", 0),
                "review_count": product.get("review_count", 0),
                "review_growth": product.get("review_growth", 0),
                "stock_level": product.get("stock_level", 0),
                "competitor_price_diff": product.get("competitor_price_diff", 0),
            })

        features = {
            "products": features_list,
            "total_products": len(filtered),
            "avg_growth_rate": sum(p.get("sales_growth", 0) for p in filtered) / max(len(filtered), 1),
            "top_growth_products": sorted(filtered, key=lambda x: x.get("sales_growth", 0), reverse=True)[:5],
            "top_declining_products": sorted(filtered, key=lambda x: x.get("sales_growth", 0))[:5],
            "is_mock_data": False,
        }

        logger.info(f"[FeatureEngineer] 商品特征构建完成: {len(filtered)} 个商品, 平均增长={features['avg_growth_rate']:.2%}")
        return features

    def _generate_mock_product_features(self, category: Optional[str] = None) -> dict:
        """生成Mock商品特征"""
        categories = category or ["儿童防晒", "母婴洗护", "辅食零食", "用品工具"]

        mock_products = []
        for i in range(10):
            growth = random.uniform(-0.3, 0.5)
            mock_products.append({
                "product_id": f"mock_product_{i}",
                "sales_volume": random.randint(500, 10000),
                "sales_growth": growth,
                "price": random.uniform(30, 500),
                "price_change": random.uniform(-0.1, 0.1),
                "rating": random.uniform(3.5, 5.0),
                "rating_change": random.uniform(-0.1, 0.1),
                "review_count": random.randint(50, 5000),
                "review_growth": random.uniform(-0.2, 0.3),
                "stock_level": random.randint(20, 100),
                "competitor_price_diff": random.uniform(-0.2, 0.2),
                "category": random.choice(categories) if isinstance(categories, list) else categories,
            })

        avg_growth = sum(p["sales_growth"] for p in mock_products) / len(mock_products)

        return {
            "products": mock_products,
            "total_products": len(mock_products),
            "avg_growth_rate": avg_growth,
            "top_growth_products": sorted(mock_products, key=lambda x: x["sales_growth"], reverse=True)[:5],
            "top_declining_products": sorted(mock_products, key=lambda x: x["sales_growth"])[:5],
            "is_mock_data": True,
        }

    # ==================== 广告特征 ====================

    def build_ad_features(self) -> dict:
        """
        构建广告特征

        Returns:
            广告特征字典
        """
        ad_data = self.data_source.get("ad_data", [])

        if not ad_data:
            return self._generate_mock_ad_features()

        features = {
            "total_spend": sum(a.get("spend", 0) for a in ad_data),
            "avg_ctr": sum(a.get("ctr", 0) for a in ad_data) / max(len(ad_data), 1),
            "avg_cvr": sum(a.get("cvr", 0) for a in ad_data) / max(len(ad_data), 1),
            "avg_roi": sum(a.get("roi", 0) for a in ad_data) / max(len(ad_data), 1),
            "total_impressions": sum(a.get("impressions", 0) for a in ad_data),
            "total_clicks": sum(a.get("clicks", 0) for a in ad_data),
            "is_mock_data": False,
        }

        features["cpc"] = features["total_spend"] / max(features["total_clicks"], 1)
        features["conversion_value"] = features["avg_roi"] * features["total_spend"]
        features["ad_efficiency_score"] = features["avg_ctr"] * 0.3 + features["avg_cvr"] * 0.3 + min(features["avg_roi"], 5) / 5 * 0.4

        logger.info(f"[FeatureEngineer] 广告特征构建完成: CTR={features['avg_ctr']:.2%}, ROI={features['avg_roi']:.2f}")
        return features

    def _generate_mock_ad_features(self) -> dict:
        """生成Mock广告特征"""
        ctr = random.uniform(0.02, 0.08)
        cvr = random.uniform(0.02, 0.06)
        roi = random.uniform(1.0, 3.5)

        return {
            "total_spend": random.uniform(50000, 200000),
            "avg_ctr": ctr,
            "avg_cvr": cvr,
            "avg_roi": roi,
            "total_impressions": random.randint(500000, 2000000),
            "total_clicks": random.randint(10000, 50000),
            "cpc": random.uniform(2, 8),
            "conversion_value": random.uniform(30000, 150000),
            "ad_efficiency_score": random.uniform(0.3, 0.8),
            "is_mock_data": True,
        }

    # ==================== 辅助计算方法 ====================

    @staticmethod
    def _calc_volatility(values: list) -> float:
        """计算波动率"""
        if len(values) < 2:
            return 0.0
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        return math.sqrt(variance) / max(mean, 1)

    @staticmethod
    def _determine_trend(values: list) -> int:
        """
        判断趋势方向
        返回: 1=上升, -1=下降, 0=平稳
        """
        if len(values) < 5:
            return 0

        half = len(values) // 2
        first_avg = sum(values[:half]) / half
        second_avg = sum(values[half:]) / (len(values) - half)

        if second_avg > first_avg * 1.05:
            return 1
        elif second_avg < first_avg * 0.95:
            return -1
        return 0

    @staticmethod
    def _calc_slope(values: list) -> float:
        """计算线性回归斜率"""
        if len(values) < 2:
            return 0.0
        n = len(values)
        x_mean = (n - 1) / 2
        y_mean = sum(values) / n

        numerator = sum((i - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        return numerator / max(denominator, 1)

    # ==================== 特征向量生成 ====================

    def build_feature_vector(self, prediction_type: str) -> dict:
        """
        根据预测类型构建完整特征向量

        Args:
            prediction_type: 预测类型 (sales / churn / product)

        Returns:
            包含特征向量和元数据的字典
        """
        if prediction_type == "sales":
            sales_features = self.build_sales_features()
            ad_features = self.build_ad_features()
            time_features = self.build_time_features()

            feature_vector = {
                **sales_features,
                "ad_ctr": ad_features["avg_ctr"],
                "ad_cvr": ad_features["avg_cvr"],
                "ad_roi": ad_features["avg_roi"],
                "ad_spend": ad_features["total_spend"],
                **{k: v for k, v in time_features.items() if k.startswith("is_") or k.endswith("_month")},
            }

        elif prediction_type == "churn":
            user_features = self.build_user_features()

            feature_vector = {
                **user_features,
            }

        elif prediction_type == "product":
            product_features = self.build_product_features()

            feature_vector = {
                "total_products": product_features["total_products"],
                "avg_growth_rate": product_features["avg_growth_rate"],
                "top_growth_count": len(product_features["top_growth_products"]),
                "top_decline_count": len(product_features["top_declining_products"]),
            }

        else:
            raise ValueError(f"未知的预测类型: {prediction_type}")

        # 标记数据源
        feature_vector["prediction_type"] = prediction_type
        feature_vector["generated_time"] = datetime.now().isoformat()

        logger.info(f"[FeatureEngineer] 特征向量构建完成: type={prediction_type}, mock={feature_vector.get('is_mock_data', False)}")
        return feature_vector

    # ==================== 批量特征构建 ====================

    def build_all_features(self) -> dict:
        """
        构建所有类型的特征

        Returns:
            包含三类特征的字典
        """
        return {
            "sales": self.build_sales_features(),
            "user": self.build_user_features(),
            "product": self.build_product_features(),
            "ad": self.build_ad_features(),
            "time": self.build_time_features(),
        }

    # ==================== 特征摘要 ====================

    def get_feature_summary(self) -> str:
        """
        获取特征摘要（用于日志和调试）

        Returns:
            特征摘要文本
        """
        all_features = self.build_all_features()

        lines = ["=== 特征工程摘要 ==="]

        if "sales" in all_features:
            sf = all_features["sales"]
            lines.append(f"销售: 日均GMV={sf.get('avg_daily_gmv', 0):.0f}, 增长率={sf.get('growth_rate', 0):.2%}")

        if "user" in all_features:
            uf = all_features["user"]
            lines.append(f"用户: DAU={uf.get('active_users', 0)}, 留存率={uf.get('retention_rate', 0):.2%}")

        if "product" in all_features:
            pf = all_features["product"]
            lines.append(f"商品: {pf.get('total_products', 0)}个商品, 平均增长={pf.get('avg_growth_rate', 0):.2%}")

        if "ad" in all_features:
            af = all_features["ad"]
            lines.append(f"广告: CTR={af.get('avg_ctr', 0):.2%}, ROI={af.get('avg_roi', 0):.2f}")

        if all_features.get("sales", {}).get("is_mock_data"):
            lines.append("⚠️ 当前使用Mock数据（无真实数据源）")

        return "\n".join(lines)