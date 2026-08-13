"""
销售数据分析Agent - LangGraph工作流
定义Agent的执行流程和节点
"""

from typing import Any

from langgraph.graph import StateGraph, END

from agents.state import AgentState
from tools.excel_analysis_tool import excel_tool
from services.sales_analysis_service import sales_analysis_service
from services.llm_service import llm_service
from app.logger import logger


def load_excel_node(state: AgentState) -> AgentState:
    """
    节点1: 加载Excel文件
    
    功能：验证并解析上传的Excel文件
    """
    logger.info("[Agent] 执行节点: load_excel")
    
    try:
        file_name = state.get("file_name", "unknown.xlsx")
        file_content = state.get("file_content")
        
        if not file_content:
            return {**state, "error": "文件内容为空"}
        
        # 验证文件
        is_valid, msg = excel_tool.validate_file(file_name, len(file_content))
        if not is_valid:
            return {**state, "error": f"文件验证失败: {msg}"}
        
        # 解析Excel
        excel_data = excel_tool.parse_excel(file_content, file_name)
        
        return {
            **state,
            "excel_data": excel_data,
            "dataframe": excel_data.dataframe,
        }
        
    except Exception as e:
        logger.error(f"[Agent] load_excel 失败: {str(e)}")
        return {**state, "error": f"Excel加载失败: {str(e)}"}


def analyze_data_node(state: AgentState) -> AgentState:
    """
    节点2: 执行数据分析
    
    功能：对加载的数据进行多维度分析
    """
    logger.info("[Agent] 执行节点: analyze_data")
    
    try:
        df = state.get("dataframe")
        if df is None or df.empty:
            return {**state, "error": "数据为空，无法分析"}
        
        # 执行分析
        report = sales_analysis_service.analyze(df)
        
        # 转换为字典便于序列化
        report_dict = {
            "overview": {
                "total_revenue": report.overview.total_revenue,
                "total_orders": report.overview.total_orders,
                "avg_order_value": report.overview.avg_order_value,
                "total_quantity": report.overview.total_quantity,
                "unique_products": report.overview.unique_products,
                "summary_text": report.overview.summary_text,
            },
            "time_trend": {
                "daily_trend": report.time_trend.daily_trend[-30:],  # 最近30天
                "monthly_trend": report.time_trend.monthly_trend,
                "trend_insights": report.time_trend.trend_insights,
            },
            "product": {
                "top_products": report.product.top_products,
                "low_products": report.product.low_products,
                "potential_products": report.product.potential_products,
                "category_analysis": report.product.category_analysis,
                "product_insights": report.product.product_insights,
            },
            "user": {
                "total_users": report.user.total_users,
                "repeat_users": report.user.repeat_users,
                "repeat_rate": report.user.repeat_rate,
                "user_segments": report.user.user_segments,
                "region_distribution": report.user.region_distribution,
                "user_insights": report.user.user_insights,
            },
            "raw_insights": report.raw_insights,
        }
        
        return {
            **state,
            "analysis_report": report_dict,
        }
        
    except Exception as e:
        logger.error(f"[Agent] analyze_data 失败: {str(e)}")
        return {**state, "error": f"数据分析失败: {str(e)}"}


def generate_report_node(state: AgentState) -> AgentState:
    """
    节点3: 生成分析报告
    
    功能：基于分析结果，优先使用LLM生成智能报告，失败时降级到模板
    """
    logger.info("[Agent] 执行节点: generate_report")
    
    try:
        report = state.get("analysis_report")
        if not report:
            return {**state, "error": "分析报告为空"}
        
        # 优先尝试LLM生成
        logger.info("[Agent] 尝试使用LLM生成报告...")
        llm_result = llm_service.generate_report(report)
        
        if llm_result:
            logger.info("[Agent] LLM报告生成成功")
            return {
                **state,
                "summary": llm_result.get("summary", ""),
                "analysis_text": llm_result.get("analysis", ""),
                "recommendations": llm_result.get("recommendations", ""),
            }
        
        # LLM失败，降级到模板生成
        logger.warning("[Agent] LLM生成失败，使用模板降级")
        summary = _generate_summary(report)
        analysis_text = _generate_analysis_text(report)
        recommendations = _generate_recommendations(report)
        
        return {
            **state,
            "summary": summary,
            "analysis_text": analysis_text,
            "recommendations": recommendations,
        }
        
    except Exception as e:
        logger.error(f"[Agent] generate_report 失败: {str(e)}")
        return {**state, "error": f"报告生成失败: {str(e)}"}


def _generate_summary(report: dict) -> str:
    """生成报告摘要"""
    overview = report.get("overview", {})
    insights = report.get("raw_insights", [])
    
    summary_parts = [f"📊 销售数据分析报告摘要\n"]
    
    if overview.get("summary_text"):
        summary_parts.append(overview["summary_text"])
    
    summary_parts.append(f"\n📌 核心发现：")
    for i, insight in enumerate(insights[:3], 1):
        summary_parts.append(f"  {i}. {insight}")
    
    return "\n".join(summary_parts)


