"""
Advertising Optimization Agent - 广告优化Agent
负责广告数据分析和投放优化

核心能力：
1. 广告指标分析（CTR/CPC/CVR/CPA/ROI）
2. 广告健康度诊断
3. ROI优化分析
4. 素材效果归因
5. 预算调整建议
6. 生成广告优化报告
7. RAG知识增强 - 结合历史案例和行业基准

输出结构:
{
    advertising_summary: "",     # 广告分析摘要
    ad_metrics: {},              # 广告关键指标
    health_status: {},           # 广告健康度
    campaign_analysis: [],       # 活动分析
    material_analysis: {},       # 素材效果分析
    budget_optimization: {},     # 预算优化方案
    audience_suggestions: [],    # 人群优化建议
    optimization_suggestions: [],# 综合优化建议
    strategy: ""                 # 广告优化策略
}
"""

from typing import Any
from datetime import datetime, timedelta

from states.agent_state import AgentState, AgentName
from tools.advertising_analysis_tool import ad_analysis_tool
from tools.budget_optimizer_tool import budget_optimizer_tool
from tools.material_analysis_tool import material_analysis_tool
from knowledge.rag.retriever import retriever as knowledge_retriever
from app.logger import logger


def advertising_agent_node(state: AgentState) -> dict[str, Any]:
    """
    Advertising Agent 节点
    
    功能：
    1. 解析广告分析参数
    2. 获取广告数据
    3. 分析广告指标和健康度
    4. 诊断问题活动
    5. 分析素材效果
    6. 生成预算优化方案
    7. 输出广告优化报告
    
    Args:
        state: 当前AgentState
        
    Returns:
        更新后的状态字段
    """
    logger.info("[AdvertisingAgent] 开始执行广告优化分析...")
    
    try:
        user_query = state.get("user_query", "")
        ad_platform = state.get("ad_platform", "")
        ad_date_range = state.get("ad_date_range", "")
        ad_campaign = state.get("ad_campaign", "")
        agents_used = state.get("agents_used", [])
        knowledge_context = state.get("knowledge_context", "")
        user_result = state.get("user_result")  # 用户分析结果（用于人群建议）
        sales_result = state.get("sales_result")  # 销售分析结果
        
        # 1. 确定分析参数
        platform = ad_platform or _extract_platform(user_query)
        date_range = ad_date_range or _extract_date_range(user_query)
        campaign = ad_campaign or _extract_campaign(user_query)
        
        start_date, end_date = _parse_date_range(date_range)
        
        logger.info(
            f"[AdvertisingAgent] 参数: platform='{platform}', "
            f"date_range='{date_range}', campaign='{campaign}'"
        )
        
        # 2. 获取整体广告分析
        overall_analysis = ad_analysis_tool.get_overall_analysis(
            platform=platform,
            start_date=start_date,
            end_date=end_date,
        )
        
        if overall_analysis["status"] == "no_data":
            logger.warning("[AdvertisingAgent] 暂无广告数据")
            return _build_no_data_result(state)
        
        # 3. 获取活动分析
        campaign_analyses = ad_analysis_tool.analyze_campaigns(
            platform=platform,
            start_date=start_date,
            end_date=end_date,
            campaign_name=campaign if campaign else None,
        )
        
        # 4. 获取问题活动
        problem_campaigns = ad_analysis_tool.get_problem_campaigns(
            platform=platform, limit=5
        )
        
        # 5. 获取素材分析
        material_analysis = material_analysis_tool.analyze_materials(
            platform=platform
        )
        
        # 6. 预算优化
        budget_plan = budget_optimizer_tool.optimize_budget(platform=platform)
        
        # 7. RAG知识检索 - 获取广告优化相关知识
        rag_context = _retrieve_advertising_knowledge(
            user_query, platform, overall_analysis
        )
        
        # 8. 生成人群建议（结合用户分析和RAG知识）
        audience_suggestions = _generate_audience_suggestions(
            user_result, campaign_analyses, rag_context
        )
        
        # 9. 生成综合优化建议
        optimization_suggestions = _generate_optimization_suggestions(
            overall_analysis,
            problem_campaigns,
            material_analysis,
            budget_plan,
            knowledge_context,
            rag_context,
        )
        
        # 10. 生成摘要和策略
        summary = _build_summary(
            overall_analysis, campaign_analyses, budget_plan
        )
        strategy = _build_strategy(
            overall_analysis, optimization_suggestions, budget_plan
        )
        
        # 10. 构建结果
        advertising_result = {
            "advertising_summary": summary,
            "ad_metrics": overall_analysis.get("overall_metrics", {}),
            "health_status": overall_analysis.get("health", {}),
            "campaign_analysis": [
                {
                    "campaign_id": a.campaign_id,
                    "campaign_name": a.campaign_name,
                    "platform": a.platform,
                    "date": a.date,
                    "metrics": a.metrics.model_dump(),
                    "health": a.health.model_dump(),
                    "recommendations": a.recommendations,
                }
                for a in campaign_analyses[:10]
            ],
            "material_analysis": {
                "total_materials": material_analysis.total_materials,
                "material_types": material_analysis.material_types,
                "type_comparison": material_analysis.type_comparison,
                "top_performers": material_analysis.top_performers[:5],
                "low_performers": material_analysis.low_performers[:5],
                "insights": [
                    {"category": i.category, "description": i.description}
                    for i in material_analysis.insights
                ],
            },
            "budget_optimization": {
                "total_current": budget_plan.total_current_budget,
                "total_suggested": budget_plan.total_suggested_budget,
                "total_change": budget_plan.total_change,
                "total_change_percent": budget_plan.total_change_percent,
                "increase_count": budget_plan.increase_count,
                "decrease_count": budget_plan.decrease_count,
                "adjustments": [
                    {
                        "campaign_id": a.campaign_id,
                        "campaign_name": a.campaign_name,
                        "current_budget": a.current_budget,
                        "suggested_budget": a.suggested_budget,
                        "action": a.action,
                        "reason": a.reason,
                    }
                    for a in budget_plan.adjustments[:10]
                ],
            },
            "audience_suggestions": audience_suggestions,
            "optimization_suggestions": optimization_suggestions,
            "strategy": strategy,
        }
        
        logger.info(
            f"[AdvertisingAgent] 分析完成: {len(campaign_analyses)}个活动, "
            f"健康度{overall_analysis.get('health', {}).get('score', 0)}, "
            f"{len(optimization_suggestions)}条建议"
        )
        
        return {
            "advertising_result": advertising_result,
            "agents_used": agents_used + [AgentName.ADVERTISING_AGENT],
        }
        
    except Exception as e:
        logger.error(f"[AdvertisingAgent] 执行失败: {str(e)}", exc_info=True)
        return _build_error_result(state, str(e))


