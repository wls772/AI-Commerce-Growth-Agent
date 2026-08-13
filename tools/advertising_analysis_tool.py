"""
Advertising Analysis Tool - 广告指标分析工具

功能：计算和分析广告核心指标
指标：CTR、CPC、CVR、CPA、ROI、健康度分析

设计模式：
1. 多指标计算：全链路指标体系
2. 健康度诊断：基于阈值的异常检测
3. 归因分析：识别问题环节
"""

from typing import Optional
from pydantic import BaseModel, Field

from database.advertising_models import ad_db
from app.logger import logger


# ==================== 数据模型 ====================

class AdMetrics(BaseModel):
    """广告核心指标"""
    impression: int = 0          # 曝光数
    click: int = 0               # 点击数
    conversion: int = 0          # 转化数
    cost: float = 0.0            # 花费
    revenue: float = 0.0         # 收入
    ctr: float = 0.0             # 点击率 (%)
    cpc: float = 0.0             # 点击均价
    cvr: float = 0.0             # 转化率 (%)
    cpa: float = 0.0             # 转化成本
    roi: float = 0.0             # 投资回报率 (%)
    avg_order_value: float = 0.0  # 客单价


class HealthStatus(BaseModel):
    """健康度状态"""
    status: str = "normal"       # excellent / normal / warning / critical
    score: float = 100.0         # 健康度评分 (0-100)
    problems: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)


class CampaignAnalysis(BaseModel):
    """活动分析结果"""
    campaign_id: int = 0
    campaign_name: str = ""
    platform: str = ""
    date: str = ""
    metrics: AdMetrics = AdMetrics()
    health: HealthStatus = HealthStatus()
    recommendations: list[str] = Field(default_factory=list)