def _generate_analysis_text(report: dict) -> str:
    """生成详细分析文本"""
    analysis_parts = ["📈 详细分析报告\n"]
    
    # 销售概览
    overview = report.get("overview", {})
    analysis_parts.append("【销售概览】")
    analysis_parts.append(f"  • 总销售额：{overview.get('total_revenue', 0):,.2f} 元")
    analysis_parts.append(f"  • 订单数量：{overview.get('total_orders', 0)} 笔")
    analysis_parts.append(f"  • 平均客单价：{overview.get('avg_order_value', 0):,.2f} 元")
    analysis_parts.append(f"  • 商品种类：{overview.get('unique_products', 0)} 种")
    
    # 趋势分析
    trend = report.get("time_trend", {})
    analysis_parts.append("\n【趋势分析】")
    for insight in trend.get("trend_insights", [])[:5]:
        analysis_parts.append(f"  • {insight}")
    
    # 商品分析
    product = report.get("product", {})
    analysis_parts.append("\n【商品分析】")
    analysis_parts.append(" 热销商品 TOP5：")
    for i, p in enumerate(product.get("top_products", [])[:5], 1):
        analysis_parts.append(
            f"    {i}. {p['商品名称']}: {p['销售额']:,.2f} 元"
        )
    
    # 分类分析
    analysis_parts.append("\n 品类占比：")
    for cat in product.get("category_analysis", [])[:4]:
        analysis_parts.append(
            f"    • {cat['分类']}: {cat['占比']:.1f}%"
        )
    
    # 用户分析
    user = report.get("user", {})
    analysis_parts.append("\n【用户分析】")
    analysis_parts.append(f"  • 总用户数：{user.get('total_users', 0)} 人")
    analysis_parts.append(f"  • 复购用户：{user.get('repeat_users', 0)} 人")
    analysis_parts.append(f"  • 复购率：{user.get('repeat_rate', 0):.1f}%")
    
    # 地区分布
    analysis_parts.append("\n 地区分布 TOP5：")
    for r in user.get("region_distribution", [])[:5]:
        analysis_parts.append(
            f"    • {r['地区']}: {r['销售额']:,.2f} 元 ({r['占比']:.1f}%)"
        )
    
    return "\n".join(analysis_parts)


def _generate_recommendations(report: dict) -> str:
    """生成运营建议"""
    recommendations = ["💡 运营建议\n"]
    
    product = report.get("product", {})
    user = report.get("user", {})
    trend = report.get("time_trend", {})
    
    # 基于商品分析的建议
    top_products = product.get("top_products", [])
    low_products = product.get("low_products", [])
    potential = product.get("potential_products", [])
    
    if top_products:
        recommendations.append("【商品策略】")
        recommendations.append(f"  ✓ 加大热销商品「{top_products[0]['商品名称']}」的库存投入")
    
    if potential:
        recommendations.append(f"  → 重点推广潜力商品「{potential[0]['商品名称']}」，具备增长空间")
    
    if low_products:
        recommendations.append(f"  ⚠️ 关注低销量商品，考虑促销或清仓策略")
    
    # 基于用户分析的建议
    repeat_rate = user.get("repeat_rate", 0)
    if repeat_rate < 30:
        recommendations.append("\n【用户运营】")
        recommendations.append("  ⚠️ 复购率偏低，建议加强会员体系和客户留存策略")
    else:
        recommendations.append("\n【用户运营】")
        recommendations.append("  ✓ 复购率良好，可进一步提升用户忠诚度")
    
    # 基于趋势分析的建议
    trend_insights = trend.get("trend_insights", [])
    declining = any("下降" in str(i) or "下降" in str(i) for i in trend_insights)
    if declining:
        recommendations.append("\n【销售趋势】")
        recommendations.append("  ⚠️ 近期销售出现下滑，建议分析原因并调整营销策略")
    
    # 通用建议
    recommendations.append("\n【通用建议】")
    recommendations.append("  1. 优化广告投放策略，聚焦高转化渠道")
    recommendations.append("  2. 根据地区分布，制定区域化运营策略")
    recommendations.append("  3. 建立销售监控看板，及时发现异常波动")
    recommendations.append("  4. 定期分析用户行为，优化产品组合")
    
    return "\n".join(recommendations)


def error_handler_node(state: AgentState) -> AgentState:
    """
    错误处理节点
    
    功能：处理执行过程中的错误
    """
    error = state.get("error", "未知错误")
    logger.error(f"[Agent] 错误处理: {error}")
    
    return {
        **state,
        "summary": f"❌ 处理失败",
        "analysis_text": f"执行过程中发生错误: {error}",
        "recommendations": "请检查数据格式后重试",
    }


def should_continue(state: AgentState) -> str:
    """
    条件路由：判断是否继续执行
    
    Returns:
        "continue" 或 "error"
    """
    if state.get("error"):
        return "error"
    return "continue"


def create_sales_agent() -> Any:
    """
    创建销售数据分析Agent
    
    Returns:
        编译后的LangGraph Agent
    """
    # 创建状态图
    workflow = StateGraph(AgentState)
    
    # 添加节点
    workflow.add_node("load_excel", load_excel_node)
    workflow.add_node("analyze_data", analyze_data_node)
    workflow.add_node("generate_report", generate_report_node)
    workflow.add_node("error_handler", error_handler_node)
    
    # 设置入口点
    workflow.set_entry_point("load_excel")
    
    # 添加条件边
    workflow.add_conditional_edges(
        "load_excel",
        should_continue,
        {
            "continue": "analyze_data",
            "error": "error_handler",
        }
    )
    
    workflow.add_conditional_edges(
        "analyze_data",
        should_continue,
        {
            "continue": "generate_report",
            "error": "error_handler",
        }
    )
    
    workflow.add_conditional_edges(
        "generate_report",
        should_continue,
        {
            "continue": END,
            "error": "error_handler",
        }
    )
    
    # 错误处理节点指向结束
    workflow.add_edge("error_handler", END)
    
    # 编译图
    agent = workflow.compile()
    
    logger.info("[Agent] 销售数据分析Agent创建成功")
    return agent


# 全局Agent实例
sales_agent = create_sales_agent()
