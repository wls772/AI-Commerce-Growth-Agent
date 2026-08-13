"""
Growth Strategy Agent - 增长策略专业Agent
负责综合分析结果，生成增长策略和可执行建议

输出结构:
{
    strategy_summary: "",   # 策略摘要
    recommendations: [],    # 增长建议列表
    action_plan: []         # 行动计划
}
"""

from typing import Any

from states.agent_state import AgentState, StrategyResult
from app.logger import logger


def strategy_agent_node(state: AgentState) -> AgentState:
    """
    Strategy Agent 节点（升级版 - 接入RAG知识）
    
    功能：
    1. 读取销售分析和用户分析结果
    2. 读取知识库检索的企业上下文
    3. 综合诊断问题
    4. 生成结合业务知识的增长策略和行动计划
    
    Args:
        state: 当前AgentState
        
    Returns:
        更新后的AgentState，包含strategy_result
    """
    logger.info("[StrategyAgent] 开始制定增长策略（结合企业知识）...")
    
    try:
        user_query = state.get("user_query", "")
        sales_result = state.get("sales_result")
        user_result = state.get("user_result")
        knowledge_context = state.get("knowledge_context", "")
        knowledge_sources = state.get("knowledge_sources", [])
        
        # 1. 综合分析，生成策略（含企业知识）
        strategy_result = _generate_strategy(
            user_query=user_query,
            sales_result=sales_result,
            user_result=user_result,
            knowledge_context=knowledge_context,
            knowledge_sources=knowledge_sources,
        )
        
        # 2. 更新状态
        agents_used = state.get("agents_used", [])
        if "strategy_agent" not in agents_used:
            agents_used.append("strategy_agent")
        
        logger.info(
            f"[StrategyAgent] 策略生成完成: "
            f"{len(strategy_result.get('recommendations', []))}条建议, "
            f"引用{len(knowledge_sources)}类知识"
        )
        
        return {
            **state,
            "strategy_result": strategy_result,
            "agents_used": agents_used,
        }
        
    except Exception as e:
        logger.error(f"[StrategyAgent] 执行失败: {str(e)}")
        return {
            **state,
            "strategy_result": {
                "strategy_summary": f"策略生成失败: {str(e)}",
                "recommendations": [],
                "action_plan": [],
            },
        }


def _generate_strategy(
    user_query: str,
    sales_result: dict | None,
    user_result: dict | None,
    knowledge_context: str = "",
    knowledge_sources: list[str] = None,
) -> StrategyResult:
    """
    生成增长策略（结合企业知识）
    
    综合销售分析、用户分析和企业知识，输出可执行的增长建议
    """
    knowledge_sources = knowledge_sources or []
    recommendations = []
    action_plan = []
    
    # 1. 基于企业知识的建议（最高优先级）
    if knowledge_context:
        knowledge_recs = _get_knowledge_recommendations(
            knowledge_context, user_query
        )
        recommendations.extend(knowledge_recs)
    
    # 2. 基于销售分析的建议
    if sales_result:
        sales_recs = _get_sales_recommendations(sales_result)
        recommendations.extend(sales_recs)
    
    # 3. 基于用户分析的建议
    if user_result:
        user_recs = _get_user_recommendations(user_result)
        recommendations.extend(user_recs)
    
    # 4. 通用增长建议
    general_recs = _get_general_recommendations(user_query)
    recommendations.extend(general_recs)
    
    # 5. 去重并排序
    recommendations = _deduplicate_recommendations(recommendations)
    
    # 6. 生成行动计划
    action_plan = _generate_action_plan(recommendations, knowledge_context)
    
    # 7. 策略摘要
    strategy_summary = _generate_strategy_summary(
        user_query, sales_result, user_result, len(recommendations),
        knowledge_sources,
    )
    
    return {
        "strategy_summary": strategy_summary,
        "recommendations": recommendations,
        "action_plan": action_plan,
    }


def _get_knowledge_recommendations(
    knowledge_context: str,
    user_query: str,
) -> list[str]:
    """基于企业知识生成建议"""
    recs = []
    
    # 解析知识上下文中的关键信息
    if "品牌" in knowledge_context or "定位" in knowledge_context:
        recs.append("🎯 品牌建议：基于品牌定位，确保营销策略与品牌调性一致")
    
    if "防晒霜" in knowledge_context or "敏感肌" in knowledge_context:
        recs.append("🧴 产品建议：突出敏感肌适用、SPF50+等核心卖点")
        recs.append("👨‍👩‍👧 人群建议：聚焦宝妈群体，在小红书育儿场景加大投放")
    
    if "618" in knowledge_context or "大促" in knowledge_context:
        recs.append("🛒 活动建议：参考618成功案例，采用满减+第二件半价策略")
    
    if "达人" in knowledge_context or "小红书" in knowledge_context:
        recs.append("📱 渠道建议：延续小红书达人投放策略，增加KOC种草内容")
    
    if "复购" in knowledge_context or "私域" in knowledge_context:
        recs.append("🔄 留存建议：建立私域流量池，通过会员积分和优惠券提升复购")
    
    # 通用知识建议
    if not recs:
        recs.append("📚 已参考企业知识库中的历史经验，建议结合当前数据灵活调整")
    
    return recs


def _deduplicate_recommendations(recommendations: list[str]) -> list[str]:
    """去重建议"""
    seen = set()
    unique = []
    for rec in recommendations:
        # 用前20字符作为去重key
        key = rec[:20]
        if key not in seen:
            seen.add(key)
            unique.append(rec)
    return unique


