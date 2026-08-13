"""
Report Service - 日报生成服务

职责：
1. 每日自动生成 AI 运营日报
2. 整合销售/广告/用户/竞品/洞察数据
3. 支持 Markdown 和 PDF 格式输出
4. 持久化到数据库
5. 提供历史日报查询
6. 支持 LLM 增强的智能报告生成
"""

from datetime import datetime, timedelta
from typing import Optional

from app.logger import logger
from dashboard.metrics_service import MetricsService
from dashboard.insight_service import InsightService
from database.dashboard_models import DashboardDatabase
from services.llm_service import llm_service


class ReportService:
    """日报生成服务"""

    def __init__(self):
        self.metrics_service = MetricsService()
        self.insight_service = InsightService()
        self.dashboard_db = DashboardDatabase()
        self.llm = llm_service

    def generate_daily_report(self, report_date: str = "") -> dict:
        """生成每日运营日报（支持 LLM 增强）"""
        if not report_date:
            report_date = datetime.now().strftime("%Y-%m-%d")

        overview = self.metrics_service.get_overview_metrics()
        insights = self.insight_service.analyze_and_generate()

        sales_data = overview.get("sales", {})
        ad_data = overview.get("advertising", {})
        user_data = overview.get("user", {})

        # 尝试使用 LLM 生成增强报告
        llm_analysis = None
        try:
            analysis_data = {
                "overview": overview,
                "insights": insights,
            }
            llm_result = self.llm.generate_report(analysis_data)
            if llm_result:
                llm_analysis = llm_result
                logger.info("[ReportService] LLM 增强报告生成成功")
        except Exception as e:
            logger.warning(f"[ReportService] LLM 报告生成失败，使用模板: {e}")

        md_content = self._build_markdown_report(
            report_date=report_date,
            overview=overview,
            insights=insights,
            llm_analysis=llm_analysis,
        )

        report_id = self.dashboard_db.save_daily_report(
            report_date=report_date,
            sales_data=sales_data,
            ad_data=ad_data,
            user_data=user_data,
            competitor_data={},
            insight_data=insights,
            content=md_content,
            content_type="markdown",
        )

        logger.info(f"[ReportService] 日报生成完成: {report_date}")

        return {
            "report_id": report_id,
            "report_date": report_date,
            "content": md_content,
            "content_type": "markdown",
            "metrics": {
                "sales": sales_data,
                "advertising": ad_data,
                "user": user_data,
            },
            "insights_count": len(insights),
            "llm_mode": self.llm.get_service_status().get("mode", "template"),
        }

    def get_daily_report(self, report_date: str = "") -> Optional[dict]:
        """获取指定日期日报"""
        return self.dashboard_db.get_daily_report(report_date)

    def _build_markdown_report(
        self,
        report_date: str,
        overview: dict,
        insights: list[dict],
        llm_analysis: Optional[dict] = None,
    ) -> str:
        """构建 Markdown 格式日报（可包含 LLM 增强分析）"""
        parts = []

        parts.append(f"# 🚀 AI 运营日报 - {report_date}")
        parts.append("")

        health = overview.get("overall_health", {})
        health_emoji = {
            "excellent": "🟢",
            "good": "🟢",
            "warning": "🟡",
            "critical": "🔴",
        }
        emoji = health_emoji.get(health.get("status", ""), "⚪")
        parts.append(f"## {emoji} 整体健康度: {health.get('score', 0)}/100 ({health.get('status', 'N/A')})")
        parts.append("")

        # LLM 智能摘要
        if llm_analysis and llm_analysis.get("summary"):
            parts.append("## 🤖 AI 智能摘要")
            parts.append("")
            parts.append(f"> {llm_analysis['summary']}")
            parts.append("")

        parts.append("## 📊 一、经营概览")
        parts.append("")

        sales = overview.get("sales", {})
        parts.append("### 销售指标")
        parts.append(f"- **GMV**: ¥{sales.get('gmv', 0):,.2f} ({sales.get('gmv_change_pct', 0):+.1f}%)")
        parts.append(f"- **订单量**: {sales.get('orders', 0):,}")
        parts.append(f"- **客单价**: ¥{sales.get('avg_order_value', 0):.2f}")
        parts.append(f"- **商品数**: {sales.get('unique_products', 0)}")
        parts.append("")

        ad = overview.get("advertising", {})
        parts.append("### 广告指标")
        parts.append(f"- **ROI**: {ad.get('roi', 0):.1f}%")
        parts.append(f"- **CTR**: {ad.get('ctr', 0):.2f}%")
        parts.append(f"- **CVR**: {ad.get('cvr', 0):.2f}%")
        parts.append(f"- **广告花费**: ¥{ad.get('spend', 0):,.2f}")
        parts.append(f"- **转化数**: {ad.get('conversions', 0):,}")
        parts.append("")

        user = overview.get("user", {})
        parts.append("### 用户指标")
        parts.append(f"- **好评率**: {user.get('positive_rate', 0):.1f}%")
        parts.append(f"- **评论数**: {user.get('total_reviews', 0)}")
        parts.append(f"- **满意度**: {user.get('user_satisfaction', 0):.1f}%")
        parts.append("")

        dim_scores = health.get("dimension_scores", {})
        if dim_scores:
            parts.append("### 维度得分")
            parts.append("")
            parts.append("| 维度 | 得分 |")
            parts.append("|------|------|")
            for dim, score in dim_scores.items():
                parts.append(f"| {dim} | {score} |")
            parts.append("")

        # LLM 深度分析
        if llm_analysis and llm_analysis.get("analysis"):
            parts.append("## 🧠 二、AI 深度分析")
            parts.append("")
            parts.append(llm_analysis["analysis"])
            parts.append("")

        if insights:
            parts.append("## 💡 三、AI 增长洞察")
            parts.append("")

            critical_insights = [i for i in insights if i.get("level") == "critical"]
            warning_insights = [i for i in insights if i.get("level") == "warning"]
            opportunity_insights = [i for i in insights if i.get("level") == "opportunity"]

            if critical_insights:
                parts.append("### 🔴 严重告警")
                parts.append("")
                for ins in critical_insights:
                    parts.append(f"- **{ins.get('title', '')}**: {ins.get('reason', '')}")
                    parts.append(f"  - 💡 {ins.get('suggestion', '')}")
                parts.append("")

            if warning_insights:
                parts.append("### 🟡 警告提醒")
                parts.append("")
                for ins in warning_insights:
                    parts.append(f"- **{ins.get('title', '')}**: {ins.get('reason', '')}")
                    parts.append(f"  - 💡 {ins.get('suggestion', '')}")
                parts.append("")

            if opportunity_insights:
                parts.append("### 🟢 增长机会")
                parts.append("")
                for ins in opportunity_insights:
                    parts.append(f"- **{ins.get('title', '')}**: {ins.get('reason', '')}")
                    parts.append(f"  - 💡 {ins.get('suggestion', '')}")
                parts.append("")
        else:
            parts.append("## 💡 三、AI 增长洞察")
            parts.append("")
            parts.append("暂无异常，业务运行正常。")
            parts.append("")

        # LLM 建议
        if llm_analysis and llm_analysis.get("recommendations"):
            parts.append("## 📋 四、AI 建议行动")
            parts.append("")
            parts.append(llm_analysis["recommendations"])
            parts.append("")
        else:
            parts.append("## 📋 四、AI 建议行动")
            parts.append("")
            parts.append("请查看 Dashboard 策略任务模块获取详细行动建议。")
            parts.append("")

        parts.append("---")
        llm_mode = llm_analysis.get("mode", "template") if llm_analysis else "template"
        parts.append(
            f"*本报告由 AI Commerce Growth Agent 自动生成于 "
            f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} "
            f"| 模式: {'真实LLM' if llm_mode == 'real_llm' else '智能模板'}*"
        )

        return "\n".join(parts)

    def _build_pdf_report(self, report_date: str, markdown_content: str) -> bytes:
        """将 Markdown 转换为 PDF（预留接口）"""
        return markdown_content.encode("utf-8")

    def get_report_as_markdown(self, report_date: str = "") -> str:
        """获取 Markdown 格式日报"""
        report = self.get_daily_report(report_date)
        if report:
            return report.get("content", "")
        return ""