# ==================== 私有辅助方法 ====================

def _extract_platform(query: str) -> str:
    """从查询中提取平台"""
    platforms = {
        "淘宝": "淘宝",
        "天猫": "天猫",
        "抖音": "抖音",
        "小红书": "小红书",
        "京东": "京东",
    }
    for keyword, platform in platforms.items():
        if keyword in query:
            return platform
    return "淘宝"


def _extract_date_range(query: str) -> str:
    """从查询中提取时间范围"""
    if "7天" in query or "一周" in query:
        return "最近7天"
    elif "30天" in query or "一个月" in query or "近月" in query:
        return "最近30天"
    elif "618" in query:
        return "618大促期间"
    elif "双11" in query or "1111" in query:
        return "双11期间"
    else:
        return "最近7天"


def _extract_campaign(query: str) -> str:
    """从查询中提取活动名称"""
    if "618" in query:
        return "618大促"
    elif "双11" in query or "1111" in query:
        return "双11大促"
    elif "年货节" in query:
        return "年货节"
    else:
        return ""


def _parse_date_range(date_range: str) -> tuple[str, str]:
    """解析时间范围为起止日期"""
    today = datetime.now()
    
    if "7天" in date_range or "一周" in date_range:
        start = today - timedelta(days=7)
    elif "30天" in date_range or "月" in date_range:
        start = today - timedelta(days=30)
    elif "618" in date_range:
        # 618大促：6月15日-6月20日
        year = today.year
        start = datetime(year, 6, 15)
        today = datetime(year, 6, 20)
    elif "双11" in date_range:
        # 双11：11月1日-11月11日
        year = today.year
        start = datetime(year, 11, 1)
        today = datetime(year, 11, 11)
    else:
        start = today - timedelta(days=7)
    
    return start.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")


