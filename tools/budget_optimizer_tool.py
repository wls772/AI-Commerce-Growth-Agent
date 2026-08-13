"""
Budget Optimizer Tool - 预算优化工具

功能：分析预算分配，提供优化建议
策略：基于ROI、转化效率、健康度动态调整预算

设计模式：
1. ROI导向：高ROI活动增加预算，低ROI减少
2. 风险控制：设置预算调整上限，避免剧烈波动
3. 动态平衡：考虑整体预算约束
"""

from typing import Optional
from pydantic import BaseModel, Field

from tools.advertising_analysis_tool import ad_analysis_tool, CampaignAnalysis
from app.logger import logger


# ==================== 数据模型 ====================

class BudgetAdjustment(BaseModel):
    """预算调整建议"""
    campaign_id: int
    campaign_name: str
    current_budget: float = 0.0
    suggested_budget: float = 0.0
    change_amount: float = 0.0
    change_percent: float = 0.0
    action: str = "keep"  # increase / decrease / keep / stop
    reason: str = ""
    expected_impact: str = ""


class BudgetPlan(BaseModel):
    """预算优化方案"""
    total_current_budget: float = 0.0
    total_suggested_budget: float = 0.0
    total_change: float = 0.0
    total_change_percent: float = 0.0
    adjustments: list[BudgetAdjustment] = Field(default_factory=list)
    increase_count: int = 0
    decrease_count: int = 0
    stop_count: int = 0
    keep_count: int = 0
    summary: str = ""


