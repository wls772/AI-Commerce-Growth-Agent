"""
Multi-Agent Graph - 多Agent工作流编排（升级版）
使用LangGraph StateGraph连接所有Agent，包含RAG知识检索、会话记忆、竞品分析、内容营销和广告优化

工作流：
START → Supervisor → Knowledge Retrieval → [条件路由] → Sales/User/Competitive/Content/Advertising/Strategy Agents → Report Generator → END

Dashboard集成：所有Agent执行自动记录到Dashboard日志系统
"""

import time
from typing import Any

from langgraph.graph import StateGraph, END

from states.agent_state import AgentState, AgentName
from agents.supervisor_agent import (
    supervisor_node,
    should_call_sales_agent,
    should_call_user_agent,
    should_call_strategy_agent,
    should_call_competitive_agent,
    should_call_content_agent,
    should_call_advertising_agent,
    should_call_prediction_agent,
    should_call_recommendation_agent,
)
from agents.knowledge_agent import knowledge_retrieval_node
from agents.sales_agent import sales_agent_node
from agents.user_agent import user_agent_node
from agents.strategy_agent import strategy_agent_node
from agents.competitive_agent import competitive_agent_node
from agents.content_agent import content_agent_node
from agents.advertising_agent import advertising_agent_node
from agents.prediction_agent import prediction_agent_node
from agents.recommendation_agent import recommendation_agent_node
from agents.dashboard_logger import log_agent_execution
from knowledge.memory import conversation_memory
from app.logger import logger


def _wrap_with_logger(agent_name: str, node_func):
    """包装Agent节点，自动记录执行日志"""
    def wrapped_node(state: AgentState) -> AgentState:
        task_type = state.get("task_type", "")
        agents_to_call = state.get("agents_to_call", [])

        start_time = time.time()
        try:
            result = node_func(state)
            duration_ms = int((time.time() - start_time) * 1000)

            result_summary = ""
            result_data = {}
            if isinstance(result, dict):
                for key in list(result.keys())[:3]:
                    val = result[key]
                    if isinstance(val, (str, int, float, bool)):
                        result_data[key] = val
                    elif isinstance(val, dict):
                        result_data[key] = str(val)[:200]

            log_agent_execution(
                agent_name=agent_name,
                task=task_type or "agent_execution",
                status="success",
                duration_ms=duration_ms,
                input_summary=str(agents_to_call)[:200],
                output_summary=str(result_data)[:200],
                result_data=result_data,
            )

            logger.info(f"[Graph] {agent_name} 执行完成: {duration_ms}ms")
            return result

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            log_agent_execution(
                agent_name=agent_name,
                task=task_type or "agent_execution",
                status="failed",
                duration_ms=duration_ms,
                error_message=str(e),
            )
            logger.error(f"[Graph] {agent_name} 执行失败: {e}")
            raise

    return wrapped_node


def report_generator_node(state: AgentState) -> AgentState:
    """
    Report Generator 节点（升级版 - 集成会话记忆、竞品分析、内容营销和广告优化）
    
    功能：
    1. 整合所有Agent的分析结果（含竞品分析、内容营销和广告优化）
    2. 融合知识库上下文
    3. 生成最终报告
    4. 保存到会话记忆
    """
    logger.info("[ReportGenerator] 生成最终报告...")
    
    try:
        user_query = state.get("user_query", "")
        sales_result = state.get("sales_result")
        user_result = state.get("user_result")
        strategy_result = state.get("strategy_result")
        competitive_result = state.get("competitive_result")
        content_result = state.get("content_result")
        advertising_result = state.get("advertising_result")
        prediction_result = state.get("prediction_result")
        recommendation_result = state.get("recommendation_result")
        task_type = state.get("task_type", "")
        session_id = state.get("session_id", "")
        knowledge_context = state.get("knowledge_context", "")
        knowledge_sources = state.get("knowledge_sources", [])
        agents_used = state.get("agents_used", [])
        
        final_report = _generate_final_report(
            user_query=user_query,
            task_type=task_type,
            sales_result=sales_result,
            user_result=user_result,
            strategy_result=strategy_result,
            competitive_result=competitive_result,
            content_result=content_result,
            advertising_result=advertising_result,
            prediction_result=prediction_result,
            recommendation_result=recommendation_result,
            knowledge_context=knowledge_context,
            knowledge_sources=knowledge_sources,
        )
        
        report_summary = _generate_report_summary(
            task_type=task_type,
            sales_result=sales_result,
            user_result=user_result,
            strategy_result=strategy_result,
            competitive_result=competitive_result,
            content_result=content_result,
            advertising_result=advertising_result,
            prediction_result=prediction_result,
            recommendation_result=recommendation_result,
            agents_used=agents_used,
            has_knowledge=bool(knowledge_context),
        )
        
        # 保存到会话记忆
        if session_id:
            _save_to_memory(
                session_id=session_id,
                user_query=user_query,
                final_report=final_report,
                task_type=task_type,
                agents_used=agents_used,
                knowledge_sources=knowledge_sources,
                strategy_result=strategy_result,
                content_result=content_result,
                advertising_result=advertising_result,
            )
        
        logger.info(f"[ReportGenerator] 报告生成完成: {len(final_report)}字符")
        
        return {
            **state,
            "final_report": final_report,
            "report_summary": report_summary,
        }
        
    except Exception as e:
        logger.error(f"[ReportGenerator] 执行失败: {str(e)}")
        return {
            **state,
            "final_report": f"报告生成失败: {str(e)}",
            "report_summary": "报告生成失败",
        }