def _retrieve_advertising_knowledge(
    user_query: str,
    platform: str,
    overall_analysis: dict,
) -> str:
    """检索广告优化相关知识"""
    try:
        # 构建检索查询
        health = overall_analysis.get("health", {})
        overall_metrics = overall_analysis.get("overall_metrics", {})
        
        query_parts = [user_query]
        if platform:
            query_parts.append(f"{platform}广告投放")
        if health.get("status") in ("warning", "critical"):
            query_parts.append("广告优化诊断")
        if overall_metrics.get("roi", 0) < 200:
            query_parts.append("ROI提升策略")
        
        query = " ".join(query_parts)
        
        # 调用知识检索
        context = knowledge_retriever.retrieve_for_agent(
            query=query,
            task_type="advertising_optimization",
        )
        
        if context:
            logger.info("[AdvertisingAgent] RAG知识检索成功")
            return context
        else:
            logger.info("[AdvertisingAgent] 未检索到相关知识")
            return ""
            
    except Exception as e:
        logger.warning(f"[AdvertisingAgent] RAG知识检索失败: {e}")
        return ""


def _generate_audience_suggestions(
    user_result: dict | None,
    campaign_analyses: list,
    rag_context: str = "",
) -> list[str]:
    """生成人群优化建议"""
    suggestions = []
    
    # 基于用户分析
    if user_result:
        segments = user_result.get("user_segments", {})
        if segments:
            high_value = segments.get("high_value_users", "0")
            if isinstance(high_value, str) and high_value:
                suggestions.append(
                    f"聚焦高价值用户: {high_value}，提高该人群投放比例"
                )
    
    # 基于活动表现
    if campaign_analyses:
        # 分析高ROI活动的特征
        high_roi_campaigns = [
            a for a in campaign_analyses
            if a.metrics.roi > 300
        ]
        if high_roi_campaigns:
            suggestions.append(
                f"参考{len(high_roi_campaigns)}个高ROI活动的人群定向策略"
            )
    
    # 基于RAG知识
    if rag_context and "人群" in rag_context:
        suggestions.append("参考行业人群定向最佳实践，精细化运营目标用户")
    
    if not suggestions:
        suggestions.append("建议结合用户画像数据优化人群定向")
        suggestions.append("建议测试新人群分层，扩大覆盖面")
    
    return suggestions