def _get_sales_recommendations(sales_result: dict) -> list[str]:
    """基于销售分析生成建议"""
    recs = []
    
    key_metrics = sales_result.get("key_metrics", {})
    problems = sales_result.get("problems", [])
    
    # 检查是否有数据
    if key_metrics.get("status") == "pending_data":
        return [
            "📊 数据建议：上传完整销售数据以获取精准策略",
            "字段要求：订单ID、商品名称、销售价格、订单金额、购买时间",
        ]
    
    # 基于问题的建议
    for problem in problems:
        if "客单价" in str(problem):
            recs.append("💰 提升客单价：推出高价值套餐或捆绑销售策略")
        elif "下降" in str(problem):
            recs.append("📉 销售回升：分析下降原因，针对性调整营销活动")
    
    # 基于指标的建议
    avg_order = key_metrics.get("avg_order_value", 0)
    if avg_order > 0 and avg_order < 100:
        recs.append("📦 关注低客单价商品，考虑提价或组合销售")
    
    if len(recs) == 0:
        recs.append("✅ 销售数据表现良好，建议继续保持当前策略")
    
    return recs


def _get_user_recommendations(user_result: dict) -> list[str]:
    """基于用户分析生成建议"""
    recs = []
    
    user_segments = user_result.get("user_segments", {})
    user_insights = user_result.get("user_insights", [])
    
    # 检查是否有数据
    if user_segments.get("status") == "pending_data":
        return [
            "👥 用户建议：上传用户数据以获取精准用户策略",
            "分析维度：复购率、用户分层、地区分布",
        ]
    
    # 基于洞察的建议
    for insight in user_insights:
        if "复购率较低" in str(insight):
            recs.append("🔄 提升复购：建立会员体系，设置积分和优惠券激励")
        elif "高价值用户" in str(insight):
            recs.append("💎 精准营销：针对高价值用户提供专属权益和服务")
        elif "核心区域" in str(insight):
            recs.append("📍 区域深耕：在核心区域加大营销投入，巩固市场地位")
    
    if len(recs) == 0:
        recs.append("👥 用户运营基础良好，建议加强精细化运营")
    
    return recs


def _get_general_recommendations(user_query: str) -> list[str]:
    """生成通用增长建议"""
    recs = []
    
    # 根据查询内容生成相关建议
    if "提升" in user_query or "增长" in user_query:
        recs.append("🚀 增长策略：聚焦核心业务，优化资源分配")
    elif "优化" in user_query or "改进" in user_query:
        recs.append("⚙️ 流程优化：分析运营瓶颈，简化用户体验")
    elif "建议" in user_query or "怎么办" in user_query:
        recs.append("💡 执行建议：制定阶段性目标，小步快跑验证效果")
    
    # 通用建议
    recs.extend([
        "📈 数据分析：建立数据监控看板，及时发现异常趋势",
        "🎯 精准投放：根据用户画像优化广告投放渠道",
        "🔬 持续测试：A/B测试不同营销策略，数据驱动决策",
    ])
    
    return recs


def _generate_action_plan(
    recommendations: list[str],
    knowledge_context: str = "",
) -> list[dict]:
    """生成行动计划（结合企业知识）"""
    plan = []
    
    # 短期行动（1-2周）
    short_actions = [
        "整理并分析现有销售数据",
        "识别核心问题并制定初步方案",
    ]
    if knowledge_context and ("品牌" in knowledge_context or "定位" in knowledge_context):
        short_actions.append("对齐品牌定位，确保策略一致性")
    
    plan.append({
        "phase": "短期 (1-2周)",
        "actions": short_actions,
    })
    
    # 中期行动（1-3月）
    mid_term_actions = []
    if len(recommendations) > 0:
        mid_term_actions.append(f"执行核心策略：{recommendations[0][:30]}...")
    mid_term_actions.extend([
        "实施用户分层运营",
        "优化营销投放渠道",
    ])
    if knowledge_context:
        mid_term_actions.append("结合企业知识库中的历史经验进行迭代")
    
    plan.append({
        "phase": "中期 (1-3月)",
        "actions": mid_term_actions,
    })
    
    # 长期行动（3-6月）
    long_actions = [
        "建立完整的数据监控体系",
        "构建用户增长飞轮",
        "持续优化和迭代",
    ]
    if knowledge_context and ("复购" in knowledge_context or "私域" in knowledge_context):
        long_actions.append("建设私域流量池，提升用户复购")
    
    plan.append({
        "phase": "长期 (3-6月)",
        "actions": long_actions,
    })
    
    return plan


def _generate_strategy_summary(
    user_query: str,
    sales_result: dict | None,
    user_result: dict | None,
    rec_count: int,
    knowledge_sources: list[str] = None,
) -> str:
    """生成策略摘要"""
    knowledge_sources = knowledge_sources or []
    parts = ["📋 增长策略总结\n"]
    
    # 问题诊断
    parts.append("【问题诊断】")
    if sales_result and sales_result.get("problems"):
        for problem in sales_result["problems"][:3]:
            parts.append(f"  • {problem}")
    else:
        parts.append("  • 暂未发现明显问题")
    
    # 建议数量
    parts.append(f"\n【策略概览】")
    parts.append(f"  共生成 {rec_count} 条优化建议")
    
    # 知识引用
    if knowledge_sources:
        parts.append(f"\n【知识引用】")
        parts.append(f"  已参考 {len(knowledge_sources)} 类企业知识")
    
    # 行动阶段
    parts.append(f"\n【行动计划】")
    parts.append(f"  • 短期：快速响应，1-2周内执行")
    parts.append(f"  • 中期：体系建设，1-3月推进")
    parts.append(f"  • 长期：持续优化，3-6月落地")
    
    return "\n".join(parts)