def _save_to_memory(
    session_id: str,
    user_query: str,
    final_report: str,
    task_type: str,
    agents_used: list[str],
    knowledge_sources: list[str],
    strategy_result: dict | None,
    content_result: dict | None = None,
    advertising_result: dict | None = None,
):
    """
    将交互保存到会话记忆
    
    Args:
        session_id: 会话ID
        user_query: 用户问题
        final_report: 最终报告
        task_type: 任务类型
        agents_used: 使用的Agent
        knowledge_sources: 知识来源
        strategy_result: 策略结果
        content_result: 内容营销结果
        advertising_result: 广告优化结果
    """
    try:
        # 优先使用策略/广告结果作为主要分析结果
        analysis_result = strategy_result or advertising_result or content_result
        conversation_memory.add_interaction(
            session_id=session_id,
            user_query=user_query,
            agent_response=final_report,
            task_type=task_type,
            agents_used=agents_used,
            knowledge_sources=knowledge_sources,
            analysis_result=analysis_result,
        )
        logger.info(
            f"[ReportGenerator] 已保存到会话记忆: session={session_id}"
        )
    except Exception as e:
        logger.error(f"[ReportGenerator] 保存会话记忆失败: {str(e)}")


def _generate_final_report(
    user_query: str,
    task_type: str,
    sales_result: dict | None,
    user_result: dict | None,
    strategy_result: dict | None,
    competitive_result: dict | None = None,
    content_result: dict | None = None,
    advertising_result: dict | None = None,
    prediction_result: dict | None = None,
    recommendation_result: dict | None = None,
    knowledge_context: str = "",
    knowledge_sources: list[str] = None,
) -> str:
    """生成最终整合报告（含竞品分析、内容营销和广告优化）"""
    knowledge_sources = knowledge_sources or []
    report_parts = []
    
    # 报告标题
    report_parts.append("=" * 50)
    report_parts.append("🚀 AI Commerce Growth Agent - 智能分析报告")
    report_parts.append("=" * 50)
    report_parts.append(f"\n📝 用户需求: {user_query}")
    report_parts.append(f"🏷️ 任务类型: {task_type}")
    
    # 知识来源标记
    if knowledge_sources:
        report_parts.append(f"📚 知识来源: {', '.join(knowledge_sources)}")
    
    report_parts.append("")
    
    # 知识库引用部分
    if knowledge_context:
        report_parts.append("-" * 40)
        report_parts.append("📚 【企业知识参考】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{knowledge_context}")
        report_parts.append("")
    
    # 销售分析部分
    if sales_result:
        report_parts.append("-" * 40)
        report_parts.append("📊 【销售分析】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{sales_result.get('sales_summary', '')}")
        
        key_metrics = sales_result.get("key_metrics", {})
        if key_metrics and key_metrics.get("status") != "pending_data":
            report_parts.append("\n📈 关键指标:")
            metric_map = {
                "total_revenue": "总销售额",
                "total_orders": "订单数",
                "avg_order_value": "客单价",
                "total_quantity": "总销量",
                "unique_products": "商品种类",
            }
            for key, name in metric_map.items():
                if key in key_metrics:
                    value = key_metrics[key]
                    if isinstance(value, float):
                        report_parts.append(f"  • {name}: {value:,.2f} 元")
                    else:
                        report_parts.append(f"  • {name}: {value}")
        
        problems = sales_result.get("problems", [])
        if problems:
            report_parts.append("\n⚠️ 发现问题:")
            for problem in problems:
                report_parts.append(f"  • {problem}")
        
        insights = sales_result.get("data_insights", [])
        if insights:
            report_parts.append("\n💡 数据洞察:")
            for insight in insights:
                report_parts.append(f"  • {insight}")
        
        report_parts.append("")
    
    # 用户分析部分
    if user_result:
        report_parts.append("-" * 40)
        report_parts.append("👥 【用户分析】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{user_result.get('user_profile', '')}")
        
        segments = user_result.get("user_segments", {})
        if segments and segments.get("status") != "pending_data":
            report_parts.append("\n👤 用户分层:")
            segment_map = {
                "high_value_users": "高价值用户",
                "normal_users": "普通用户",
                "low_value_users": "低价值用户",
                "avg_repeat_rate": "平均复购率",
            }
            for key, name in segment_map.items():
                if key in segments:
                    report_parts.append(f"  • {name}: {segments[key]}")
        
        insights = user_result.get("user_insights", [])
        if insights:
            report_parts.append("\n💡 用户洞察:")
            for insight in insights:
                report_parts.append(f"  • {insight}")
        
        report_parts.append("")
    
    # 竞品分析部分
    if competitive_result:
        report_parts.append("-" * 40)
        report_parts.append("🏢 【竞品分析】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{competitive_result.get('competitive_summary', '')}")
        
        # 价格分析
        price_analysis = competitive_result.get("price_analysis", {})
        if price_analysis:
            report_parts.append("\n💰 价格分析:")
            if price_analysis.get("average"):
                report_parts.append(f"  • 市场均价: ¥{price_analysis['average']:.0f}")
            if price_analysis.get("lowest") and price_analysis.get("highest"):
                report_parts.append(f"  • 价格区间: ¥{price_analysis['lowest']:.0f} - ¥{price_analysis['highest']:.0f}")
            for insight in price_analysis.get("price_insights", []):
                report_parts.append(f"  💡 {insight}")
        
        # 市场机会
        opportunities = competitive_result.get("opportunities", [])
        if opportunities:
            report_parts.append("\n🎯 市场机会:")
            for opp in opportunities[:4]:
                report_parts.append(f"  {opp}")
        
        # 竞争威胁
        threats = competitive_result.get("threats", [])
        if threats:
            report_parts.append("\n⚠️ 竞争威胁:")
            for threat in threats[:3]:
                report_parts.append(f"  {threat}")
        
        # 评论分析
        review_analysis = competitive_result.get("review_analysis", {})
        if review_analysis and review_analysis.get("key_findings"):
            report_parts.append("\n💬 用户反馈洞察:")
            for finding in review_analysis["key_findings"]:
                report_parts.append(f"  • {finding}")
        
        report_parts.append("")
    
    # 内容营销部分
    if content_result:
        report_parts.append("-" * 40)
        report_parts.append("📝 【内容营销方案】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{content_result.get('content_summary', '')}")
        
        # 标题方案
        titles = content_result.get("titles", [])
        if titles:
            report_parts.append("\n📌 标题方案:")
            for i, title_info in enumerate(titles[:5], 1):
                title_text = title_info.get("title", "")
                version = title_info.get("version", "")
                report_parts.append(f"  {i}. [{version}] {title_text}")
                keywords = title_info.get("keywords", [])
                if keywords:
                    report_parts.append(f"     关键词: {', '.join(keywords[:4])}")
        
        # 详情页结构
        detail_pages = content_result.get("detail_pages", [])
        if detail_pages:
            report_parts.append("\n📄 商品详情页:")
            for detail in detail_pages[:1]:
                structure = detail.get("structure", [])
                if structure:
                    for section in structure[:6]:
                        report_parts.append(f"  • {section}")
        
        # 小红书内容
        xiaohongshu = content_result.get("xiaohongshu", {})
        if xiaohongshu:
            report_parts.append("\n📕 小红书内容:")
            xhs_titles = xiaohongshu.get("titles", [])
            xhs_posts = xiaohongshu.get("posts", [])
            if xhs_titles:
                report_parts.append("  标题建议:")
                for i, title in enumerate(xhs_titles[:3], 1):
                    report_parts.append(f"    {i}. {title}")
            if xhs_posts:
                report_parts.append("  笔记内容:")
                for i, post in enumerate(xhs_posts[:2], 1):
                    post_content = post.get("content", "")
                    if post_content:
                        report_parts.append(f"    笔记{i}: {post_content[:100]}...")
        
        # 内容评分
        content_score = content_result.get("content_score", {})
        if content_score:
            report_parts.append("\n⭐ 内容评分:")
            overall = content_score.get("overall_score", 0)
            report_parts.append(f"  综合评分: {overall:.1f}/100")
            score_dimensions = {
                "relevance": "相关性",
                "marketing_power": "营销力",
                "conversion_potential": "转化潜力",
                "keyword_coverage": "关键词覆盖",
            }
            for key, name in score_dimensions.items():
                if key in content_score:
                    report_parts.append(f"  • {name}: {content_score[key]:.1f}/100")
        
        # 优化建议
        recommendations = content_result.get("recommendations", [])
        if recommendations:
            report_parts.append("\n💡 内容优化建议:")
            for i, rec in enumerate(recommendations[:5], 1):
                report_parts.append(f"  {i}. {rec}")
        
        report_parts.append("")
    
    # 策略建议部分
    if strategy_result:
        report_parts.append("-" * 40)
        report_parts.append("🎯 【增长策略】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{strategy_result.get('strategy_summary', '')}")
        
        recommendations = strategy_result.get("recommendations", [])
        if recommendations:
            report_parts.append("\n📋 优化建议:")
            for i, rec in enumerate(recommendations, 1):
                report_parts.append(f"  {i}. {rec}")
        
        action_plan = strategy_result.get("action_plan", [])
        if action_plan:
            report_parts.append("\n📅 行动计划:")
            for phase in action_plan:
                report_parts.append(f"\n  【{phase['phase']}】")
                for action in phase.get("actions", []):
                    report_parts.append(f"    • {action}")
        
        report_parts.append("")
    
    # 预测分析部分
    if prediction_result:
        report_parts.append("-" * 40)
        report_parts.append("🔮 【AI 预测分析】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{prediction_result.get('summary', '')}")
        
        forecast = prediction_result.get('forecast', '')
        if forecast:
            report_parts.append(f"\n📈 预测: {forecast}")
        
        confidence = prediction_result.get('confidence', 0)
        if confidence:
            report_parts.append(f"🎯 置信度: {confidence:.0%}")
        
        insights = prediction_result.get('insights', [])
        if insights:
            report_parts.append("\n💡 洞察:")
            for insight in insights[:5]:
                report_parts.append(f"  • {insight}")
        
        risk_users = prediction_result.get('risk_users', [])
        if risk_users:
            report_parts.append(f"\n⚠️ 风险用户 ({len(risk_users)}个):")
            for user in risk_users[:5]:
                risk_score = user.get('risk_score', 0)
                report_parts.append(f"  • {user.get('user_id', '未知')}: 风险分 {risk_score:.0%}")
        
        product_summary = prediction_result.get('product_summary', {})
        if product_summary:
            report_parts.append("\n🔥 商品增长机会:")
            top_products = product_summary.get('top_products', [])
            for p in top_products[:3]:
                report_parts.append(f"  • {p.get('name', '未知')}: {p.get('growth_rate', 0):.0%}增长")
        
        report_parts.append("")
    
    # 推荐策略部分
    if recommendation_result:
        report_parts.append("-" * 40)
        report_parts.append("✨ 【AI 策略推荐】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{recommendation_result.get('summary', '')}")
        
        strategies = recommendation_result.get('strategies', [])
        if strategies:
            report_parts.append("\n📋 推荐策略:")
            for i, strategy in enumerate(strategies[:5], 1):
                if isinstance(strategy, dict):
                    report_parts.append(f"  {i}. [{strategy.get('priority', 'medium')}] {strategy.get('action', '')}")
                else:
                    report_parts.append(f"  {i}. {strategy}")
        
        experiment_plan = recommendation_result.get('experiment_plan', {})
        if experiment_plan:
            report_parts.append(f"\n🧪 推荐实验: {experiment_plan.get('description', '')}")
            report_parts.append(f"  变量数: {experiment_plan.get('variants', 0)}")
        
        report_parts.append("")
    
    # 广告优化分析部分
    if advertising_result:
        report_parts.append("-" * 40)
        report_parts.append("📣 【广告优化分析】")
        report_parts.append("-" * 40)
        report_parts.append(f"\n{advertising_result.get('advertising_summary', '')}")
        
        # 广告健康度
        health_status = advertising_result.get("health_status", {})
        if health_status:
            report_parts.append("\n💯 健康度诊断:")
            status_map = {
                "excellent": "优秀",
                "normal": "正常",
                "warning": "警告",
                "critical": "严重",
                "error": "异常",
            }
            status_text = status_map.get(health_status.get("status", ""), health_status.get("status", ""))
            score = health_status.get("score", 0)
            report_parts.append(f"  • 整体状态: {status_text} ({score}/100)")
            problems = health_status.get("problems", [])
            if problems:
                report_parts.append("  ⚠️ 发现问题:")
                for problem in problems:
                    report_parts.append(f"    • {problem}")
        
        # 广告关键指标
        ad_metrics = advertising_result.get("ad_metrics", {})
        if ad_metrics:
            report_parts.append("\n📈 核心指标:")
            metric_display = [
                ("ctr", "CTR", "%"),
                ("cvr", "CVR", "%"),
                ("cpc", "CPC", "元"),
                ("cpa", "CPA", "元"),
                ("roi", "ROI", "%"),
                ("impression", "曝光", ""),
                ("click", "点击", ""),
                ("conversion", "转化", ""),
                ("cost", "花费", "元"),
                ("revenue", "收入", "元"),
            ]
            for key, name, unit in metric_display:
                if key in ad_metrics:
                    value = ad_metrics[key]
                    if isinstance(value, float) and unit == "元":
                        report_parts.append(f"  • {name}: {value:,.2f}{unit}")
                    elif isinstance(value, (int, float)):
                        report_parts.append(f"  • {name}: {value}{unit}")
        
        # 活动分析
        campaign_analysis = advertising_result.get("campaign_analysis", [])
        if campaign_analysis:
            report_parts.append("\n📊 活动分析 (Top 10):")
            for campaign in campaign_analysis[:10]:
                name = campaign.get("campaign", "")
                status = campaign.get("status", "")
                roi = campaign.get("roi", 0)
                report_parts.append(f"  • {name}: ROI {roi:.1f}% [{status}]")
        
        # 素材分析
        material_analysis = advertising_result.get("material_analysis", {})
        if material_analysis:
            top_materials = material_analysis.get("top_materials", [])
            if top_materials:
                report_parts.append("\n🎨 高表现素材:")
                for mat in top_materials[:5]:
                    title = mat.get("title", "")
                    roi = mat.get("roi", 0)
                    ctr = mat.get("ctr", 0)
                    report_parts.append(f"  • {title[:30]}... (CTR:{ctr:.1f}%, ROI:{roi:.1f}%)")
            
            insights = material_analysis.get("insights", [])
            if insights:
                report_parts.append("\n💡 素材洞察:")
                for insight in insights[:3]:
                    report_parts.append(f"  • {insight}")
        
        # 预算优化方案
        budget_optimization = advertising_result.get("budget_optimization", {})
        if budget_optimization:
            report_parts.append("\n💰 预算优化方案:")
            current = budget_optimization.get("total_current_budget", 0)
            suggested = budget_optimization.get("total_suggested_budget", 0)
            change_pct = budget_optimization.get("total_change_percent", 0)
            report_parts.append(f"  • 当前预算: {current:,.0f}元")
            report_parts.append(f"  • 建议预算: {suggested:,.0f}元 ({change_pct:+.1f}%)")
            
            increase_items = budget_optimization.get("increase", [])
            if increase_items:
                report_parts.append("  📈 增加预算:")
                for item in increase_items[:3]:
                    report_parts.append(f"    • {item.get('campaign', '')}: +{item.get('change_amount', 0):,.0f}元")
            
            decrease_items = budget_optimization.get("decrease", [])
            if decrease_items:
                report_parts.append("  📉 削减预算:")
                for item in decrease_items[:3]:
                    report_parts.append(f"    • {item.get('campaign', '')}: {item.get('change_amount', 0):,.0f}元")
        
        # 人群优化建议
        audience_suggestions = advertising_result.get("audience_suggestions", [])
        if audience_suggestions:
            report_parts.append("\n🎯 人群优化建议:")
            for suggestion in audience_suggestions[:4]:
                report_parts.append(f"  • {suggestion}")
        
        # 综合优化建议
        optimization_suggestions = advertising_result.get("optimization_suggestions", [])
        if optimization_suggestions:
            report_parts.append("\n💡 综合优化建议:")
            for i, suggestion in enumerate(optimization_suggestions[:5], 1):
                report_parts.append(f"  {i}. {suggestion}")
        
        # 优化策略
        strategy = advertising_result.get("strategy", "")
        if strategy:
            report_parts.append(f"\n{strategy}")
        
        report_parts.append("")
    
    # 报告结尾
    report_parts.append("=" * 50)
    report_parts.append("📌 本报告由 AI Commerce Growth Agent 自动生成")
    if knowledge_sources:
        report_parts.append(f"📚 已引用 {len(knowledge_sources)} 类企业知识")
    report_parts.append("=" * 50)
    
    return "\n".join(report_parts)