def _generate_optimization_suggestions(
    overall_analysis: dict,
    problem_campaigns: list,
    material_analysis: dict,
    budget_plan: dict,
    knowledge_context: str,
    rag_context: str = "",
) -> list[str]:
    """生成综合优化建议"""
    suggestions = []
    
    health = overall_analysis.get("health", {})
    overall_metrics = overall_analysis.get("overall_metrics", {})
    
    # 1. 健康度相关建议
    if health.get("status") in ("warning", "critical"):
        for problem in health.get("problems", []):
            if "CTR" in problem or "点击" in problem:
                suggestions.append("优化创意素材和出价策略，提高点击率")
            elif "CVR" in problem or "转化" in problem:
                suggestions.append("优化落地页和产品详情，提升转化效果")
            elif "ROI" in problem:
                suggestions.append("调整预算分配，增加高ROI活动投入")
            elif "成本" in problem or "CPA" in problem:
                suggestions.append("优化投放人群和出价，降低获客成本")
    
    # 2. 问题活动相关
    if problem_campaigns:
        worst_campaign = problem_campaigns[0]
        suggestions.append(
            f"优先处理「{worst_campaign.campaign_name}」，评分{worst_campaign.health.score}"
        )
    
    # 3. 素材相关建议
    # material_analysis 是 dict 或 Pydantic 对象，需要兼容处理
    if hasattr(material_analysis, 'model_dump'):
        material_dict = material_analysis.model_dump()
    else:
        material_dict = material_analysis if isinstance(material_analysis, dict) else {}
    
    material_insights = material_dict.get("insights", [])
    for insight in material_insights:
        if isinstance(insight, dict):
            category = insight.get("category", "")
            description = insight.get("description", "")
        else:
            category = getattr(insight, "category", "")
            description = getattr(insight, "description", "")
        
        if category == "type_difference" and description:
            suggestions.append(description)
    
    # 4. 预算相关建议 - 兼容 Pydantic 对象
    if budget_plan:
        if hasattr(budget_plan, 'increase_count'):
            increase_count = budget_plan.increase_count
            decrease_count = budget_plan.decrease_count
        elif isinstance(budget_plan, dict):
            increase_count = budget_plan.get("increase_count", 0)
            decrease_count = budget_plan.get("decrease_count", 0)
        else:
            increase_count = 0
            decrease_count = 0
        
        if increase_count > 0:
            suggestions.append(f"向{increase_count}个高ROI活动增加预算")
        if decrease_count > 0:
            suggestions.append(f"削减{decrease_count}个低效活动预算")
    
    # 5. 结合知识库（企业知识）
    if knowledge_context and ("618" in knowledge_context or "大促" in knowledge_context):
        suggestions.append("参考历史大促案例，提前布局活动预热投放")
    
    # 6. 结合RAG检索知识
    if rag_context:
        if "CTR" in rag_context and health.get("status") in ("warning", "critical"):
            suggestions.append("参考行业CTR优化最佳实践，测试新创意方向")
        if "CVR" in rag_context and health.get("status") in ("warning", "critical"):
            suggestions.append("参考落地页优化案例，提升转化效果")
        if "ROI" in rag_context:
            suggestions.append("参考行业ROI提升策略，优化预算分配")
        if "素材" in rag_context:
            suggestions.append("参考高转化素材特征，优化创意方向")
    
    if not suggestions:
        suggestions.append("整体投放状态良好，建议持续监控和优化")
    
    return suggestions[:8]  # 最多返回8条建议


def _build_summary(
    overall_analysis: dict,
    campaign_analyses: list,
    budget_plan,
) -> str:
    """生成广告分析摘要"""
    health = overall_analysis.get("health", {})
    metrics = overall_analysis.get("overall_metrics", {})
    status_distribution = overall_analysis.get("status_distribution", {})
    
    lines = []
    lines.append("📊 广告优化分析报告")
    lines.append("")
    
    # 整体状态
    health_status = health.get("status", "normal")
    health_score = health.get("score", 0)
    status_map = {
        "excellent": "优秀",
        "normal": "正常",
        "warning": "警告",
        "critical": "严重",
    }
    lines.append(f"广告状态: {status_map.get(health_status, health_status)} (评分: {health_score:.0f}/100)")
    
    # 关键指标
    lines.append("")
    lines.append("核心指标:")
    lines.append(f"  CTR: {metrics.get('ctr', 0):.2f}%")
    lines.append(f"  CVR: {metrics.get('cvr', 0):.2f}%")
    lines.append(f"  ROI: {metrics.get('roi', 0):.1f}%")
    lines.append(f"  总花费: {metrics.get('cost', 0):,.0f}元")
    lines.append(f"  总收入: {metrics.get('revenue', 0):,.0f}元")
    
    # 活动分布
    if status_distribution:
        lines.append("")
        lines.append(f"活动分布: {status_distribution.get('excellent', 0)}优秀/{status_distribution.get('normal', 0)}正常/{status_distribution.get('warning', 0)}警告/{status_distribution.get('critical', 0)}严重")
    
    # 预算调整 - 兼容 dict 和 Pydantic 对象
    if budget_plan:
        if hasattr(budget_plan, 'total_change_percent'):
            change_pct = budget_plan.total_change_percent
            current_budget = budget_plan.total_current_budget
            suggested_budget = budget_plan.total_suggested_budget
        elif isinstance(budget_plan, dict):
            change_pct = budget_plan.get("total_change_percent", 0)
            current_budget = budget_plan.get("total_current_budget", 0)
            suggested_budget = budget_plan.get("total_suggested_budget", 0)
        else:
            change_pct = 0
            current_budget = 0
            suggested_budget = 0
        
        lines.append("")
        lines.append(f"预算建议: {current_budget:,.0f} → {suggested_budget:,.0f}元 ({change_pct:+.1f}%)")
    
    return "\n".join(lines)


