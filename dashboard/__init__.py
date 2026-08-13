"""
Dashboard 服务层
提供经营指标计算、AI洞察、日报生成、异常监控等核心服务
"""

from dashboard.metrics_service import MetricsService
from dashboard.insight_service import InsightService
from dashboard.report_service import ReportService
from dashboard.alert_service import AlertService

metrics_service = MetricsService()
insight_service = InsightService()
report_service = ReportService()
alert_service = AlertService()

__all__ = [
    "MetricsService",
    "InsightService",
    "ReportService",
    "AlertService",
    "metrics_service",
    "insight_service",
    "report_service",
    "alert_service",
]