def _generate_report_summary(
    task_type: str,
    sales_result: dict | None,
    user_result: dict | None,
    strategy_result: dict | None,
    competitive_result: dict | None = None,
    content_result: dict | None = None,
    advertising_result: dict | None = None,
    prediction_result: dict | None = None,
    recommendation_result: dict | None = None,
    agents_used: list[str] = None,
    has_knowledge: bool = False,
) -> str:
    """生成报告摘要（含竞品分析、内容营销和广告优化）"""
    agents_used = agents_used or []
    summary_parts = []
    
    task_map = {
        "sales_analysis": "销售分析",
        "user_analysis": "用户分析",
        "growth_strategy": "增长策略",
        "competitive_analysis": "竞品分析",
        "content_marketing": "内容营销",
        "advertising_optimization": "广告优化",
        "combined": "综合分析",
    }
    task_name = task_map.get(task_type, "智能分析")
    summary_parts.append(f"【{task_name}报告】")
    
    # 竞品分析摘要
    if competitive_result and competitive_result.get("competitive_summary"):
        competitor_count = len(competitive_result.get("competitors", []))
        summary_parts.append(f"分析{competitor_count}个竞品")
    
    # 内容营销摘要
    if content_result and content_result.get("content_summary"):
        title_count = len(content_result.get("titles", []))
        xhs_count = len(content_result.get("xiaohongshu", {}).get("posts", []))
        overall_score = content_result.get("content_score", {}).get("overall_score", 0)
        if title_count > 0:
            summary_parts.append(f"{title_count}个营销标题")
        if xhs_count > 0:
            summary_parts.append(f"{xhs_count}篇小红书笔记")
        if overall_score > 0:
            summary_parts.append(f"内容评分{overall_score:.0f}")
    
    # 广告优化摘要
    if advertising_result and advertising_result.get("advertising_summary"):
        health = advertising_result.get("health_status", {})
        score = health.get("score", 0)
        ad_metrics = advertising_result.get("ad_metrics", {})
        roi = ad_metrics.get("roi", 0)
        if score > 0:
            summary_parts.append(f"健康度{score:.0f}")
        if roi > 0:
            summary_parts.append(f"ROI {roi:.1f}%")
    
    if sales_result and sales_result.get("key_metrics", {}).get("total_revenue"):
        revenue = sales_result["key_metrics"]["total_revenue"]
        summary_parts.append(f"销售额 {revenue:,.0f} 元")
    
    if strategy_result and strategy_result.get("recommendations"):
        rec_count = len(strategy_result["recommendations"])
        summary_parts.append(f"{rec_count}条优化建议")
    
    # 预测摘要
    if prediction_result:
        confidence = prediction_result.get("confidence", 0)
        if confidence:
            summary_parts.append(f"预测置信度{confidence:.0%}")
        risk_users = prediction_result.get("risk_users", [])
        if risk_users:
            summary_parts.append(f"{len(risk_users)}个风险用户")
        forecast = prediction_result.get("forecast", '')
        if forecast:
            summary_parts.append("含趋势预测")
    
    # 推荐摘要
    if recommendation_result:
        strategies = recommendation_result.get("strategies", [])
        if strategies:
            summary_parts.append(f"{len(strategies)}条推荐策略")
    
    if has_knowledge:
        summary_parts.append("已引用企业知识")
    
    agent_count = len([a for a in agents_used if a not in ("supervisor", "knowledge_retrieval")])
    if agent_count > 0:
        summary_parts.append(f"{agent_count}个Agent协作")
    
    return " | ".join(summary_parts)


