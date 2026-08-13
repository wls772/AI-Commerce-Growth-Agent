"""
Metrics Service - 经营指标计算服务

职责：
1. 从 MCPDatabase、AdvertisingDatabase 等数据源获取原始数据
2. 计算销售/用户/广告/内容等维度的核心指标
3. 生成指标快照并持久化
4. 提供指标趋势对比（日/周/月环比）

指标体系：
- 销售指标：GMV、订单量、客单价、销量
- 用户指标：新增用户、活跃用户、复购率
- 广告指标：CTR、CPC、CVR、ROI、花费
- 内容指标：曝光、互动、转化
"""

from datetime import datetime, timedelta
from typing import Optional

from app.logger import logger
from mcp.database import MCPDatabase
from database.advertising_models import AdvertisingDatabase
from database.dashboard_models import DashboardDatabase


class MetricsService:
    """经营指标计算服务"""

    def __init__(self):
        self.mcp_db = MCPDatabase()
        self.ad_db = AdvertisingDatabase()
        self.dashboard_db = DashboardDatabase()

    def get_overview_metrics(self) -> dict:
        """获取今日经营概览指标"""
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        sales_metrics = self._calc_sales_metrics(today, yesterday)
        ad_metrics = self._calc_advertising_metrics(today, yesterday)
        user_metrics = self._calc_user_metrics()
        content_metrics = self._calc_content_metrics(today, yesterday)

        return {
            "date": today,
            "sales": sales_metrics,
            "advertising": ad_metrics,
            "user": user_metrics,
            "content": content_metrics,
            "overall_health": self._calc_overall_health(
                sales_metrics, ad_metrics, user_metrics
            ),
        }

    def get_trend_metrics(self, days: int = 7) -> list[dict]:
        """获取指标趋势（按日）- 使用导入的真实数据"""
        # 1. 直接查询销售快照，优先用户导入数据
        conn = self.dashboard_db._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM metric_snapshots 
                WHERE metric_type = 'sales' 
                ORDER BY 
                    CASE WHEN data_source = 'imported' THEN 0 ELSE 1 END,
                    snapshot_date DESC
            """)
            snapshots = [
                {
                    "snapshot_date": row["snapshot_date"],
                    "metric_name": row["metric_name"],
                    "metric_value": row["metric_value"],
                    "data_source": row["data_source"] or "seed",
                }
                for row in cursor.fetchall()
            ]
        finally:
            conn.close()

        # 2. 如果有导入数据，按日期聚合
        if snapshots:
            # 检查是否有用户导入的数据
            imported_dates = set(
                s["snapshot_date"] for s in snapshots
                if s.get("data_source") == "imported" and s.get("metric_name") == "gmv"
            )
            
            # 如果有导入数据，只使用导入数据
            if imported_dates:
                filtered_snapshots = [s for s in snapshots if s.get("data_source") == "imported"]
            else:
                filtered_snapshots = snapshots

            # 按日期分组
            date_data = {}
            for s in filtered_snapshots:
                d = s["snapshot_date"]
                if d not in date_data:
                    date_data[d] = {"gmv": 0, "orders": 0}
                name = s["metric_name"]
                if name == "gmv":
                    date_data[d]["gmv"] = s["metric_value"]
                elif name == "orders":
                    date_data[d]["orders"] = s["metric_value"]

            # 取最近 N 天的数据
            sorted_dates = sorted(date_data.keys(), reverse=True)[:days + 1]
            trends = []
            prev_gmv = None

            for d in reversed(sorted_dates):
                data = date_data[d]
                gmv = data["gmv"]
                orders = data["orders"]

                # 计算变化率
                change_pct = 0
                if prev_gmv and prev_gmv > 0:
                    change_pct = round((gmv - prev_gmv) / prev_gmv * 100, 2)

                trends.append({
                    "date": d,
                    "gmv": round(gmv, 2),
                    "orders": orders,
                    "conversion_rate": 0,
                    "ctr": 0,
                    "cvr": 0,
                    "roi": 0,
                    "ad_spend": 0,
                    "gmv_change_pct": change_pct,
                })
                prev_gmv = gmv

            return trends

        # 3. 回退：生成空白趋势
        trends = []
        for i in range(days, -1, -1):
            date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            trends.append({
                "date": date,
                "gmv": 0,
                "orders": 0,
                "conversion_rate": 0,
                "ctr": 0,
                "cvr": 0,
                "roi": 0,
                "ad_spend": 0,
            })
        return trends

    def _calc_sales_metrics(self, date: str, prev_date: str) -> dict:
        """计算销售指标 - 优先使用用户导入的 metric_snapshots 数据"""
        # 1. 直接从数据库查询所有销售类型快照
        conn = self.dashboard_db._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM metric_snapshots 
                WHERE metric_type = 'sales' 
                ORDER BY 
                    CASE WHEN data_source = 'imported' THEN 0 ELSE 1 END,
                    snapshot_date DESC
            """)
            snapshots = [
                {
                    "snapshot_date": row["snapshot_date"],
                    "metric_name": row["metric_name"],
                    "metric_value": row["metric_value"],
                    "data_source": row["data_source"] or "seed",
                }
                for row in cursor.fetchall()
            ]
        finally:
            conn.close()

        # 2. 优先筛选用户导入的数据
        imported_snapshots = [s for s in snapshots if s.get("data_source") == "imported"]
        
        # 如果有导入数据，只使用导入数据
        if imported_snapshots:
            working_snapshots = imported_snapshots
            found_source = "imported"
        else:
            working_snapshots = snapshots
            found_source = "seed"

        # 3. 找最近一次有 GMV 数据的日期
        today_gmv = 0
        today_orders = 0
        prev_gmv = 0
        found_date = None

        # 收集所有有 GMV 的日期（去重），按 SQL 查询顺序（已按数据源+日期排序）
        gmv_dates = []
        seen_dates = set()
        for s in working_snapshots:
            if s.get("metric_name") == "gmv" and s["snapshot_date"] not in seen_dates:
                gmv_dates.append(s["snapshot_date"])
                seen_dates.add(s["snapshot_date"])

        if gmv_dates:
            latest_date = gmv_dates[0]
            prev_date_candidates = [d for d in gmv_dates if d < latest_date]
            latest_prev = prev_date_candidates[0] if prev_date_candidates else None

            for s in working_snapshots:
                snap_date = s["snapshot_date"]
                name = s.get("metric_name", "")
                value = s.get("metric_value", 0)

                if snap_date == latest_date:
                    if name == "gmv":
                        today_gmv = value
                        found_date = latest_date
                    elif name == "orders":
                        today_orders = value

                if latest_prev and snap_date == latest_prev and name == "gmv":
                    prev_gmv = value

        # 4. 如果有数据，直接使用
        if today_gmv > 0:
            avg_order_value = today_gmv / today_orders if today_orders > 0 else 0
            gmv_change = round(
                (today_gmv - prev_gmv) / prev_gmv * 100, 2
            ) if prev_gmv > 0 else 0

            return {
                "gmv": round(today_gmv, 2),
                "orders": today_orders,
                "avg_order_value": round(avg_order_value, 2),
                "total_sales": today_orders,
                "unique_products": 0,
                "gmv_change_pct": gmv_change,
                "conversion_rate": 0,
                "data_source": found_source,
                "data_date": found_date,
            }

        # 5. 回退：从产品表估算（无导入数据时）
        products = self.mcp_db.search_products(limit=100)
        total_gmv = sum(p.get("price", 0) * p.get("sales", 0) for p in products)
        total_orders = sum(p.get("sales", 0) for p in products)
        avg_order_value = total_gmv / total_orders if total_orders > 0 else 0

        return {
            "gmv": round(total_gmv, 2),
            "orders": total_orders,
            "avg_order_value": round(avg_order_value, 2),
            "total_sales": total_orders,
            "unique_products": len(products),
            "gmv_change_pct": 0,
            "conversion_rate": round(
                total_orders / max(total_orders * 10, 1) * 100, 2
            ),
            "data_source": "estimated",
        }

    def _calc_advertising_metrics(self, date: str, prev_date: str) -> dict:
        """计算广告指标"""
        stats = self.ad_db.get_campaign_stats()
        total_impressions = stats.get("total_impression", 0)
        total_clicks = stats.get("total_click", 0)
        total_cost = stats.get("total_cost", 0)
        total_conversions = stats.get("total_conversion", 0)
        total_revenue = stats.get("total_revenue", 0)

        ctr = round(total_clicks / total_impressions * 100, 2) if total_impressions > 0 else 0
        cpc = round(total_cost / total_clicks, 2) if total_clicks > 0 else 0
        cvr = round(total_conversions / total_clicks * 100, 2) if total_clicks > 0 else 0
        roi = round(total_revenue / total_cost * 100, 2) if total_cost > 0 else 0

        return {
            "impressions": total_impressions,
            "clicks": total_clicks,
            "spend": round(total_cost, 2),
            "conversions": total_conversions,
            "revenue": round(total_revenue, 2),
            "ctr": ctr,
            "cpc": cpc,
            "cvr": cvr,
            "roi": roi,
            "campaign_count": stats.get("campaign_count", 0),
        }

    def _calc_user_metrics(self) -> dict:
        """计算用户指标 - 优先使用真实评论数据，否则从商品评分数据推断"""
        reviews = self.mcp_db.get_reviews_by_product(limit=500)
        total_reviews = len(reviews)

        if total_reviews > 0:
            # 有真实评论数据
            positive_reviews = [r for r in reviews if r.get("sentiment") == "positive"]
            positive_rate = round(len(positive_reviews) / total_reviews * 100, 2)
        else:
            # 没有评论数据，从商品评分推断
            products = self.mcp_db.search_products(limit=500)
            total_reviews = sum(p.get("review_count", 0) for p in products)
            
            if products:
                # 计算平均评分
                ratings = [p.get("rating", 0) for p in products if p.get("rating", 0) > 0]
                if ratings:
                    avg_rating = sum(ratings) / len(ratings)
                    # 将评分(0-5)转换为好评率(0-100)
                    positive_rate = round(avg_rating / 5 * 100, 2)
                else:
                    positive_rate = 50.0  # 默认值
            else:
                positive_rate = 50.0  # 默认值

        return {
            "total_reviews": total_reviews,
            "positive_rate": positive_rate,
            "new_users_estimate": int(total_reviews * 0.3),
            "active_users_estimate": int(total_reviews * 0.7),
            "user_satisfaction": positive_rate,
        }

    def _calc_content_metrics(self, date: str, prev_date: str) -> dict:
        """计算内容指标"""
        return {
            "exposure": 0,
            "engagement": 0,
            "conversion": 0,
            "content_score": 0,
        }

    def _calc_overall_health(
        self,
        sales: dict,
        advertising: dict,
        user: dict,
    ) -> dict:
        """计算整体健康度"""
        scores = []

        gmv_change = sales.get("gmv_change_pct", 0)
        scores.append(max(0, min(100, 50 + gmv_change * 2)))

        roi = advertising.get("roi", 0)
        scores.append(max(0, min(100, roi * 10)))

        ctr = advertising.get("ctr", 0)
        scores.append(max(0, min(100, ctr * 10)))

        positive_rate = user.get("positive_rate", 50)
        scores.append(positive_rate)

        overall_score = round(sum(scores) / len(scores), 1) if scores else 50

        if overall_score >= 80:
            status = "excellent"
        elif overall_score >= 60:
            status = "good"
        elif overall_score >= 40:
            status = "warning"
        else:
            status = "critical"

        return {
            "score": overall_score,
            "status": status,
            "dimension_scores": {
                "sales": scores[0],
                "advertising_roi": scores[1],
                "advertising_ctr": scores[2],
                "user_satisfaction": scores[3],
            },
        }

    def snapshot_current_metrics(self) -> int:
        """将当前指标保存为快照"""
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        count = 0

        sales = self._calc_sales_metrics(today, yesterday)
        for name in ["gmv", "orders", "avg_order_value", "conversion_rate"]:
            if name in sales:
                prev_snapshot = self.dashboard_db.get_metric_snapshots(
                    metric_type="sales", metric_name=name, days=1
                )
                prev_value = prev_snapshot[0]["metric_value"] if prev_snapshot else 0
                self.dashboard_db.add_metric_snapshot(
                    snapshot_date=today,
                    metric_type="sales",
                    metric_name=name,
                    metric_value=sales[name],
                    previous_value=prev_value,
                )
                count += 1

        ad = self._calc_advertising_metrics(today, yesterday)
        for name in ["ctr", "cvr", "roi", "spend"]:
            if name in ad:
                prev_snapshot = self.dashboard_db.get_metric_snapshots(
                    metric_type="advertising", metric_name=name, days=1
                )
                prev_value = prev_snapshot[0]["metric_value"] if prev_snapshot else 0
                self.dashboard_db.add_metric_snapshot(
                    snapshot_date=today,
                    metric_type="advertising",
                    metric_name=name,
                    metric_value=ad[name],
                    previous_value=prev_value,
                )
                count += 1

        logger.info(f"[MetricsService] 保存 {count} 个指标快照")
        return count