"""
Alert Service - 异常监控服务

职责：
1. 基于告警规则自动检查指标异常
2. 支持多种条件：下降百分比、低于阈值、高于阈值
3. 触发告警事件并记录
4. 告警事件管理（查看、处理、解决）
5. 规则配置管理
"""

from datetime import datetime, timedelta
from typing import Optional

from app.logger import logger
from dashboard.metrics_service import MetricsService
from database.dashboard_models import DashboardDatabase


class AlertService:
    """异常监控服务"""

    def __init__(self):
        self.metrics_service = MetricsService()
        self.dashboard_db = DashboardDatabase()
        self._init_default_rules()

    def _init_default_rules(self):
        """初始化默认告警规则"""
        try:
            self.dashboard_db.init_default_alert_rules()
        except Exception as e:
            logger.warning(f"[AlertService] 初始化告警规则失败: {e}")

    def check_all_alerts(self) -> list[dict]:
        """执行全量告警检查"""
        triggered_alerts = []

        try:
            rules = self.dashboard_db.get_alert_rules(enabled_only=True)
            metrics = self.metrics_service.get_overview_metrics()

            for rule in rules:
                alert = self._check_rule(rule, metrics)
                if alert:
                    event_id = self.dashboard_db.add_alert_event(
                        rule_id=rule["id"],
                        alert_level=alert["level"],
                        metric_type=rule["metric_type"],
                        metric_value=alert["metric_value"],
                        threshold=rule["threshold"],
                        message=alert["message"],
                    )
                    alert["event_id"] = event_id
                    alert["rule_name"] = rule["rule_name"]
                    triggered_alerts.append(alert)

            if triggered_alerts:
                logger.warning(
                    f"[AlertService] 触发 {len(triggered_alerts)} 条告警"
                )

        except Exception as e:
            logger.error(f"[AlertService] 告警检查失败: {e}")

        return triggered_alerts

    def _check_rule(self, rule: dict, metrics: dict) -> Optional[dict]:
        """检查单条规则"""
        metric_type = rule.get("metric_type", "")
        condition = rule.get("condition", "")
        threshold = rule.get("threshold", 0)

        metric_value = self._get_metric_value(metrics, metric_type, rule.get("rule_name", ""))
        if metric_value is None:
            return None

        triggered = False
        message = ""

        if condition == "decrease_pct":
            if metric_value <= threshold:
                triggered = True
                message = f"{rule['rule_name']}: 指标变化 {metric_value:+.1f}%，超过阈值 {threshold}%"
        elif condition == "less_than":
            if metric_value < threshold:
                triggered = True
                message = f"{rule['rule_name']}: 指标值 {metric_value:.2f}，低于阈值 {threshold}"
        elif condition == "greater_than":
            if metric_value > threshold:
                triggered = True
                message = f"{rule['rule_name']}: 指标值 {metric_value:.2f}，超过阈值 {threshold}"
        elif condition == "equals":
            if metric_value == threshold:
                triggered = True
                message = f"{rule['rule_name']}: 指标值 {metric_value} 等于阈值 {threshold}"

        if not triggered:
            return None

        return {
            "rule_id": rule["id"],
            "level": rule["level"],
            "metric_type": metric_type,
            "metric_value": metric_value,
            "threshold": threshold,
            "message": message,
        }

    def _get_metric_value(
        self, metrics: dict, metric_type: str, rule_name: str
    ) -> Optional[float]:
        """获取指标值"""
        try:
            if metric_type == "sales":
                sales = metrics.get("sales", {})
                if "GMV" in rule_name:
                    if "变化" in rule_name or "下降" in rule_name:
                        return sales.get("gmv_change_pct", 0)
                    return sales.get("gmv", 0)
                if "转化率" in rule_name:
                    return sales.get("conversion_rate", 0)
                if "客单价" in rule_name:
                    return sales.get("avg_order_value", 0)
                if "订单" in rule_name:
                    return float(sales.get("orders", 0))
                return sales.get("gmv_change_pct", 0)

            elif metric_type == "advertising":
                ad = metrics.get("advertising", {})
                if "ROI" in rule_name:
                    return ad.get("roi", 0)
                if "CTR" in rule_name:
                    return ad.get("ctr", 0)
                if "CVR" in rule_name:
                    return ad.get("cvr", 0)
                if "花费" in rule_name:
                    return ad.get("spend", 0)
                return ad.get("roi", 0)

            elif metric_type == "competitor":
                return 0

            elif metric_type == "user":
                user = metrics.get("user", {})
                if "好评" in rule_name or "满意度" in rule_name:
                    return user.get("positive_rate", 0)
                return 0

        except Exception:
            pass

        return None

    def get_alerts(
        self,
        unresolved_only: bool = True,
        alert_level: str = "",
        limit: int = 20,
    ) -> list[dict]:
        """获取告警列表"""
        return self.dashboard_db.get_alert_events(
            unresolved_only=unresolved_only,
            alert_level=alert_level,
            limit=limit,
        )

    def get_alert_rules(self) -> list[dict]:
        """获取告警规则"""
        return self.dashboard_db.get_alert_rules(enabled_only=False)

    def toggle_rule(self, rule_id: str, enabled: bool) -> bool:
        """启用/禁用规则"""
        return self.dashboard_db.update_alert_rule(rule_id, enabled)

    def resolve_alert(self, event_id: str) -> bool:
        """解决告警事件"""
        return self.dashboard_db.resolve_alert_event(event_id)

    def get_alert_summary(self) -> dict:
        """获取告警摘要"""
        alerts = self.get_alerts(unresolved_only=True, limit=200)

        by_level = {"critical": 0, "warning": 0, "medium": 0, "low": 0}
        for alert in alerts:
            level = alert.get("alert_level", "low")
            if level in by_level:
                by_level[level] += 1

        critical_count = by_level["critical"]
        warning_count = by_level["warning"]

        if critical_count > 0:
            status = "critical"
        elif warning_count > 0:
            status = "warning"
        else:
            status = "normal"

        return {
            "total_unresolved": len(alerts),
            "by_level": by_level,
            "status": status,
            "latest_alert": alerts[0] if alerts else None,
        }