# ==================== 条件路由函数 ====================

def route_after_supervisor(state: AgentState) -> str:
    """Supervisor之后的路由 → 知识检索节点"""
    return AgentName.KNOWLEDGE_AGENT


def route_after_knowledge(state: AgentState) -> str:
    """
    知识检索之后的路由 → 业务Agent或ReportGenerator
    
    按优先级顺序选择下一个Agent
    """
    agents_to_call = state.get("agents_to_call", [])
    agents_used = state.get("agents_used", [])
    
    execution_order = [
        AgentName.SALES_AGENT,
        AgentName.USER_AGENT,
        AgentName.PREDICTION_AGENT,
        AgentName.COMPETITIVE_AGENT,
        AgentName.CONTENT_AGENT,
        AgentName.ADVERTISING_AGENT,
        AgentName.RECOMMENDATION_AGENT,
        AgentName.STRATEGY_AGENT,
    ]
    
    for agent in execution_order:
        if agent in agents_to_call and agent not in agents_used:
            return agent
    
    return AgentName.REPORT_GENERATOR


def route_after_agent(state: AgentState, current_agent: str) -> str:
    """专业Agent执行后的路由"""
    agents_to_call = state.get("agents_to_call", [])
    agents_used = state.get("agents_used", [])
    
    execution_order = [
        AgentName.SALES_AGENT,
        AgentName.USER_AGENT,
        AgentName.PREDICTION_AGENT,
        AgentName.COMPETITIVE_AGENT,
        AgentName.CONTENT_AGENT,
        AgentName.ADVERTISING_AGENT,
        AgentName.RECOMMENDATION_AGENT,
        AgentName.STRATEGY_AGENT,
    ]
    
    try:
        current_index = execution_order.index(current_agent)
    except ValueError:
        return AgentName.REPORT_GENERATOR
    
    for next_agent in execution_order[current_index + 1:]:
        if next_agent in agents_to_call and next_agent not in agents_used:
            return next_agent
    
    return AgentName.REPORT_GENERATOR


