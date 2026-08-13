"""
Supervisor Agent - 监督/调度Agent
负责理解用户意图，选择并调度专业Agent

核心能力：
1. 意图识别：通过关键词+LLM判断任务类型
2. 任务分发：决定调用哪些专业Agent
3. 支持组合任务：多个Agent协作
"""

from typing import Any

from states.agent_state import (
    AgentState,
    TaskType,
    AgentName,
)
from app.logger import logger


# ==================== 意图关键词映射 ====================
# 核心关键词：各意图独有的业务术语

INTENT_KEYWORDS = {
    TaskType.SALES_ANALYSIS: [
        "销售", "销量", "销售额", "订单", "业绩", "营收",
        "销售数据", "销售情况", "销售分析", "销售下降", "销售增长",
        "销售报表", "销售报告",
    ],
    TaskType.USER_ANALYSIS: [
        "用户", "客户", "会员", "画像", "人群", "群体",
        "复购", "购买频率", "消费习惯", "用户分析", "用户画像",
        "用户行为", "活跃", "留存",
    ],
    TaskType.GROWTH_STRATEGY: [
        "提升", "增长", "优化", "策略", "方案", "建议",
        "如何", "怎么办", "改进", "提高",
        "增长策略", "运营策略", "营销策略", "推广", "广告",
        "转化", "ROI", "投入产出",
    ],
    TaskType.COMPETITIVE_ANALYSIS: [
        "竞品", "竞争", "对比", "市场分析", "行业分析",
        "竞品分析", "竞争情况", "市场竞争", "竞品对比",
        "对手", "同行", "市场份额", "市场研究",
        "价格对比", "卖点对比", "竞品调研",
    ],
    TaskType.CONTENT_MARKETING: [
        "内容", "文案", "营销", "推广方案", "标题", "详情页",
        "小红书", "种草", "笔记", "脚本", "广告文案",
        "内容营销", "内容生成", "文案撰写", "标题优化",
        "详情页设计", "短视频脚本", "信息流广告",
        "618", "双11", "大促", "爆款",
    ],
    TaskType.ADVERTISING_OPTIMIZATION: [
        "广告", "投放", "ROI", "CTR", "CVR", "CPC", "CPA",
        "广告效果", "广告优化", "广告分析", "投放优化",
        "广告数据", "投放效果", "广告诊断", "广告账户",
        "计划", "单元", "创意", "素材",
        "出价", "预算", "消耗", "花费",
        "千次展示", "点击成本", "转化成本",
    ],
    TaskType.SALES_FORECAST: [
        "销售预测", "预测销售", "预测GMV", "预测销量", "销售趋势预测",
        "预测", "趋势预测", "未来销售",
        "预计", "预期", "销售趋势",
        "增长预测", "业绩预测", "预测增长",
    ],
    TaskType.CHURN_PREDICTION: [
        "流失预测", "流失风险", "流失概率", "用户流失预测",
        "流失", "召回", "用户流失", "客户流失",
        "沉默用户", "流失分析", "用户风险", "高风险用户",
    ],
    TaskType.PRODUCT_GROWTH: [
        "爆款潜力", "潜力商品", "增长机会", "商品预测",
        "爆款", "重点推广", "热销商品", "增长商品",
        "趋势商品", "潜力爆款", "爆款预测",
    ],
}

# 通用辅助关键词（仅用于加强权重，不作为主判断依据）
GENERAL_KEYWORDS = ["分析", "统计", "数据", "报表", "报告", "趋势", "变化", "top", "排名"]

# 组合任务触发关键词
COMBINED_KEYWORDS = [
    "为什么", "原因", "问题", "分析原因",
    "下降原因", "存在问题", "怎么回事",
]