def _build_strategy(
    overall_analysis: dict,
    optimization_suggestions: list,
    budget_plan,
) -> str:
    """构建广告优化策略"""
    health = overall_analysis.get("health", {})
    health_score = health.get("score", 0)
    
    if health_score >= 80:
        strategy_type = "稳健增长策略"
        strategy_desc = "整体投放效果优秀，建议保持当前策略，适度增加高ROI活动预算"
    elif health_score >= 60:
        strategy_type = "优化提升策略"
        strategy_desc = "投放效果正常，建议针对问题活动进行优化，调整预算分配"
    elif health_score >= 40:
        strategy_type = "修复改善策略"
        strategy_desc = "部分活动存在问题，需要紧急优化或暂停低效活动，集中资源在高表现活动"
    else:
        strategy_type = "紧急干预策略"
        strategy_desc = "投放效果严重异常，需要全面诊断，大幅调整投放策略和预算分配"
    
    lines = [f"【{strategy_type}】", "", strategy_desc, ""]
    
    if optimization_suggestions:
        lines.append("执行步骤:")
        for i, suggestion in enumerate(optimization_suggestions[:5], 1):
            lines.append(f"  {i}. {suggestion}")
    
    if budget_plan:
        if hasattr(budget_plan, 'increase_count'):
            increase_count = budget_plan.increase_count
            decrease_count = budget_plan.decrease_count
        elif isinstance(budget_plan, dict):
            increase_count = budget_plan.get("increase_count", 0)
            decrease_count = budget_plan.get("decrease_count", 0)
        else:
            increase_count = 0
            decrease_count = 0
        
        lines.append("")
        lines.append(f"预算调整: {increase_count}个增加, {decrease_count}个减少")
    
    return "\n".join(lines)


def _build_error_result(state: AgentState, error: str) -> dict[str, Any]:
    """构建错误结果"""
    agents_used = state.get("agents_used", [])
    return {
        "advertising_result": {
            "advertising_summary": f"广告分析失败: {error}",
            "ad_metrics": {},
            "health_status": {"status": "error", "score": 0, "problems": [error]},
            "campaign_analysis": [],
            "material_analysis": {},
            "budget_optimization": {},
            "audience_suggestions": [],
            "optimization_suggestions": ["请检查广告数据是否正确录入"],
            "strategy": "系统异常，请稍后重试",
        },
        "agents_used": agents_used + [AgentName.ADVERTISING_AGENT],
    }


def _build_no_data_result(state: AgentState) -> dict[str, Any]:
    """构建无数据结果"""
    agents_used = state.get("agents_used", [])
    return {
        "advertising_result": {
            "advertising_summary": "暂无广告数据，请先导入广告投放数据",
            "ad_metrics": {},
            "health_status": {"status": "no_data", "score": 0, "problems": ["无广告数据"]},
            "campaign_analysis": [],
            "material_analysis": {},
            "budget_optimization": {},
            "audience_suggestions": [],
            "optimization_suggestions": [
                "请上传广告数据或使用Mock数据生成功能",
                "可调用 generate_mock_data 接口生成测试数据",
            ],
            "strategy": "无广告数据，无法生成优化建议",
        },
        "agents_used": agents_used + [AgentName.ADVERTISING_AGENT],
    }
