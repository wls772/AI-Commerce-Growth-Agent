"""
Insight Service - AI 洞察分析服务

职责：
1. 基于指标变化自动发现异常
2. 调用 Insight Agent 进行深度分析
3. 生成结构化洞察（Insight）
4. 关联历史数据和竞品数据
5. 输出 AI 建议和行动方案

洞察类型：
- sales_drop: 销售下降
- sales_rise: 销售上升（机会）
- ad_performance_decline: 广告效果下降
- competitor_threat: 竞品威胁
- user_satisfaction_drop: 用户满意度下降
- content_opportunity: 内容机会
- product_analysis: 商品分析（基于products.xlsx）
"""

from datetime import datetime, timedelta
from typing import Optional

from app.logger import logger
from dashboard.metrics_service import MetricsService
from database.dashboard_models import DashboardDatabase


class InsightService:
    """AI 洞察分析服务"""

    def __init__(self):
        self.metrics_service = MetricsService()
        self.dashboard_db = DashboardDatabase()

    def _check_user_data_available(self) -> bool:
        """检查是否有用户导入的评论数据（source=data_import）"""
        try:
            from mcp.database import MCPDatabase
            mcp_db = MCPDatabase()
            conn = mcp_db._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as cnt FROM reviews WHERE source = 'data_import'")
            row = cursor.fetchone()
            conn.close()
            return row['cnt'] > 0 if row else False
        except Exception:
            return False

    def _check_product_data_available(self) -> bool:
        """检查是否有用户导入的商品数据（source=data_import）"""
        try:
            from mcp.database import MCPDatabase
            mcp_db = MCPDatabase()
            conn = mcp_db._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as cnt FROM products WHERE source = 'data_import'")
            row = cursor.fetchone()
            conn.close()
            return row['cnt'] > 0 if row else False
        except Exception:
            return False

    def get_insights(
        self,
        level: str = "",
        insight_type: str = "",
        limit: int = 20,
    ) -> list[dict]:
        """获取 AI 洞察列表（基于告警事件 + 实时分析结果）"""
        insights = []

        has_user_data = self._check_user_data_available()
        has_product_data = self._check_product_data_available()

        # 1. 获取历史告警事件，但只保留可靠的（LLM分析和Agent执行类型）
        alerts = self.dashboard_db.get_alert_events(limit=100)
        for alert in alerts:
            metric_type = alert.get("metric_type", "")
            
            # 只保留 LLM 分析和 Agent 执行类型的告警（这些是系统真实产生的）
            if metric_type not in ("llm_analysis", "agent_execution"):
                continue
            
            insight = self._alert_to_insight(alert)
            if level and insight.get("level") != level:
                continue
            if insight_type and insight.get("type") != insight_type:
                continue
            insights.append(insight)

        # 2. 实时生成基于当前数据的洞察
        try:
            real_insights = self.analyze_and_generate()
            insights.extend(real_insights)
        except Exception as e:
            logger.warning(f"[InsightService] 实时分析失败: {e}")

        # 3. 如果有商品数据，添加基于商品的分析洞察
        if has_product_data:
            product_insights = self._generate_product_insights()
            insights.extend(product_insights)

        # 4. 去重（相同类型和标题的洞察只保留一个）
        seen = set()
        unique_insights = []
        for ins in insights:
            key = (ins.get("type", ""), ins.get("title", ""))
            if key not in seen:
                seen.add(key)
                unique_insights.append(ins)

        # 5. 排序
        unique_insights.sort(
            key=lambda x: {"critical": 0, "high": 1, "medium": 2, "low": 3, "opportunity": 4, "warning": 5}.get(
                x.get("level", "low"), 4
            )
        )

        return unique_insights[:limit]

    def analyze_and_generate(self) -> list[dict]:
        """执行一次完整的洞察分析"""
        insights = []
        
        has_user_data = self._check_user_data_available()
        has_product_data = self._check_product_data_available()

        try:
            new_insights = self._detect_sales_anomalies()
            insights.extend(new_insights)

            new_insights = self._detect_advertising_anomalies()
            insights.extend(new_insights)

            new_insights = self._detect_competitor_changes()
            insights.extend(new_insights)

            # 只有当有真实评论数据时才分析用户异常
            if has_user_data:
                new_insights = self._detect_user_anomalies()
                insights.extend(new_insights)

            # 如果有商品数据，生成商品分析洞察
            if has_product_data:
                new_insights = self._generate_product_insights()
                insights.extend(new_insights)

            for insight in insights:
                if insight.get("suggestion"):
                    self.dashboard_db.add_strategy_task(
                        title=insight.get("suggestion", ""),
                        description=insight.get("reason", ""),
                        priority=insight.get("level", "medium"),
                        agent_name="insight_agent",
                        source_insight=insight.get("type", ""),
                        action_steps=[insight.get("suggestion", "")],
                    )

            logger.info(f"[InsightService] 生成 {len(insights)} 条洞察 (用户数据:{has_user_data}, 商品数据:{has_product_data})")
        except Exception as e:
            logger.error(f"[InsightService] 分析失败: {e}")

        return insights

    def _detect_sales_anomalies(self) -> list[dict]:
        """检测销售异常"""
        insights = []
        metrics = self.metrics_service.get_overview_metrics()
        sales = metrics.get("sales", {})

        gmv_change = sales.get("gmv_change_pct", 0)

        if gmv_change <= -30:
            insights.append({
                "type": "sales_drop",
                "level": "critical",
                "title": "GMV 严重下滑",
                "reason": f"GMV 日环比下降 {abs(gmv_change):.1f}%，远超过安全线",
                "suggestion": "立即排查：1) 库存是否充足 2) 广告投放是否正常 3) 竞品是否有大促",
                "metric_value": gmv_change,
                "threshold": -30,
            })
        elif gmv_change <= -15:
            insights.append({
                "type": "sales_drop",
                "level": "warning",
                "title": "GMV 明显下降",
                "reason": f"GMV 日环比下降 {abs(gmv_change):.1f}%",
                "suggestion": "建议检查广告素材表现和商品排名变化",
                "metric_value": gmv_change,
                "threshold": -15,
            })
        elif gmv_change >= 20:
            insights.append({
                "type": "sales_rise",
                "level": "opportunity",
                "title": "GMV 显著增长",
                "reason": f"GMV 日环比增长 {gmv_change:.1f}%",
                "suggestion": "分析增长原因，考虑加大优质库存采购",
                "metric_value": gmv_change,
                "threshold": 20,
            })

        return insights

    def _detect_advertising_anomalies(self) -> list[dict]:
        """检测广告异常"""
        insights = []
        metrics = self.metrics_service.get_overview_metrics()
        ad = metrics.get("advertising", {})

        roi = ad.get("roi", 0)
        ctr = ad.get("ctr", 0)
        cvr = ad.get("cvr", 0)

        if roi < 0.5:
            insights.append({
                "type": "ad_roi_critical",
                "level": "critical",
                "title": "ROI 严重亏损",
                "reason": f"当前 ROI 仅 {roi:.1f}%，广告投入严重亏损",
                "suggestion": "立即暂停低效广告活动，重构投放策略",
                "metric_value": roi,
                "threshold": 0.5,
            })
        elif roi < 1.0:
            insights.append({
                "type": "ad_roi_low",
                "level": "warning",
                "title": "ROI 低于盈亏线",
                "reason": f"当前 ROI 为 {roi:.1f}%，低于 100% 盈亏平衡线",
                "suggestion": "优化广告素材和人群定向，提升转化效率",
                "metric_value": roi,
                "threshold": 1.0,
            })

        if ctr < 1.0 and ad.get("impressions", 0) > 1000:
            insights.append({
                "type": "ad_ctr_low",
                "level": "warning",
                "title": "CTR 点击率偏低",
                "reason": f"CTR 仅 {ctr:.2f}%，低于行业 2-5% 平均水平",
                "suggestion": "优化主图和标题文案，进行 A/B 测试",
                "metric_value": ctr,
                "threshold": 2.0,
            })

        return insights

    def _detect_competitor_changes(self) -> list[dict]:
        """检测竞品变化"""
        insights = []

        try:
            from mcp.database import MCPDatabase
            mcp_db = MCPDatabase()
            competitors = mcp_db.get_competitors(limit=10)

            for comp in competitors:
                change = comp.get("change_percent", 0)
                if change <= -10:
                    insights.append({
                        "type": "competitor_price_drop",
                        "level": "warning",
                        "title": f"竞品 {comp.get('brand', '')} 降价",
                        "reason": f"{comp.get('product_name', '')} 价格下降 {abs(change):.1f}%",
                        "suggestion": "评估是否需要跟进降价或强化差异化卖点",
                        "metric_value": change,
                        "threshold": -10,
                    })
        except Exception as e:
            logger.warning(f"[InsightService] 竞品分析异常: {e}")

        return insights

    def _detect_user_anomalies(self) -> list[dict]:
        """检测用户异常"""
        insights = []
        
        # 只有当有真实评论数据时才分析用户满意度
        if not self._check_user_data_available():
            return insights
            
        metrics = self.metrics_service.get_overview_metrics()
        user = metrics.get("user", {})

        positive_rate = user.get("positive_rate", 50)
        if positive_rate < 60:
            insights.append({
                "type": "user_satisfaction_drop",
                "level": "warning",
                "title": "用户好评率偏低",
                "reason": f"好评率仅 {positive_rate:.1f}%，低于 70% 警戒线",
                "suggestion": "收集差评原因，优化产品和服务体验",
                "metric_value": positive_rate,
                "threshold": 60,
            })

        return insights

    def _generate_product_insights(self) -> list[dict]:
        """基于商品数据生成真实洞察"""
        insights = []
        
        try:
            from mcp.database import MCPDatabase
            mcp_db = MCPDatabase()
            products = mcp_db.search_products(limit=500)
            
            if not products:
                return insights
            
            total_products = len(products)
            
            # 1. 销量分析：找出滞销品和热销品
            sorted_by_sales = sorted(products, key=lambda p: p.get("sales", 0), reverse=True)
            if sorted_by_sales:
                top_product = sorted_by_sales[0]
                top_sales = top_product.get("sales", 0)
                insights.append({
                    "type": "product_bestseller",
                    "level": "opportunity",
                    "title": f"热销商品：{top_product.get('name', '未知')}",
                    "reason": f"销量 {top_sales:,} 件，为当前热销品",
                    "suggestion": f"建议加大 {top_product.get('category', '')} 品类库存，关注 {top_product.get('brand', '')} 品牌动",
                    "metric_value": top_sales,
                    "threshold": 0,
                    "source": "product_data",
                })
                
                # 滞销品（销量为0或很低）
                low_sales_threshold = max(1, top_sales * 0.01)  # 销量低于热销品1%的视为滞销
                slow_products = [p for p in products if p.get("sales", 0) < low_sales_threshold]
                if slow_products and len(slow_products) > 0:
                    slow_names = [p.get("name", "未知")[:10] for p in slow_products[:3]]
                    insights.append({
                        "type": "product_slow_moving",
                        "level": "warning",
                        "title": f"{len(slow_products)} 款商品销量偏低",
                        "reason": f"滞销商品：{', '.join(slow_names)}...",
                        "suggestion": "考虑促销清仓或下架处理",
                        "metric_value": len(slow_products),
                        "threshold": 0,
                        "source": "product_data",
                    })
            
            # 2. 评分分析：找出低评分商品
            low_rated = [p for p in products if p.get("rating", 0) > 0 and p.get("rating", 0) < 3.5]
            if low_rated:
                insights.append({
                    "type": "product_low_rating",
                    "level": "warning",
                    "title": f"{len(low_rated)} 款商品评分偏低",
                    "reason": f"评分低于3.5分的商品需要关注用户反馈",
                    "suggestion": "检查低评分商品的评论反馈，针对性改进产品或服务",
                    "metric_value": len(low_rated),
                    "threshold": 0,
                    "source": "product_data",
                })
            
            # 3. 价格带分析
            prices = [p.get("price", 0) for p in products if p.get("price", 0) > 0]
            if prices:
                avg_price = sum(prices) / len(prices)
                max_price = max(prices)
                min_price = min(prices)
                
                # 高价值商品
                high_value = [p for p in products if p.get("price", 0) > avg_price * 2 and p.get("sales", 0) > 0]
                if high_value:
                    insights.append({
                        "type": "product_high_value",
                        "level": "opportunity",
                        "title": f"{len(high_value)} 款高价值商品表现良好",
                        "reason": f"均价 {avg_price:.0f} 元，高价位商品（>{avg_price*2:.0f}元）销量稳定",
                        "suggestion": "考虑拓展高端产品线，提供更多高价值选项",
                        "metric_value": len(high_value),
                        "threshold": 0,
                        "source": "product_data",
                    })
            
            # 4. 品类分析
            categories = {}
            for p in products:
                cat = p.get("category", "未知")
                if cat not in categories:
                    categories[cat] = {"count": 0, "total_sales": 0, "total_gmv": 0}
                categories[cat]["count"] += 1
                categories[cat]["total_sales"] += p.get("sales", 0)
                categories[cat]["total_gmv"] += p.get("sales", 0) * p.get("price", 0)
            
            if categories:
                best_cat = max(categories.items(), key=lambda x: x[1]["total_gmv"])
                insights.append({
                    "type": "product_category_insight",
                    "level": "opportunity",
                    "title": f"{best_cat[0]} 品类贡献最高",
                    "reason": f"{best_cat[0]}: {best_cat[1]['count']}款商品, GMV {best_cat[1]['total_gmv']:,.0f}元",
                    "suggestion": f"重点发展 {best_cat[0]} 品类，丰富产品矩阵",
                    "metric_value": best_cat[1]["total_gmv"],
                    "threshold": 0,
                    "source": "product_data",
                })
            
            # 5. 品牌分析
            brands = {}
            for p in products:
                brand = p.get("brand", "未知")
                if brand not in brands:
                    brands[brand] = {"count": 0, "total_sales": 0}
                brands[brand]["count"] += 1
                brands[brand]["total_sales"] += p.get("sales", 0)
            
            if brands:
                best_brand = max(brands.items(), key=lambda x: x[1]["total_sales"])
                insights.append({
                    "type": "product_brand_insight",
                    "level": "opportunity",
                    "title": f"{best_brand[0]} 品牌销量领先",
                    "reason": f"{best_brand[0]}: {best_brand[1]['count']}款商品, 销量 {best_brand[1]['total_sales']:,}件",
                    "suggestion": f"深化与 {best_brand[0]} 品牌合作，争取更多独家代理权",
                    "metric_value": best_brand[1]["total_sales"],
                    "threshold": 0,
                    "source": "product_data",
                })
            
            logger.info(f"[InsightService] 商品分析生成 {len(insights)} 条洞察")
            
        except Exception as e:
            logger.warning(f"[InsightService] 商品分析失败: {e}")
        
        return insights

    def _alert_to_insight(self, alert: dict) -> dict:
        """将告警事件转换为洞察格式"""
        level = alert.get("alert_level", "warning")
        level_map = {
            "critical": "critical",
            "high": "high",
            "warning": "warning",
            "medium": "medium",
            "low": "low",
        }

        metric_type = alert.get("metric_type", "unknown")
        message = alert.get("message", "告警触发")

        # LLM 类型告警：使用 message 作为标题，避免显示"指标值超过阈值"
        if metric_type in ("llm_analysis", "agent_execution"):
            return {
                "id": alert.get("id", ""),
                "type": metric_type,
                "level": level_map.get(level, "medium"),
                "title": message,
                "reason": message,
                "suggestion": self._get_suggestion_for_alert(alert),
                "metric_value": alert.get("metric_value", 0),
                "threshold": alert.get("threshold", 0),
                "source": "llm" if metric_type == "llm_analysis" else "agent",
                "created_time": alert.get("created_time", ""),
                "resolved": alert.get("resolved", False),
            }

        return {
            "id": alert.get("id", ""),
            "type": metric_type,
            "level": level_map.get(level, "medium"),
            "title": message,
            "reason": f"指标值 {alert.get('metric_value', 0)} 超过阈值 {alert.get('threshold', 0)}",
            "suggestion": self._get_suggestion_for_alert(alert),
            "metric_value": alert.get("metric_value", 0),
            "threshold": alert.get("threshold", 0),
            "source": "alert",
            "created_time": alert.get("created_time", ""),
            "resolved": alert.get("resolved", False),
        }

    def _get_suggestion_for_alert(self, alert: dict) -> str:
        """根据告警类型生成建议"""
        metric_type = alert.get("metric_type", "")
        suggestions = {
            "sales": "检查销售数据，分析热销品和滞销品，调整库存策略",
            "advertising": "审查广告活动表现，暂停低效投放，优化素材",
            "competitor": "监控竞品动态，评估市场定位和差异化策略",
            "user": "分析用户反馈，优化产品体验和客户服务",
            "llm_analysis": "查看完整 AI 分析报告获取详细优化建议",
            "agent_execution": "查看 Agent 执行日志获取详细分析过程",
        }
        return suggestions.get(metric_type, "请关注相关指标变化")

    def get_insight_by_id(self, insight_id: str) -> Optional[dict]:
        """获取单条洞察详情"""
        insights = self.get_insights(limit=100)
        for insight in insights:
            if insight.get("id") == insight_id:
                return insight
        return None