def identify_intent(user_query: str) -> tuple[str, list[str]]:
    """
    识别用户意图，判断任务类型和需要调用的Agent
    
    Args:
        user_query: 用户查询文本
        
    Returns:
        (任务类型, 需要调用的Agent列表)
    """
    query_lower = user_query.lower()
    
    # 1. 检查是否需要组合任务
    if _check_combined_intent(query_lower):
        return _resolve_combined_task(query_lower)
    
    # 2. 单一意图识别
    scores = {}
    for task_type, keywords in INTENT_KEYWORDS.items():
        score = _calculate_intent_score(query_lower, keywords)
        scores[task_type] = score
    
    # 3. 选择得分最高的意图
    if scores:
        # 预测类型的关键词（用于优先匹配）
        prediction_types = {TaskType.SALES_FORECAST, TaskType.CHURN_PREDICTION, TaskType.PRODUCT_GROWTH}
        prediction_boost_keywords = ["预测", "流失", "召回", "爆款", "潜力"]
        
        # 检查是否包含预测触发词
        has_prediction_keyword = any(kw in query_lower for kw in prediction_boost_keywords)
        
        if has_prediction_keyword:
            # 给预测类型额外加权
            for ptype in prediction_types:
                if scores.get(ptype, 0) > 0:
                    scores[ptype] += 5  # 预测类型额外+5（确保超过基础分析分）
        
        best_task = max(scores, key=scores.get)
        if scores[best_task] > 0:
            # 平局决胜：预测类型优先
            best_score = scores[best_task]
            tied_prediction_types = [
                pt for pt in prediction_types 
                if scores.get(pt, 0) == best_score
            ]
            if tied_prediction_types:
                best_task = tied_prediction_types[0]
            agent_map = {
                TaskType.SALES_ANALYSIS: AgentName.SALES_AGENT,
                TaskType.USER_ANALYSIS: AgentName.USER_AGENT,
                TaskType.GROWTH_STRATEGY: AgentName.STRATEGY_AGENT,
                TaskType.COMPETITIVE_ANALYSIS: AgentName.COMPETITIVE_AGENT,
                TaskType.CONTENT_MARKETING: AgentName.CONTENT_AGENT,
                TaskType.ADVERTISING_OPTIMIZATION: AgentName.ADVERTISING_AGENT,
                TaskType.SALES_FORECAST: AgentName.PREDICTION_AGENT,
                TaskType.CHURN_PREDICTION: AgentName.PREDICTION_AGENT,
                TaskType.PRODUCT_GROWTH: AgentName.PREDICTION_AGENT,
            }
            return best_task, [agent_map[best_task]]
    
    # 4. 默认返回销售分析
    logger.warning(f"无法识别意图，默认返回sales_analysis: {user_query}")
    return TaskType.SALES_ANALYSIS, [AgentName.SALES_AGENT]


def _check_combined_intent(query: str) -> bool:
    """检查是否为组合任务"""
    # 1. 检查组合触发关键词（明确的组合意图）
    for keyword in COMBINED_KEYWORDS:
        if keyword in query:
            return True
    
    # 2. 检查是否同时包含"分析原因"和"解决问题"的意图
    has_cause_analysis = any(kw in query for kw in ["为什么", "原因", "怎么回事"])
    has_solution = any(kw in query for kw in ["如何", "怎么办", "怎么", "改进", "提升", "优化"])
    
    if has_cause_analysis and has_solution:
        return True
    
    # 3. 检查是否为"分析对象+怎么办"模式
    # 如："用户复购率低怎么办" -> 需要分析用户 + 提供策略
    problem_indicators = ["低", "差", "少", "下降", "不足", "不好"]
    solution_requests = ["怎么办", "如何", "怎么", "有什么办法", "建议"]
    
    has_problem = any(kw in query for kw in problem_indicators)
    has_solution_req = any(kw in query for kw in solution_requests)
    
    if has_problem and has_solution_req:
        # 检查是否包含业务分析对象
        has_business_context = any(
            kw in query 
            for kw in ["销售", "用户", "客户", "销量", "复购", "转化", "订单"]
        )
        if has_business_context:
            return True
    
    # 4. 检查是否匹配了多种任务类型的强核心关键词
    strong_keywords_map = {
        TaskType.SALES_ANALYSIS: ["销售数据", "销售情况", "销售分析", "销售下降", "销售增长", "销售额"],
        TaskType.USER_ANALYSIS: ["用户画像", "用户分析", "用户行为", "复购", "会员"],
        TaskType.GROWTH_STRATEGY: ["增长策略", "运营策略", "营销策略", "ROI", "转化率"],
    }
    
    matched_strong_types = 0
    for task_type, strong_kw in strong_keywords_map.items():
        if any(kw in query for kw in strong_kw):
            matched_strong_types += 1
    
    # 只有匹配2种及以上强核心意图才判定为组合任务
    return matched_strong_types >= 2


def _resolve_combined_task(query: str) -> tuple[str, list[str]]:
    """解析组合任务，决定需要调用哪些Agent"""
    agents_to_call = []
    
    # 检查各任务类型的相关性
    for task_type, keywords in INTENT_KEYWORDS.items():
        if any(kw in query for kw in keywords):
            agent_map = {
                TaskType.SALES_ANALYSIS: AgentName.SALES_AGENT,
                TaskType.USER_ANALYSIS: AgentName.USER_AGENT,
                TaskType.GROWTH_STRATEGY: AgentName.STRATEGY_AGENT,
                TaskType.COMPETITIVE_ANALYSIS: AgentName.COMPETITIVE_AGENT,
                TaskType.CONTENT_MARKETING: AgentName.CONTENT_AGENT,
                TaskType.ADVERTISING_OPTIMIZATION: AgentName.ADVERTISING_AGENT,
                TaskType.SALES_FORECAST: AgentName.PREDICTION_AGENT,
                TaskType.CHURN_PREDICTION: AgentName.PREDICTION_AGENT,
                TaskType.PRODUCT_GROWTH: AgentName.PREDICTION_AGENT,
            }
            agents_to_call.append(agent_map[task_type])
    
    # 如果没有明确匹配，默认调用销售+策略
    if not agents_to_call:
        agents_to_call = [AgentName.SALES_AGENT, AgentName.STRATEGY_AGENT]
        return TaskType.COMBINED, agents_to_call
    
    # 如果只匹配到一个，也添加策略Agent
    if len(agents_to_call) == 1:
        agents_to_call.append(AgentName.STRATEGY_AGENT)
    
    return TaskType.COMBINED, agents_to_call


