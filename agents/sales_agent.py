"""
Sales Analysis Agent - 销售分析专业Agent
负责销售数据深入分析，输出销售摘要、关键指标、问题诊断

输出结构:
{
    sales_summary: "",   # 销售摘要
    key_metrics: {},     # 关键指标
    problems: [],        # 发现的问题
    data_insights: []     # 数据洞察
}
"""

from typing import Any

from states.agent_state import AgentState, SalesResult
from services.sales_analysis_service import sales_analysis_service
from tools.excel_analysis_tool import excel_tool
from services.llm_service import llm_service
from app.logger import logger


def sales_agent_node(state: AgentState) -> AgentState:
    """
    Sales Agent 节点
    
    功能：
    1. 读取用户查询和数据文件
    2. 解析Excel数据（如果有上传）
    3. 执行销售分析
    4. 生成销售摘要和洞察
    
    Args:
        state: 当前AgentState
        
    Returns:
        更新后的AgentState，包含sales_result
    """
    logger.info("[SalesAgent] 开始执行销售分析...")
    
    try:
        user_query = state.get("user_query", "")
        file_content = state.get("file_content")
        file_name = state.get("file_name")
        
        # 1. 如果有上传的数据文件，解析并分析
        if file_content and file_name:
            logger.info(f"[SalesAgent] 解析上传的数据文件: {file_name}")
            excel_data = excel_tool.parse_excel(file_content, file_name)
            df = excel_data.dataframe
            
            if df is not None and len(df) > 0:
                # 执行销售分析
                report = sales_analysis_service.analyze(df)
                sales_result = _build_sales_result_from_report(report)
            else:
                sales_result = _generate_template_result(user_query, has_data=False)
        else:
            # 没有上传数据，基于查询生成分析框架
            sales_result = _generate_template_result(user_query, has_data=False)
        
        # 2. 尝试使用LLM增强结果
        enhanced_result = _enhance_with_llm(user_query, sales_result)
        if enhanced_result:
            sales_result = enhanced_result
        
        # 3. 更新状态
        agents_used = state.get("agents_used", [])
        if "sales_agent" not in agents_used:
            agents_used.append("sales_agent")
        
        logger.info(f"[SalesAgent] 销售分析完成: {len(sales_result.get('problems', []))}个问题, {len(sales_result.get('data_insights', []))}条洞察")
        
        return {
            **state,
            "sales_result": sales_result,
            "agents_used": agents_used,
        }
        
    except Exception as e:
        logger.error(f"[SalesAgent] 执行失败: {str(e)}")
        return {
            **state,
            "sales_result": {
                "sales_summary": f"销售分析执行失败: {str(e)}",
                "key_metrics": {},
                "problems": ["系统异常，请稍后重试"],
                "data_insights": [],
            },
        }


def _build_sales_result_from_report(report: dict) -> SalesResult:
    """从分析报告构建销售结果"""
    overview = report.get("overview", {})
    product = report.get("product", {})
    time_trend = report.get("time_trend", {})
    
    # 构建关键指标
    key_metrics = {
        "total_revenue": overview.get("total_revenue", 0),
        "total_orders": overview.get("total_orders", 0),
        "avg_order_value": overview.get("avg_order_value", 0),
        "total_quantity": overview.get("total_quantity", 0),
        "unique_products": overview.get("unique_products", 0),
    }
    
    # 识别问题
    problems = []
    for insight in time_trend.get("trend_insights", []):
        if "下降" in str(insight) or "下降" in str(insight):
            problems.append(f"销售趋势问题: {insight}")
    
    if len(problems) == 0 and overview.get("avg_order_value", 0) > 0:
        # 检查是否有异常
        if overview.get("avg_order_value", 0) < 100:
            problems.append("平均客单价偏低，需要提升单品价值")
    
    # 构建摘要
    top_product = ""
    if product.get("top_products"):
        top_product = f"，热销商品为{product['top_products'][0].get('商品名称', 'N/A')}"
    
    sales_summary = (
        f"本次分析涵盖 {key_metrics['total_orders']} 笔订单，"
        f"总销售额达 {key_metrics['total_revenue']:,.2f} 元，"
        f"平均客单价 {key_metrics['avg_order_value']:,.2f} 元{top_product}"
    )
    
    # 数据洞察
    data_insights = report.get("raw_insights", [])[:5]
    
    return {
        "sales_summary": sales_summary,
        "key_metrics": key_metrics,
        "problems": problems,
        "data_insights": data_insights,
    }


def _generate_template_result(user_query: str, has_data: bool) -> SalesResult:
    """生成模板结果（无数据时使用）"""
    if has_data:
        summary = "已完成销售数据分析，请查看详细指标。"
    else:
        summary = "未检测到上传的数据文件，建议提供销售数据Excel以获取详细分析。"
    
    return {
        "sales_summary": summary,
        "key_metrics": {
            "status": "pending_data",
            "message": "请上传销售数据文件以获取详细指标分析",
        },
        "problems": [
            "缺少数据文件，无法进行详细分析",
        ],
        "data_insights": [
            "建议：上传包含订单、商品、用户信息的Excel文件",
            "支持字段：订单ID、商品名称、销售价格、购买数量、订单金额、购买时间、地区",
        ],
    }


def _enhance_with_llm(user_query: str, sales_result: SalesResult) -> SalesResult | None:
    """使用LLM增强销售分析结果"""
    try:
        # 准备LLM输入
        prompt_data = f"""用户查询: {user_query}

销售分析结果:
- 摘要: {sales_result.get('sales_summary', '')}
- 关键指标: {json.dumps(sales_result.get('key_metrics', {}), ensure_ascii=False)}
- 问题: {', '.join(sales_result.get('problems', []))}
- 洞察: {', '.join(sales_result.get('data_insights', []))}

请生成更专业的销售分析摘要，不超过100字。"""
        
        # 调用LLM
        enhanced = llm_service.generate_report({
            "overview": {
                "summary_text": prompt_data,
                **sales_result.get("key_metrics", {}),
            },
            "time_trend": {"trend_insights": sales_result.get("data_insights", [])},
            "product": {"top_products": []},
            "user": {},
            "raw_insights": sales_result.get("data_insights", []),
        })
        
        if enhanced and enhanced.get("summary"):
            return {
                **sales_result,
                "sales_summary": enhanced["summary"],
            }
        
    except Exception as e:
        logger.warning(f"[SalesAgent] LLM增强失败: {str(e)}")
    
    return None


# 导入json用于LLM增强
import json
