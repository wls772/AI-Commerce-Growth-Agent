"""
Agent状态定义
多Agent协作的统一状态容器

状态流转：
用户输入 → Supervisor判断 → Agent执行 → 结果整合 → 最终报告
"""

from typing import TypedDict, Optional, Any


class AgentState(TypedDict, total=False):
    """
    多Agent协作状态定义（扩展版 - 含竞品分析+内容营销）
    
    字段分层：
    - 输入层: 用户原始输入
    - 决策层: Supervisor判断结果
    - 知识层: RAG检索结果
    - 执行层: 各Agent执行结果
    - 输出层: 最终整合报告
    - 错误层: 异常信息
    """

    # ==================== 输入层 ====================
    user_query: str
    file_name: Optional[str]
    file_content: Optional[bytes]
    session_id: Optional[str]
    target_product: Optional[str]  # 竞品分析目标商品
    target_market: Optional[str]   # 竞品分析目标市场
    content_product: Optional[str]  # 内容营销目标商品
    content_platform: Optional[str]  # 内容营销目标平台
    content_goal: Optional[str]     # 内容营销目标
    ad_platform: Optional[str]      # 广告投放平台
    ad_date_range: Optional[str]    # 广告分析时间范围
    ad_campaign: Optional[str]      # 广告活动名称
    tenant_id: Optional[str]       # 租户ID
    user_id: Optional[str]         # 用户ID
    trace_id: Optional[str]        # Trace ID
    experiment_id: Optional[str]   # 实验ID
    experiment_data: Optional[dict]  # 实验数据
    
    # ==================== 决策层 ====================
    task_type: str
    agents_to_call: list[str]
    agents_used: list[str]
    
    # ==================== 知识层 ====================
    # RAG检索到的企业知识上下文
    knowledge_context: str
    # 知识来源列表
    knowledge_sources: list[str]
    
    # ==================== 执行层 ====================
    sales_result: Optional[dict]
    user_result: Optional[dict]
    strategy_result: Optional[dict]
    competitive_result: Optional[dict]  # 竞品分析结果
    content_result: Optional[dict]  # 内容营销结果
    advertising_result: Optional[dict]  # 广告优化结果
    insight_result: Optional[dict]  # AI洞察结果
    prediction_result: Optional[dict]  # 预测分析结果
    recommendation_result: Optional[dict]  # 推荐策略结果
    experiment_result: Optional[dict]  # 实验优化结果
    
    # ==================== 输出层 ====================
    final_report: str
    report_summary: str
    
    # ==================== 错误层 ====================
    error: Optional[str]


# ==================== 任务类型常量 ====================

class TaskType:
    """任务类型常量"""
    SALES_ANALYSIS = "sales_analysis"
    USER_ANALYSIS = "user_analysis"
    GROWTH_STRATEGY = "growth_strategy"
    COMPETITIVE_ANALYSIS = "competitive_analysis"  # 竞品分析
    CONTENT_MARKETING = "content_marketing"  # 内容营销
    ADVERTISING_OPTIMIZATION = "advertising_optimization"  # 广告优化
    COMBINED = "combined"
    SALES_FORECAST = "sales_forecast"  # 销售预测
    CHURN_PREDICTION = "churn_prediction"  # 流失预测
    PRODUCT_GROWTH = "product_growth"  # 商品增长预测
    EXPERIMENT_ANALYSIS = "experiment_analysis"  # 实验分析


class AgentName:
    """Agent名称常量"""
    SUPERVISOR = "supervisor"
    KNOWLEDGE_AGENT = "knowledge_retrieval"
    SALES_AGENT = "sales_agent"
    USER_AGENT = "user_agent"
    STRATEGY_AGENT = "strategy_agent"
    COMPETITIVE_AGENT = "competitive_agent"  # 竞品分析Agent
    CONTENT_AGENT = "content_agent"  # 内容营销Agent
    ADVERTISING_AGENT = "advertising_agent"  # 广告优化Agent
    PREDICTION_AGENT = "prediction_agent"  # 预测Agent
    RECOMMENDATION_AGENT = "recommendation_agent"  # 推荐Agent
    EXPERIMENT_OPTIMIZER = "experiment_optimizer"  # 实验优化器
    REPORT_GENERATOR = "report_generator"


# ==================== 各Agent输出结构定义 ====================