# ==================== 创建主图 ====================

def create_multi_agent_graph() -> Any:
    """
    创建多Agent工作流图（含竞品分析、内容营销、广告优化、预测引擎和推荐系统）
    
    工作流：
    START → Supervisor → KnowledgeRetrieval → [业务Agent+预测+推荐] → ReportGenerator → END
    
    Returns:
        编译后的LangGraph
    """
    workflow = StateGraph(AgentState)
    
    # 添加节点（所有Agent自动记录执行日志到Dashboard）
    workflow.add_node(AgentName.SUPERVISOR, _wrap_with_logger("supervisor", supervisor_node))
    workflow.add_node(AgentName.KNOWLEDGE_AGENT, _wrap_with_logger("knowledge_agent", knowledge_retrieval_node))
    workflow.add_node(AgentName.SALES_AGENT, _wrap_with_logger("sales_agent", sales_agent_node))
    workflow.add_node(AgentName.USER_AGENT, _wrap_with_logger("user_agent", user_agent_node))
    workflow.add_node(AgentName.PREDICTION_AGENT, _wrap_with_logger("prediction_agent", prediction_agent_node))
    workflow.add_node(AgentName.COMPETITIVE_AGENT, _wrap_with_logger("competitive_agent", competitive_agent_node))
    workflow.add_node(AgentName.CONTENT_AGENT, _wrap_with_logger("content_agent", content_agent_node))
    workflow.add_node(AgentName.ADVERTISING_AGENT, _wrap_with_logger("advertising_agent", advertising_agent_node))
    workflow.add_node(AgentName.RECOMMENDATION_AGENT, _wrap_with_logger("recommendation_agent", recommendation_agent_node))
    workflow.add_node(AgentName.STRATEGY_AGENT, _wrap_with_logger("strategy_agent", strategy_agent_node))
    workflow.add_node(AgentName.REPORT_GENERATOR, _wrap_with_logger("report_generator", report_generator_node))
    
    # 设置入口
    workflow.set_entry_point(AgentName.SUPERVISOR)
    
    # Supervisor → Knowledge Retrieval
    workflow.add_edge(AgentName.SUPERVISOR, AgentName.KNOWLEDGE_AGENT)
    
    # Knowledge Retrieval → 条件路由 → 业务Agent或ReportGenerator
    workflow.add_conditional_edges(
        AgentName.KNOWLEDGE_AGENT,
        route_after_knowledge,
        {
            AgentName.SALES_AGENT: AgentName.SALES_AGENT,
            AgentName.USER_AGENT: AgentName.USER_AGENT,
            AgentName.PREDICTION_AGENT: AgentName.PREDICTION_AGENT,
            AgentName.COMPETITIVE_AGENT: AgentName.COMPETITIVE_AGENT,
            AgentName.CONTENT_AGENT: AgentName.CONTENT_AGENT,
            AgentName.ADVERTISING_AGENT: AgentName.ADVERTISING_AGENT,
            AgentName.RECOMMENDATION_AGENT: AgentName.RECOMMENDATION_AGENT,
            AgentName.STRATEGY_AGENT: AgentName.STRATEGY_AGENT,
            AgentName.REPORT_GENERATOR: AgentName.REPORT_GENERATOR,
        }
    )
    
    # Sales Agent → 条件路由
    workflow.add_conditional_edges(
        AgentName.SALES_AGENT,
        lambda state: route_after_agent(state, AgentName.SALES_AGENT),
        {
            AgentName.USER_AGENT: AgentName.USER_AGENT,
            AgentName.PREDICTION_AGENT: AgentName.PREDICTION_AGENT,
            AgentName.COMPETITIVE_AGENT: AgentName.COMPETITIVE_AGENT,
            AgentName.CONTENT_AGENT: AgentName.CONTENT_AGENT,
            AgentName.ADVERTISING_AGENT: AgentName.ADVERTISING_AGENT,
            AgentName.RECOMMENDATION_AGENT: AgentName.RECOMMENDATION_AGENT,
            AgentName.STRATEGY_AGENT: AgentName.STRATEGY_AGENT,
            AgentName.REPORT_GENERATOR: AgentName.REPORT_GENERATOR,
        }
    )
    
    # User Agent → 条件路由
    workflow.add_conditional_edges(
        AgentName.USER_AGENT,
        lambda state: route_after_agent(state, AgentName.USER_AGENT),
        {
            AgentName.PREDICTION_AGENT: AgentName.PREDICTION_AGENT,
            AgentName.COMPETITIVE_AGENT: AgentName.COMPETITIVE_AGENT,
            AgentName.CONTENT_AGENT: AgentName.CONTENT_AGENT,
            AgentName.ADVERTISING_AGENT: AgentName.ADVERTISING_AGENT,
            AgentName.RECOMMENDATION_AGENT: AgentName.RECOMMENDATION_AGENT,
            AgentName.STRATEGY_AGENT: AgentName.STRATEGY_AGENT,
            AgentName.REPORT_GENERATOR: AgentName.REPORT_GENERATOR,
        }
    )
    
    # Prediction Agent → 条件路由
    workflow.add_conditional_edges(
        AgentName.PREDICTION_AGENT,
        lambda state: route_after_agent(state, AgentName.PREDICTION_AGENT),
        {
            AgentName.COMPETITIVE_AGENT: AgentName.COMPETITIVE_AGENT,
            AgentName.CONTENT_AGENT: AgentName.CONTENT_AGENT,
            AgentName.ADVERTISING_AGENT: AgentName.ADVERTISING_AGENT,
            AgentName.RECOMMENDATION_AGENT: AgentName.RECOMMENDATION_AGENT,
            AgentName.STRATEGY_AGENT: AgentName.STRATEGY_AGENT,
            AgentName.REPORT_GENERATOR: AgentName.REPORT_GENERATOR,
        }
    )
    
    # Competitive Agent → 条件路由
    workflow.add_conditional_edges(
        AgentName.COMPETITIVE_AGENT,
        lambda state: route_after_agent(state, AgentName.COMPETITIVE_AGENT),
        {
            AgentName.CONTENT_AGENT: AgentName.CONTENT_AGENT,
            AgentName.ADVERTISING_AGENT: AgentName.ADVERTISING_AGENT,
            AgentName.RECOMMENDATION_AGENT: AgentName.RECOMMENDATION_AGENT,
            AgentName.STRATEGY_AGENT: AgentName.STRATEGY_AGENT,
            AgentName.REPORT_GENERATOR: AgentName.REPORT_GENERATOR,
        }
    )
    
    # Content Agent → 条件路由
    workflow.add_conditional_edges(
        AgentName.CONTENT_AGENT,
        lambda state: route_after_agent(state, AgentName.CONTENT_AGENT),
        {
            AgentName.ADVERTISING_AGENT: AgentName.ADVERTISING_AGENT,
            AgentName.RECOMMENDATION_AGENT: AgentName.RECOMMENDATION_AGENT,
            AgentName.STRATEGY_AGENT: AgentName.STRATEGY_AGENT,
            AgentName.REPORT_GENERATOR: AgentName.REPORT_GENERATOR,
        }
    )
    
    # Advertising Agent → 条件路由
    workflow.add_conditional_edges(
        AgentName.ADVERTISING_AGENT,
        lambda state: route_after_agent(state, AgentName.ADVERTISING_AGENT),
        {
            AgentName.RECOMMENDATION_AGENT: AgentName.RECOMMENDATION_AGENT,
            AgentName.STRATEGY_AGENT: AgentName.STRATEGY_AGENT,
            AgentName.REPORT_GENERATOR: AgentName.REPORT_GENERATOR,
        }
    )
    
    # Recommendation Agent → 条件路由
    workflow.add_conditional_edges(
        AgentName.RECOMMENDATION_AGENT,
        lambda state: route_after_agent(state, AgentName.RECOMMENDATION_AGENT),
        {
            AgentName.STRATEGY_AGENT: AgentName.STRATEGY_AGENT,
            AgentName.REPORT_GENERATOR: AgentName.REPORT_GENERATOR,
        }
    )
    
    # Strategy Agent → ReportGenerator
    workflow.add_edge(AgentName.STRATEGY_AGENT, AgentName.REPORT_GENERATOR)
    
    # ReportGenerator → END
    workflow.add_edge(AgentName.REPORT_GENERATOR, END)
    
    # 编译图
    graph = workflow.compile()
    
    logger.info("[Graph] Multi-Agent工作流图创建成功（含竞品分析、内容营销、广告优化和预测引擎）")
    logger.info("[Graph] 节点: supervisor, knowledge_retrieval, sales_agent, user_agent, prediction_agent, competitive_agent, content_agent, advertising_agent, recommendation_agent, strategy_agent, report_generator")
    
    return graph


# 全局图实例
multi_agent_graph = create_multi_agent_graph()