class AdvertisingAnalysisTool:
    """
    广告指标分析工具
    
    功能：
    1. 计算核心广告指标
    2. 诊断广告健康度
    3. 识别问题活动
    4. 提供优化建议
    """

    # 行业基准阈值（可配置）
    INDUSTRY_BENCHMARKS = {
        "淘宝": {
            "ctr_good": 0.05,      # CTR > 5% 优秀
            "ctr_warning": 0.02,   # CTR 2-5% 正常
            "cvr_good": 0.05,      # CVR > 5% 优秀
            "cvr_warning": 0.02,   # CVR 2-5% 正常
            "roi_good": 3.0,       # ROI > 300% 优秀
            "roi_warning": 1.5,    # ROI 150-300% 正常
            "cpc_max": 5.0,        # CPC > 5元 异常
            "cpa_max": 50.0,       # CPA > 50元 异常
        },
        "天猫": {
            "ctr_good": 0.04,
            "ctr_warning": 0.015,
            "cvr_good": 0.04,
            "cvr_warning": 0.015,
            "roi_good": 2.5,
            "roi_warning": 1.2,
            "cpc_max": 6.0,
            "cpa_max": 60.0,
        },
        "抖音": {
            "ctr_good": 0.06,
            "ctr_warning": 0.025,
            "cvr_good": 0.03,
            "cvr_warning": 0.01,
            "roi_good": 3.5,
            "roi_warning": 1.8,
            "cpc_max": 4.0,
            "cpa_max": 45.0,
        },
        "小红书": {
            "ctr_good": 0.04,
            "ctr_warning": 0.015,
            "cvr_good": 0.03,
            "cvr_warning": 0.01,
            "roi_good": 2.0,
            "roi_warning": 1.0,
            "cpc_max": 4.5,
            "cpa_max": 55.0,
        },
    }

    def __init__(self):
        self.db = ad_db
        logger.info("[AdAnalysisTool] 广告指标分析工具初始化完成")

    # ==================== 指标计算 ====================

    def calculate_metrics(
        self,
        impression: int,
        click: int,
        conversion: int,
        cost: float,
        revenue: float,
    ) -> AdMetrics:
        """
        计算广告核心指标
        
        Args:
            impression: 曝光数
            click: 点击数
            conversion: 转化数
            cost: 花费
            revenue: 收入
            
        Returns:
            AdMetrics 指标对象
        """
        # CTR = 点击 / 曝光
        ctr = click / impression if impression > 0 else 0

        # CPC = 花费 / 点击
        cpc = cost / click if click > 0 else 0

        # CVR = 转化 / 点击
        cvr = conversion / click if click > 0 else 0

        # CPA = 花费 / 转化
        cpa = cost / conversion if conversion > 0 else 0

        # ROI = 收入 / 花费
        roi = revenue / cost if cost > 0 else 0

        # 客单价 = 收入 / 转化
        avg_order_value = revenue / conversion if conversion > 0 else 0

        return AdMetrics(
            impression=impression,
            click=click,
            conversion=conversion,
            cost=cost,
            revenue=revenue,
            ctr=round(ctr * 100, 4),  # 转为百分比
            cpc=round(cpc, 2),
            cvr=round(cvr * 100, 4),
            cpa=round(cpa, 2),
            roi=round(roi * 100, 2),
            avg_order_value=round(avg_order_value, 2),
        )

    # ==================== 健康度诊断 ====================

    def diagnose_health(
        self,
        metrics: AdMetrics,
        platform: str = "淘宝",
    ) -> HealthStatus:
        """
        诊断广告健康度
        
        Args:
            metrics: 广告指标
            platform: 投放平台
            
        Returns:
            HealthStatus 健康状态
        """
        benchmarks = self.INDUSTRY_BENCHMARKS.get(
            platform, self.INDUSTRY_BENCHMARKS["淘宝"]
        )

        problems = []
        highlights = []
        score = 100.0

        # 1. CTR 评估
        ctr_ratio = metrics.ctr / 100  # 转回小数
        if ctr_ratio >= benchmarks["ctr_good"]:
            highlights.append(f"点击率优秀({metrics.ctr:.2f}%)")
            score += 0  # 保持
        elif ctr_ratio >= benchmarks["ctr_warning"]:
            score -= 5
        else:
            problems.append(f"点击率低({metrics.ctr:.2f}%)，低于行业基准")
            score -= 15

        # 2. CVR 评估
        cvr_ratio = metrics.cvr / 100
        if cvr_ratio >= benchmarks["cvr_good"]:
            highlights.append(f"转化率优秀({metrics.cvr:.2f}%)")
            score += 0
        elif cvr_ratio >= benchmarks["cvr_warning"]:
            score -= 5
        else:
            problems.append(f"转化率低({metrics.cvr:.2f}%)，需优化落地页或产品竞争力")
            score -= 15

        # 3. ROI 评估
        roi_ratio = metrics.roi / 100
        if roi_ratio >= benchmarks["roi_good"]:
            highlights.append(f"ROI优秀({metrics.roi:.1f}%)")
            score += 5
        elif roi_ratio >= benchmarks["roi_warning"]:
            score -= 5
        elif roi_ratio > 0:
            problems.append(f"ROI偏低({metrics.roi:.1f}%)，需优化投放策略")
            score -= 10
        else:
            problems.append("ROI为负，广告处于亏损状态")
            score -= 25

        # 4. CPC 评估
        if metrics.cpc > 0 and metrics.cpc > benchmarks["cpc_max"]:
            problems.append(f"点击成本高({metrics.cpc:.2f}元)，超过行业均值")
            score -= 10

        # 5. CPA 评估
        if metrics.cpa > 0 and metrics.cpa > benchmarks["cpa_max"]:
            problems.append(f"转化成本高({metrics.cpa:.2f}元)，获取用户成本过高")
            score -= 10

        # 6. 收入评估
        if metrics.revenue > 0 and metrics.cost > 0:
            profit = metrics.revenue - metrics.cost
            if profit > 0:
                highlights.append(f"盈利{profit:,.0f}元")
            else:
                problems.append(f"亏损{abs(profit):,.0f}元，需立即优化")
                score -= 15

        # 确定状态
        if score >= 90:
            status = "excellent"
        elif score >= 70:
            status = "normal"
        elif score >= 50:
            status = "warning"
        else:
            status = "critical"

        return HealthStatus(
            status=status,
            score=max(0, min(100, round(score, 1))),
            problems=problems,
            highlights=highlights,
        )

    # ==================== 活动分析 ====================

    def analyze_campaign(
        self,
        campaign_id: int,
    ) -> Optional[CampaignAnalysis]:
        """
        分析单个广告活动
        
        Args:
            campaign_id: 活动ID
            
        Returns:
            CampaignAnalysis 或 None
        """
        campaign = self.db.get_campaign(campaign_id)
        if not campaign:
            return None

        metrics = self.calculate_metrics(
            impression=campaign["impression"],
            click=campaign["click"],
            conversion=campaign["conversion"],
            cost=campaign["cost"],
            revenue=campaign["revenue"],
        )

        health = self.diagnose_health(metrics, campaign["platform"])

        recommendations = self._generate_recommendations(metrics, health, campaign["platform"])

        return CampaignAnalysis(
            campaign_id=campaign_id,
            campaign_name=campaign["campaign_name"],
            platform=campaign["platform"],
            date=campaign["date"],
            metrics=metrics,
            health=health,
            recommendations=recommendations,
        )

    def analyze_campaigns(
        self,
        platform: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        campaign_name: Optional[str] = None,
    ) -> list[CampaignAnalysis]:
        """
        批量分析广告活动
        
        Args:
            platform: 平台过滤
            start_date: 开始日期
            end_date: 结束日期
            campaign_name: 活动名称搜索
            
        Returns:
            活动分析列表
        """
        campaigns = self.db.query_campaigns(
            platform=platform,
            start_date=start_date,
            end_date=end_date,
            campaign_name=campaign_name,
        )

        results = []
        for campaign in campaigns:
            analysis = self.analyze_campaign(campaign["id"])
            if analysis:
                results.append(analysis)

        # 按健康度排序
        results.sort(key=lambda x: x.health.score, reverse=True)

        return results

    def get_problem_campaigns(
        self,
        platform: Optional[str] = None,
        limit: int = 10,
    ) -> list[CampaignAnalysis]:
        """
        获取问题活动列表
        
        Returns:
            健康度最低的活动列表
        """
        analyses = self.analyze_campaigns(platform=platform)
        # 筛选有问题的活动
        problem_campaigns = [
            a for a in analyses
            if a.health.status in ("warning", "critical")
        ]
        problem_campaigns.sort(key=lambda x: x.health.score)
        return problem_campaigns[:limit]

    def get_top_campaigns(
        self,
        platform: Optional[str] = None,
        limit: int = 10,
    ) -> list[CampaignAnalysis]:
        """
        获取优质活动列表
        
        Returns:
            健康度最高的活动列表
        """
        analyses = self.analyze_campaigns(platform=platform)
        top_campaigns = [
            a for a in analyses
            if a.health.status in ("excellent", "normal")
        ]
        top_campaigns.sort(key=lambda x: x.health.score, reverse=True)
        return top_campaigns[:limit]

    # ==================== 汇总分析 ====================

    def get_overall_analysis(
        self,
        platform: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> dict:
        """
        获取整体广告分析
        
        Returns:
            汇总分析数据
        """
        stats = self.db.get_campaign_stats(
            platform=platform,
            start_date=start_date,
            end_date=end_date,
        )

        if stats["total_impression"] == 0:
            return {
                "status": "no_data",
                "message": "暂无广告数据",
                "stats": stats,
            }

        # 计算整体指标
        overall_metrics = self.calculate_metrics(
            impression=stats["total_impression"],
            click=stats["total_click"],
            conversion=stats["total_conversion"],
            cost=stats["total_cost"],
            revenue=stats["total_revenue"],
        )

        # 健康度诊断
        health = self.diagnose_health(
            overall_metrics,
            platform or "淘宝",
        )

        # 活动分析
        campaign_analyses = self.analyze_campaigns(
            platform=platform,
            start_date=start_date,
            end_date=end_date,
        )

        # 分级统计
        status_counts = {"excellent": 0, "normal": 0, "warning": 0, "critical": 0}
        for analysis in campaign_analyses:
            status_counts[analysis.health.status] += 1

        return {
            "status": "ok",
            "stats": stats,
            "overall_metrics": overall_metrics.model_dump(),
            "health": health.model_dump(),
            "campaign_count": stats["campaign_count"],
            "status_distribution": status_counts,
            "top_campaigns": [
                {
                    "name": a.campaign_name,
                    "score": a.health.score,
                    "problems": a.health.problems,
                }
                for a in campaign_analyses[:3]
            ],
            "problem_campaigns": [
                {
                    "name": a.campaign_name,
                    "score": a.health.score,
                    "problems": a.health.problems,
                    "recommendations": a.recommendations,
                }
                for a in campaign_analyses
                if a.health.status in ("warning", "critical")
            ][:5],
        }

    # ==================== 私有方法 ====================

    def _generate_recommendations(
        self,
        metrics: AdMetrics,
        health: HealthStatus,
        platform: str,
    ) -> list[str]:
        """生成优化建议"""
        recommendations = []

        # CTR 问题
        if metrics.ctr < self.INDUSTRY_BENCHMARKS.get(platform, {}).get("ctr_warning", 0.02) * 100:
            recommendations.append("优化创意素材，测试不同图片/视频，提高点击率")
            recommendations.append("调整出价策略，建议使用智能出价")

        # CVR 问题
        if metrics.cvr < self.INDUSTRY_BENCHMARKS.get(platform, {}).get("cvr_warning", 0.02) * 100:
            recommendations.append("优化落地页，突出核心卖点和用户评价")
            recommendations.append("检查产品价格和促销力度是否有竞争力")

        # ROI 问题
        if metrics.roi < self.INDUSTRY_BENCHMARKS.get(platform, {}).get("roi_warning", 1.5) * 100:
            recommendations.append("降低出价或暂停亏损计划，集中预算在高ROI活动")
            recommendations.append("优化人群定向，排除低转化人群")

        # CPA 问题
        if metrics.cpa > self.INDUSTRY_BENCHMARKS.get(platform, {}).get("cpa_max", 50):
            recommendations.append("优化转化路径，减少流失环节")
            recommendations.append("尝试引入新流量渠道，降低获客成本")

        if not recommendations:
            recommendations.append("继续保持当前投放策略，定期监控数据变化")

        return recommendations


# 全局工具实例
ad_analysis_tool = AdvertisingAnalysisTool()
