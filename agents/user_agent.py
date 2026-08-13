"""
User Analysis Agent - 用户分析专业Agent
负责用户画像、行为分析、分层分析

输出结构:
{
    user_profile: "",      # 用户画像描述
    user_segments: {},     # 用户分层数据
    user_insights: []      # 用户洞察列表
}
"""

from typing import Any
import json

from states.agent_state import AgentState, UserResult
from tools.excel_analysis_tool import excel_tool
from services.sales_analysis_service import sales_analysis_service
from app.logger import logger


def user_agent_node(state: AgentState) -> AgentState:
    """
    User Agent 节点
    
    功能：
    1. 读取用户查询和数据文件
    2. 分析用户行为数据
    3. 生成用户画像和分层
    4. 输出用户洞察
    
    Args:
        state: 当前AgentState
        
    Returns:
        更新后的AgentState，包含user_result
    """
    logger.info("[UserAgent] 开始执行用户分析...")
    
    try:
        user_query = state.get("user_query", "")
        file_content = state.get("file_content")
        file_name = state.get("file_name")
        
        # 1. 如果有上传的数据文件，解析并分析用户数据
        if file_content and file_name:
            logger.info(f"[UserAgent] 解析上传的数据文件: {file_name}")
            excel_data = excel_tool.parse_excel(file_content, file_name)
            df = excel_data.dataframe
            
            if df is not None and len(df) > 0:
                user_result = _analyze_users_from_data(df)
            else:
                user_result = _generate_template_result(user_query)
        else:
            # 没有上传数据，生成分析框架
            user_result = _generate_template_result(user_query)
        
        # 2. 更新状态
        agents_used = state.get("agents_used", [])
        if "user_agent" not in agents_used:
            agents_used.append("user_agent")
        
        logger.info(f"[UserAgent] 用户分析完成: {user_result.get('user_profile', '')[:50]}...")
        
        return {
            **state,
            "user_result": user_result,
            "agents_used": agents_used,
        }
        
    except Exception as e:
        logger.error(f"[UserAgent] 执行失败: {str(e)}")
        return {
            **state,
            "user_result": {
                "user_profile": f"用户分析执行失败: {str(e)}",
                "user_segments": {},
                "user_insights": ["系统异常，请稍后重试"],
            },
        }


def _analyze_users_from_data(df) -> UserResult:
    """从数据中分析用户特征"""
    # 1. 用户基础统计
    total_users = int(df["用户ID"].nunique()) if "用户ID" in df.columns else 0
    total_orders = int(df["订单ID"].nunique()) if "订单ID" in df.columns else 0
    
    # 2. 复购分析
    if "用户ID" in df.columns and "订单ID" in df.columns:
        user_orders = df.groupby("用户ID")["订单ID"].nunique()
        repeat_users = int((user_orders > 1).sum())
        repeat_rate = repeat_users / total_users * 100 if total_users > 0 else 0
    else:
        repeat_users = 0
        repeat_rate = 0
    
    # 3. 用户分层
    if "用户ID" in df.columns and "订单金额" in df.columns:
        user_spending = df.groupby("用户ID")["订单金额"].sum().sort_values(ascending=False)
        if len(user_spending) > 0:
            high_value_threshold = user_spending.quantile(0.75)
            low_value_threshold = user_spending.quantile(0.25)
            
            user_segments = {
                "high_value_users": int((user_spending >= high_value_threshold).sum()),
                "normal_users": int(
                    ((user_spending >= low_value_threshold) & 
                     (user_spending < high_value_threshold)).sum()
                ),
                "low_value_users": int((user_spending < low_value_threshold).sum()),
                "total_users": total_users,
                "avg_repeat_rate": f"{repeat_rate:.1f}%",
            }
        else:
            user_segments = {"total_users": total_users}
    else:
        user_segments = {"total_users": total_users}
    
    # 4. 地区分布
    if "地区" in df.columns:
        region_dist = df.groupby("地区")["用户ID"].nunique().sort_values(ascending=False)
        top_regions = [
            {"region": region, "user_count": int(count)}
            for region, count in region_dist.head(5).items()
        ]
        user_segments["top_regions"] = top_regions
    
    # 5. 生成用户画像
    user_profile = f"共有{total_users}位用户，其中{repeat_users}位为复购用户，复购率{repeat_rate:.1f}%"
    
    # 6. 生成洞察
    user_insights = []
    
    if repeat_rate < 30:
        user_insights.append(f"复购率较低({repeat_rate:.1f}%)，建议加强客户留存策略")
    elif repeat_rate >= 50:
        user_insights.append(f"复购率良好({repeat_rate:.1f}%)，用户忠诚度较高")
    
    if user_segments.get("high_value_users", 0) > 0:
        hv_count = user_segments["high_value_users"]
        user_insights.append(f"高价值用户{hv_count}位，占比{hv_count/total_users*100:.1f}%")
    
    if "top_regions" in user_segments and len(user_segments["top_regions"]) > 0:
        top_region = user_segments["top_regions"][0]
        user_insights.append(f"核心区域：{top_region['region']}，用户{top_region['user_count']}人")
    
    if len(user_insights) == 0:
        user_insights.append("数据量有限，建议提供更多数据以获取深入洞察")
    
    return {
        "user_profile": user_profile,
        "user_segments": user_segments,
        "user_insights": user_insights,
    }


def _generate_template_result(user_query: str) -> UserResult:
    """生成模板结果"""
    return {
        "user_profile": "未检测到上传的数据文件，建议提供用户购买数据以生成详细用户画像。",
        "user_segments": {
            "status": "pending_data",
            "message": "请上传包含用户信息的数据文件",
        },
        "user_insights": [
            "建议：上传包含用户ID、订单金额、地区等信息的Excel文件",
            "可分析内容：用户画像、复购率、用户分层、地区分布",
        ],
    }