class BudgetOptimizerTool:
    """
    预算优化工具
    
    功能：
    1. 分析各活动的ROI和健康度
    2. 生成预算调整建议
    3. 控制预算调整幅度
    4. 提供预算分配策略
    """

    # 预算调整规则
    ADJUSTMENT_RULES = {
        # 高ROI活动
        "high_roi": {
            "roi_threshold": 3.0,  # ROI > 300%
            "health_min": 70,       # 健康度 > 70
            "max_increase": 0.5,    # 最多增加50%
            "min_increase": 0.1,    # 最少增加10%
        },
        # 正常活动
        "normal": {
            "roi_min": 1.5,         # ROI > 150%
            "health_min": 50,
            "max_decrease": 0.1,    # 最多减少10%
        },
        # 低ROI活动
        "low_roi": {
            "roi_threshold": 1.0,   # ROI < 100%
            "stop_loss_threshold": 0.5,  # ROI < 50% 考虑暂停
            "max_decrease": 0.5,    # 最多减少50%
        },
    }

    def __init__(self):
        self.analyzer = ad_analysis_tool
        logger.info("[BudgetOptimizer] 预算优化工具初始化完成")

    # ==================== 核心方法 ====================

    def optimize_budget(
        self,
        platform: Optional[str] = None,
        total_budget: Optional[float] = None,
        max_adjustment_percent: float = 0.5,
    ) -> BudgetPlan:
        """
        优化预算分配
        
        Args:
            platform: 平台过滤
            total_budget: 总预算限制（可选）
            max_adjustment_percent: 单次最大调整比例
            
        Returns:
            BudgetPlan 预算优化方案
        """
        # 1. 获取活动分析
        campaign_analyses = self.analyzer.analyze_campaigns(platform=platform)

        if not campaign_analyses:
            return BudgetPlan(summary="暂无广告活动数据")

        # 2. 计算当前总预算
        total_current = self._calculate_total_budget(campaign_analyses)

        # 3. 生成调整建议
        adjustments = []
        total_increase = 0
        total_decrease = 0

        for analysis in campaign_analyses:
            adjustment = self._generate_adjustment(
                analysis,
                max_adjustment_percent,
            )
            adjustments.append(adjustment)

            if adjustment.action == "increase":
                total_increase += adjustment.change_amount
            elif adjustment.action == "decrease":
                total_decrease += abs(adjustment.change_amount)

        # 4. 预算约束检查
        if total_budget and (total_current + total_increase - total_decrease) > total_budget:
            # 超预算，按优先级调整
            adjustments = self._apply_budget_constraint(
                adjustments, total_budget, total_current
            )

        # 5. 汇总统计
        increase_count = sum(1 for a in adjustments if a.action == "increase")
        decrease_count = sum(1 for a in adjustments if a.action == "decrease")
        stop_count = sum(1 for a in adjustments if a.action == "stop")
        keep_count = sum(1 for a in adjustments if a.action == "keep")

        total_suggested = total_current + total_increase - total_decrease
        total_change_percent = (
            (total_suggested - total_current) / total_current * 100
            if total_current > 0
            else 0
        )

        # 6. 生成摘要
        summary = self._generate_summary(
            total_current, total_suggested, increase_count,
            decrease_count, stop_count, keep_count
        )

        return BudgetPlan(
            total_current_budget=round(total_current, 2),
            total_suggested_budget=round(total_suggested, 2),
            total_change=round(total_suggested - total_current, 2),
            total_change_percent=round(total_change_percent, 2),
            adjustments=adjustments,
            increase_count=increase_count,
            decrease_count=decrease_count,
            stop_count=stop_count,
            keep_count=keep_count,
            summary=summary,
        )

    def get_rebalance_plan(
        self,
        platform: Optional[str] = None,
        target_allocation: Optional[dict] = None,
    ) -> BudgetPlan:
        """
        获取预算再平衡方案
        
        Args:
            platform: 平台过滤
            target_allocation: 目标分配比例 {campaign_id: target_percent}
            
        Returns:
            BudgetPlan 再平衡方案
        """
        # 简化版：直接调用 optimize_budget
        return self.optimize_budget(platform=platform)

    # ==================== 私有方法 ====================

    def _calculate_total_budget(self, analyses: list[CampaignAnalysis]) -> float:
        """计算当前总预算"""
        total = 0
        for analysis in analyses:
            # 使用花费作为实际预算
            total += analysis.metrics.cost
        return total

    def _generate_adjustment(
        self,
        analysis: CampaignAnalysis,
        max_percent: float,
    ) -> BudgetAdjustment:
        """为单个活动生成调整建议"""
        roi = analysis.metrics.roi / 100  # 转为小数
        health_score = analysis.health.score
        current_spend = analysis.metrics.cost

        # 确定调整类型和幅度
        if roi >= self.ADJUSTMENT_RULES["high_roi"]["roi_threshold"] and health_score >= 70:
            # 高ROI + 健康 → 增加预算
            max_increase = min(max_percent, self.ADJUSTMENT_RULES["high_roi"]["max_increase"])
            min_increase = self.ADJUSTMENT_RULES["high_roi"]["min_increase"]

            # 根据ROI计算增加幅度
            roi_ratio = min(roi / 5, 1.0)  # ROI超过500%封顶
            increase_percent = min_increase + (max_increase - min_increase) * roi_ratio
            increase_amount = current_spend * increase_percent

            return BudgetAdjustment(
                campaign_id=analysis.campaign_id,
                campaign_name=analysis.campaign_name,
                current_budget=current_spend,
                suggested_budget=round(current_spend + increase_amount, 2),
                change_amount=round(increase_amount, 2),
                change_percent=round(increase_percent * 100, 1),
                action="increase",
                reason=f"ROI优秀({roi*100:.0f}%)，健康度{health_score:.0f}分，建议增加预算",
                expected_impact="预期带来更多转化和收入",
            )

        elif roi < self.ADJUSTMENT_RULES["low_roi"]["stop_loss_threshold"]:
            # 极低ROI → 建议暂停或大幅削减
            return BudgetAdjustment(
                campaign_id=analysis.campaign_id,
                campaign_name=analysis.campaign_name,
                current_budget=current_spend,
                suggested_budget=0,
                change_amount=-current_spend,
                change_percent=-100,
                action="stop",
                reason=f"ROI过低({roi*100:.0f}%)，处于严重亏损状态",
                expected_impact="停止亏损，释放预算用于高ROI活动",
            )

        elif roi < self.ADJUSTMENT_RULES["low_roi"]["roi_threshold"] or health_score < 50:
            # 低ROI 或 健康度差 → 减少预算
            max_decrease = min(max_percent, self.ADJUSTMENT_RULES["low_roi"]["max_decrease"])

            # 根据亏损程度计算减少幅度
            loss_ratio = max(0, 1 - roi)  # 亏损比例
            decrease_percent = max(0.1, loss_ratio * 0.5)  # 至少减少10%
            decrease_percent = min(decrease_percent, max_decrease)

            decrease_amount = current_spend * decrease_percent

            return BudgetAdjustment(
                campaign_id=analysis.campaign_id,
                campaign_name=analysis.campaign_name,
                current_budget=current_spend,
                suggested_budget=round(current_spend - decrease_amount, 2),
                change_amount=round(-decrease_amount, 2),
                change_percent=round(-decrease_percent * 100, 1),
                action="decrease",
                reason=f"ROI偏低({roi*100:.0f}%)，需控制投入",
                expected_impact="减少亏损，优化资源配置",
            )

        else:
            # 正常范围 → 保持或微调
            if health_score >= 80:
                # 健康度高但ROI一般 → 小幅增加试试
                return BudgetAdjustment(
                    campaign_id=analysis.campaign_id,
                    campaign_name=analysis.campaign_name,
                    current_budget=current_spend,
                    suggested_budget=round(current_spend * 1.1, 2),
                    change_amount=round(current_spend * 0.1, 2),
                    change_percent=10.0,
                    action="increase",
                    reason=f"健康度良好({health_score:.0f}分)，可适度增加预算测试",
                    expected_impact="测试更高预算下的转化效果",
                )
            else:
                # 保持现状
                return BudgetAdjustment(
                    campaign_id=analysis.campaign_id,
                    campaign_name=analysis.campaign_name,
                    current_budget=current_spend,
                    suggested_budget=current_spend,
                    change_amount=0,
                    change_percent=0,
                    action="keep",
                    reason=f"ROI正常({roi*100:.0f}%)，建议保持当前预算",
                    expected_impact="维持当前投放效果",
                )

    def _apply_budget_constraint(
        self,
        adjustments: list[BudgetAdjustment],
        max_budget: float,
        current_budget: float,
    ) -> list[BudgetAdjustment]:
        """应用预算约束"""
        total_suggested = sum(a.suggested_budget for a in adjustments)

        if total_suggested <= max_budget:
            return adjustments

        # 需要削减，按优先级排序
        # 优先级：stop > decrease > keep > increase
        priority_map = {"stop": 0, "decrease": 1, "keep": 2, "increase": 3}
        adjustments.sort(key=lambda x: priority_map.get(x.action, 5))

        # 按比例削减增加的预算
        excess = total_suggested - max_budget
        increase_items = [a for a in adjustments if a.action == "increase"]

        if increase_items:
            total_increase = sum(a.change_amount for a in increase_items)
            reduction_ratio = min(excess / total_increase, 0.8)  # 最多削减80%的增加量

            for item in increase_items:
                reduction = item.change_amount * reduction_ratio
                item.change_amount = round(item.change_amount - reduction, 2)
                item.change_percent = round(item.change_percent * (1 - reduction_ratio), 1)
                item.suggested_budget = round(item.current_budget + item.change_amount, 2)

        return adjustments

    def _generate_summary(
        self,
        current: float,
        suggested: float,
        increase_count: int,
        decrease_count: int,
        stop_count: int,
        keep_count: int,
    ) -> str:
        """生成预算优化摘要"""
        change = suggested - current
        change_percent = (change / current * 100) if current > 0 else 0

        parts = [f"预算优化方案："]
        parts.append(f"当前总预算: {current:,.0f}元")
        parts.append(f"建议总预算: {suggested:,.0f}元")

        if change > 0:
            parts.append(f"总预算增加: {change:,.0f}元 ({change_percent:.1f}%)")
        elif change < 0:
            parts.append(f"总预算减少: {abs(change):,.0f}元 ({abs(change_percent):.1f}%)")
        else:
            parts.append("总预算保持不变")

        parts.append(f"\n预算调整: {increase_count}个增加, {decrease_count}个减少, {stop_count}个暂停, {keep_count}个保持")

        return " ".join(parts)


# 全局工具实例
budget_optimizer_tool = BudgetOptimizerTool()