class SalesResult(TypedDict, total=False):
    """销售分析结果结构"""
    sales_summary: str          # 销售摘要
    key_metrics: dict           # 关键指标
    problems: list[str]         # 发现的问题
    data_insights: list[str]     # 数据洞察


class UserResult(TypedDict, total=False):
    """用户分析结果结构"""
    user_profile: str           # 用户画像
    user_segments: dict         # 用户分层
    user_insights: list[str]    # 用户洞察


class StrategyResult(TypedDict, total=False):
    """增长策略结果结构"""
    strategy_summary: str       # 策略摘要
    recommendations: list[str]  # 增长建议
    action_plan: list[dict]     # 行动计划


class CompetitiveResult(TypedDict, total=False):
    """竞品分析结果结构"""
    competitive_summary: str     # 竞品分析摘要
    competitors: list[dict]      # 竞品列表
    price_analysis: dict         # 价格分析
    feature_analysis: dict       # 卖点分析
    review_analysis: dict        # 用户反馈分析
    opportunities: list[str]     # 市场机会
    threats: list[str]           # 竞争威胁


class ContentResult(TypedDict, total=False):
    """内容营销结果结构"""
    content_summary: str         # 内容生成摘要
    titles: list[dict]           # 标题列表 [{title, version, keywords, search_volume}]
    detail_pages: list[dict]     # 商品详情页 [{structure, content}]
    xiaohongshu: dict            # 小红书内容 {titles: [], posts: []}
    video_scripts: list[dict]    # 短视频脚本 [{duration, scenes, cta}]
    ad_copy: list[dict]          # 广告文案 [{platform, headline, description, cta}]
    content_score: dict          # 内容评分 {relevance, marketing_power, conversion_potential, keyword_coverage}
    recommendations: list[str]   # 内容优化建议


class AdvertisingResult(TypedDict, total=False):
    """广告优化结果结构"""
    advertising_summary: str     # 广告分析摘要
    ad_metrics: dict             # 广告关键指标 {ctr, cpc, cvr, cpa, roi, ...}
    health_status: dict          # 广告健康度 {status, score, problems: []}
    campaign_analysis: list[dict]  # 活动分析 [{campaign, status, roi, problem}]
    material_analysis: dict      # 素材效果分析 {top_materials, low_performers, insights}
    budget_optimization: dict    # 预算优化方案 {increase: [], decrease: [], total_change}
    audience_suggestions: list[str]  # 人群优化建议
    optimization_suggestions: list[str]  # 综合优化建议
    strategy: str                # 广告优化策略


# ==================== 初始化状态工厂 ====================

def create_initial_state(
    user_query: str,
    file_name: Optional[str] = None,
    file_content: Optional[bytes] = None,
    session_id: Optional[str] = None,
    target_product: Optional[str] = None,
    target_market: Optional[str] = None,
    content_product: Optional[str] = None,
    content_platform: Optional[str] = None,
    content_goal: Optional[str] = None,
    ad_platform: Optional[str] = None,
    ad_date_range: Optional[str] = None,
    ad_campaign: Optional[str] = None,
) -> AgentState:
    """
    创建初始状态（扩展版 - 支持竞品分析+内容营销+广告优化）
    
    Args:
        user_query: 用户查询
        file_name: 上传的文件名（可选）
        file_content: 文件内容（可选）
        session_id: 会话ID（可选）
        target_product: 竞品分析目标商品（可选）
        target_market: 竞品分析目标市场（可选）
        content_product: 内容营销目标商品（可选）
        content_platform: 内容营销目标平台（可选）
        content_goal: 内容营销目标（可选）
        ad_platform: 广告投放平台（可选）
        ad_date_range: 广告分析时间范围（可选）
        ad_campaign: 广告活动名称（可选）
        
    Returns:
        初始AgentState
    """
    return {
        "user_query": user_query,
        "file_name": file_name,
        "file_content": file_content,
        "session_id": session_id,
        "target_product": target_product,
        "target_market": target_market,
        "content_product": content_product,
        "content_platform": content_platform,
        "content_goal": content_goal,
        "ad_platform": ad_platform,
        "ad_date_range": ad_date_range,
        "ad_campaign": ad_campaign,
        "task_type": "",
        "agents_to_call": [],
        "agents_used": [],
        "knowledge_context": "",
        "knowledge_sources": [],
        "sales_result": None,
        "user_result": None,
        "strategy_result": None,
        "competitive_result": None,
        "content_result": None,
        "advertising_result": None,
        "final_report": "",
        "report_summary": "",
        "error": None,
    }