def _calculate_intent_score(query: str, keywords: list[str]) -> int:
    """计算意图匹配得分，核心关键词权重更高"""
    score = 0
    for keyword in keywords:
        if keyword in query:
            # 核心关键词（2字以上）权重更高
            if len(keyword) >= 3:
                score += 3  # 长关键词 +3
            elif len(keyword) == 2:
                score += 2  # 双字词 +2
            else:
                score += 1  # 单字 +1
    return score


def supervisor_node(state: AgentState) -> AgentState:
    """
    Supervisor Agent 节点
    
    功能：
    1. 读取用户查询
    2. 识别任务类型
    3. 决定调用哪些Agent
    4. 更新状态
    
    Args:
        state: 当前AgentState
        
    Returns:
        更新后的AgentState
    """
    logger.info("[Supervisor] 执行意图识别...")
    
    try:
        user_query = state.get("user_query", "")
        
        if not user_query:
            return {
                **state,
                "error": "用户查询为空",
                "task_type": TaskType.SALES_ANALYSIS,
                "agents_to_call": [AgentName.SALES_AGENT],
            }
        
        # 执行意图识别
        task_type, agents_to_call = identify_intent(user_query)
        
        logger.info(f"[Supervisor] 任务类型: {task_type}")
        logger.info(f"[Supervisor] 调用Agent: {agents_to_call}")
        
        # 更新状态
        new_agents_used = state.get("agents_used", [])
        new_agents_used.append(AgentName.SUPERVISOR)
        
        return {
            **state,
            "task_type": task_type,
            "agents_to_call": agents_to_call,
            "agents_used": new_agents_used,
        }
        
    except Exception as e:
        logger.error(f"[Supervisor] 执行失败: {str(e)}")
        return {
            **state,
            "error": f"Supervisor执行失败: {str(e)}",
            "task_type": TaskType.SALES_ANALYSIS,
            "agents_to_call": [AgentName.SALES_AGENT],
        }


def should_call_sales_agent(state: AgentState) -> bool:
    """判断是否需要调用Sales Agent"""
    return AgentName.SALES_AGENT in state.get("agents_to_call", [])


def should_call_user_agent(state: AgentState) -> bool:
    """判断是否需要调用User Agent"""
    return AgentName.USER_AGENT in state.get("agents_to_call", [])


def should_call_strategy_agent(state: AgentState) -> bool:
    """判断是否需要调用Strategy Agent"""
    return AgentName.STRATEGY_AGENT in state.get("agents_to_call", [])


def should_call_competitive_agent(state: AgentState) -> bool:
    """判断是否需要调用Competitive Agent"""
    return AgentName.COMPETITIVE_AGENT in state.get("agents_to_call", [])


def should_call_content_agent(state: AgentState) -> bool:
    """判断是否需要调用Content Agent"""
    return AgentName.CONTENT_AGENT in state.get("agents_to_call", [])


def should_call_advertising_agent(state: AgentState) -> bool:
    """判断是否需要调用Advertising Agent"""
    return AgentName.ADVERTISING_AGENT in state.get("agents_to_call", [])


def should_call_prediction_agent(state: AgentState) -> bool:
    """判断是否需要调用Prediction Agent"""
    return AgentName.PREDICTION_AGENT in state.get("agents_to_call", [])


def should_call_recommendation_agent(state: AgentState) -> bool:
    """判断是否需要调用Recommendation Agent"""
    return AgentName.RECOMMENDATION_AGENT in state.get("agents_to_call", [])


def has_remaining_agents(state: AgentState) -> bool:
    """判断是否还有未执行的Agent"""
    agents_to_call = state.get("agents_to_call", [])
    agents_used = state.get("agents_used", [])
    remaining = [a for a in agents_to_call if a not in agents_used]
    return len(remaining) > 0


def get_next_agent(state: AgentState) -> str:
    """获取下一个需要执行的Agent"""
    agents_to_call = state.get("agents_to_call", [])
    agents_used = state.get("agents_used", [])
    for agent in agents_to_call:
        if agent not in agents_used:
            return agent
    return AgentName.REPORT_GENERATOR
