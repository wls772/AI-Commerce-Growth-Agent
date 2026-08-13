"""
智能分析API接口 - 多Agent协作分析
支持：文本查询 + 可选的数据文件上传 + 会话记忆
"""

import time
import uuid
import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from agents.graph import multi_agent_graph
from states.agent_state import create_initial_state, AgentState
from knowledge.memory import conversation_memory
from app.logger import logger


router = APIRouter()


class ChatRequest(BaseModel):
    """智能分析请求"""
    user_query: str
    file_name: Optional[str] = None
    has_file: bool = False
    session_id: Optional[str] = None  # 会话ID，用于会话记忆关联
    # 内容营销参数
    content_product: Optional[str] = None  # 内容营销目标商品
    content_platform: Optional[str] = None  # 内容营销目标平台
    content_goal: Optional[str] = None  # 内容营销目标
    # 广告优化参数
    ad_platform: Optional[str] = None  # 广告投放平台
    ad_date_range: Optional[str] = None  # 广告分析时间范围
    ad_campaign: Optional[str] = None  # 广告活动名称


class AgentExecutionInfo(BaseModel):
    """Agent执行信息"""
    agent_name: str
    status: str
    duration_ms: int = 0


class ChatResponse(BaseModel):
    """智能分析响应"""
    task_type: str
    agents_used: list[str]
    execution_time_ms: int
    final_report: str
    report_summary: str
    sales_result: Optional[dict] = None
    user_result: Optional[dict] = None
    strategy_result: Optional[dict] = None
    competitive_result: Optional[dict] = None
    content_result: Optional[dict] = None  # 内容营销结果
    advertising_result: Optional[dict] = None  # 广告优化结果
    execution_log: list[AgentExecutionInfo] = []


class ErrorResponse(BaseModel):
    """错误响应"""
    detail: str
    error_code: str = "PROCESSING_ERROR"


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="智能分析对话",
    description="发送用户需求，AI Agent自动理解意图并调度专业Agent进行分析，支持会话记忆",
    responses={
        400: {"model": ErrorResponse, "description": "请求参数错误"},
        500: {"model": ErrorResponse, "description": "服务器内部错误"},
    }
)
async def chat_with_agents(request: ChatRequest) -> ChatResponse:
    """
    智能分析接口（支持会话记忆）

    功能：
    1. 接收用户查询和可选的会话ID
    2. 通过Supervisor Agent理解意图
    3. 调度专业Agent（销售/用户/策略）
    4. 整合企业知识和会话历史
    5. 生成报告并保存到会话记忆

    请求格式：
    - user_query: 用户需求文本
    - session_id: 可选的会话ID，用于关联历史

    响应格式：
    - task_type: 任务类型
    - agents_used: 使用的Agent列表
    - execution_time_ms: 执行耗时
    - final_report: 最终报告
    - report_summary: 报告摘要
    """
    logger.info(
        f"[ChatAPI] 接收到分析请求: {request.user_query[:50]}..., "
        f"session={request.session_id or 'new'}"
    )

    if not request.user_query or not request.user_query.strip():
        raise HTTPException(
            status_code=400,
            detail="用户查询不能为空"
        )

    try:
        start_time = time.time()

        # 1. 生成或使用会话ID
        session_id = request.session_id or str(uuid.uuid4())
        
        # 2. 创建初始状态（含会话ID、内容营销和广告优化参数）
        initial_state = create_initial_state(
            user_query=request.user_query.strip(),
            file_name=request.file_name,
            session_id=session_id,
            content_product=request.content_product,
            content_platform=request.content_platform,
            content_goal=request.content_goal,
            ad_platform=request.ad_platform,
            ad_date_range=request.ad_date_range,
            ad_campaign=request.ad_campaign,
        )

        # 3. 执行多Agent工作流
        logger.info(f"[ChatAPI] 启动多Agent工作流: session={session_id}")
        result_state = multi_agent_graph.invoke(initial_state)

        # 4. 构建执行日志
        agents_used = result_state.get("agents_used", [])
        execution_log = _build_execution_log(agents_used)

        # 5. 检查执行结果
        if result_state.get("error"):
            logger.error(f"[ChatAPI] Agent执行出错: {result_state['error']}")
            raise HTTPException(
                status_code=500,
                detail=f"Agent执行失败: {result_state['error']}"
            )

        # 6. 计算耗时
        execution_time_ms = int((time.time() - start_time) * 1000)

        # 7. 构建响应
        response = ChatResponse(
            task_type=result_state.get("task_type", "unknown"),
            agents_used=agents_used,
            execution_time_ms=execution_time_ms,
            final_report=result_state.get("final_report", "报告生成失败"),
            report_summary=result_state.get("report_summary", ""),
            sales_result=result_state.get("sales_result"),
            user_result=result_state.get("user_result"),
            strategy_result=result_state.get("strategy_result"),
            competitive_result=result_state.get("competitive_result"),
            content_result=result_state.get("content_result"),
            advertising_result=result_state.get("advertising_result"),
            execution_log=execution_log,
        )

        logger.info(
            f"[ChatAPI] 分析完成: 耗时{execution_time_ms}ms, "
            f"调用{len(agents_used)}个Agent, session={session_id}"
        )

        return response

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"[ChatAPI] 处理请求时发生异常: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"服务器内部错误: {str(e)}"
        )


@router.post(
    "/mcp-analysis",
    response_model=ChatResponse,
    summary="MCP实时数据分析",
    description="通过MCP Gateway直接获取电商平台数据进行分析，无需上传文件",
)
async def mcp_analysis(request: ChatRequest) -> ChatResponse:
    """
    MCP实时数据分析接口

    当用户查询涉及电商平台数据时，自动调用 MCP Gateway
    获取真实平台数据（淘宝/京东等）进行分析
    """
    logger.info(f"[MCP Analysis] 请求: {request.user_query[:50]}")

    if not request.user_query:
        raise HTTPException(status_code=400, detail="用户查询不能为空")

    try:
        from services.agent_mcp_adapter import get_agent_mcp_adapter

        adapter = get_agent_mcp_adapter()
        start_time = time.time()

        # 智能路由到对应的MCP分析场景
        mcp_result = await adapter.smart_route(
            user_query=request.user_query,
        )

        # 构建分析结果
        analysis_result = mcp_result.get("analysis_result", {})
        matched_scene = mcp_result.get("matched_scene", "unknown")
        used_tools = mcp_result.get("used_tools", [])

        # 生成报告
        final_report = _build_mcp_report(request.user_query, matched_scene, analysis_result)
        report_summary = _build_mcp_summary(matched_scene, analysis_result)

        execution_time_ms = int((time.time() - start_time) * 1000)

        response = ChatResponse(
            task_type=matched_scene,
            agents_used=["mcp_gateway"] + used_tools,
            execution_time_ms=execution_time_ms,
            final_report=final_report,
            report_summary=report_summary,
            sales_result=_extract_sales_result(analysis_result),
            competitive_result=_extract_competitive_result(analysis_result),
            advertising_result=_extract_ad_result(analysis_result),
            execution_log=[
                AgentExecutionInfo(
                    agent_name="mcp_gateway",
                    status="success",
                    duration_ms=execution_time_ms,
                )
            ],
        )

        logger.info(f"[MCP Analysis] 完成: scene={matched_scene}, tools={used_tools}")
        return response

    except Exception as e:
        logger.error(f"[MCP Analysis] 错误: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"MCP分析失败: {str(e)}")


def _build_mcp_report(query: str, scene: str, result: dict) -> str:
    """构建MCP分析报告"""
    lines = []
    lines.append("=" * 50)
    lines.append("🚀 MCP 实时数据分析报告")
    lines.append("=" * 50)
    lines.append(f"\n📝 用户需求: {query}")
    lines.append(f"🏷️ 分析场景: {scene}")
    lines.append(f"🕐 分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")

    if scene == "sales_decline_analysis":
        trend = result.get("trend", {})
        causes = result.get("possible_causes", [])
        evidence = result.get("evidence", {})
        recommendations = result.get("recommendations", [])

        lines.append("-" * 40)
        lines.append("📊 销量趋势分析")
        lines.append("-" * 40)
        lines.append(f"\n• 订单量: {trend.get('order_count', 0)}")
        lines.append(f"• GMV: ¥{trend.get('gmv', 0):.2f}")
        lines.append(f"• 趋势: {trend.get('direction', 'stable')}")
        lines.append(f"• 分析周期: {trend.get('period_days', 0)} 天")

        if causes:
            lines.append("\n⚠️ 可能原因:")
            for c in causes:
                lines.append(f"  • {c}")

        if recommendations:
            lines.append("\n💡 优化建议:")
            for r in recommendations:
                lines.append(f"  • {r}")

    elif scene == "competitor_price_analysis":
        comps = result.get("competitors", [])
        price_comp = result.get("price_comparison", {})
        recommendations = result.get("recommendations", [])

        lines.append("-" * 40)
        lines.append("🔍 竞品价格分析")
        lines.append("-" * 40)
        lines.append(f"\n• 竞品数量: {len(comps)}")
        lines.append(f"• 均价: ¥{price_comp.get('avg', 0):.2f}")
        lines.append(f"• 价格区间: ¥{price_comp.get('min', 0)} - ¥{price_comp.get('max', 0)}")

        by_platform = result.get("by_platform", {})
        if by_platform:
            lines.append("\n📱 各平台对比:")
            for platform, data in by_platform.items():
                lines.append(f"  • {platform}: {data.get('count', 0)}个商品, 均价¥{data.get('avg_price', 0):.2f}")

        if recommendations:
            lines.append("\n💡 建议:")
            for r in recommendations:
                lines.append(f"  • {r}")

    elif scene == "ad_budget_optimization":
        perf = result.get("current_performance", {})
        budget_rec = result.get("budget_recommendations", {})
        recommendations = result.get("recommendations", [])

        lines.append("-" * 40)
        lines.append("📈 广告预算优化")
        lines.append("-" * 40)
        lines.append(f"\n• 总消耗: ¥{perf.get('total_spend', 0):.2f}")
        lines.append(f"• 总收入: ¥{perf.get('total_revenue', 0):.2f}")
        lines.append(f"• ROI: {perf.get('total_roi', 0):.2f}")
        lines.append(f"• CTR: {perf.get('total_ctr', 0):.2f}%")

        change = budget_rec.get("suggested_budget_change", "maintain")
        change_pct = budget_rec.get("suggested_change_pct", 0)
        lines.append(f"\n💰 预算建议: {change} ({change_pct:+.0f}%)")

        if recommendations:
            lines.append("\n💡 优化建议:")
            for r in recommendations:
                lines.append(f"  • {r}")

    else:
        # 通用结果
        lines.append("-" * 40)
        lines.append("📦 数据查询结果")
        lines.append("-" * 40)
        if isinstance(result, dict) and result.get("result"):
            data = result["result"]
            if isinstance(data, dict) and "products" in data:
                products = data["products"][:5]
                lines.append("\n找到商品:")
                for p in products:
                    lines.append(f"  • {p.get('name', '')} - ¥{p.get('price', 0)}")
            else:
                lines.append(f"\n{json.dumps(data, ensure_ascii=False, indent=2)[:500]}")

    return "\n".join(lines)


def _build_mcp_summary(scene: str, result: dict) -> str:
    """构建MCP分析摘要"""
    scene_names = {
        "sales_decline_analysis": "销量下降分析",
        "competitor_price_analysis": "竞品价格分析",
        "ad_budget_optimization": "广告预算优化",
        "product_search": "商品搜索",
    }
    name = scene_names.get(scene, scene)

    if scene == "sales_decline_analysis":
        trend = result.get("trend", {})
        return f"{name}: 订单{trend.get('order_count', 0)}个, GMV¥{trend.get('gmv', 0):.0f}"
    elif scene == "competitor_price_analysis":
        comps = result.get("competitors", [])
        return f"{name}: {len(comps)}个竞品"
    elif scene == "ad_budget_optimization":
        perf = result.get("current_performance", {})
        return f"{name}: ROI {perf.get('total_roi', 0):.2f}"
    return f"{name} 完成"


def _extract_sales_result(result: dict) -> Optional[dict]:
    """提取销售分析结果"""
    if "trend" in result and "evidence" in result:
        return {
            "sales_summary": f"分析发现{len(result.get('possible_causes', []))}个可能原因",
            "key_metrics": result.get("trend", {}),
            "problems": result.get("possible_causes", []),
            "data_insights": result.get("recommendations", []),
        }
    return None


def _extract_competitive_result(result: dict) -> Optional[dict]:
    """提取竞品分析结果"""
    if "competitors" in result:
        return {
            "competitors_count": len(result.get("competitors", [])),
            "price_comparison": result.get("price_comparison", {}),
            "recommendations": result.get("recommendations", []),
        }
    return None


def _extract_ad_result(result: dict) -> Optional[dict]:
    """提取广告分析结果"""
    if "current_performance" in result:
        return {
            "performance": result.get("current_performance", {}),
            "budget_recommendations": result.get("budget_recommendations", {}),
            "recommendations": result.get("recommendations", []),
        }
    return None


@router.post(
    "/quick-analysis",
    response_model=ChatResponse,
    summary="快速分析",
    description="快速分析接口，适用于简单查询场景",
)
async def quick_analysis(request: ChatRequest) -> ChatResponse:
    """
    快速分析接口

    与chat接口类似，但优化了执行路径，
    适用于明确的单一任务查询
    """
    logger.info(f"[QuickAPI] 接收到快速分析请求: {request.user_query}")

    if not request.user_query or not request.user_query.strip():
        raise HTTPException(
            status_code=400,
            detail="用户查询不能为空"
        )

    try:
        start_time = time.time()

        initial_state = create_initial_state(
            user_query=request.user_query.strip(),
            file_name=request.file_name,
        )

        result_state = multi_agent_graph.invoke(initial_state)

        agents_used = result_state.get("agents_used", [])
        execution_log = _build_execution_log(agents_used)
        execution_time_ms = int((time.time() - start_time) * 1000)

        response = ChatResponse(
            task_type=result_state.get("task_type", "unknown"),
            agents_used=agents_used,
            execution_time_ms=execution_time_ms,
            final_report=result_state.get("final_report", ""),
            report_summary=result_state.get("report_summary", ""),
            sales_result=result_state.get("sales_result"),
            user_result=result_state.get("user_result"),
            strategy_result=result_state.get("strategy_result"),
            competitive_result=result_state.get("competitive_result"),
            content_result=result_state.get("content_result"),
            advertising_result=result_state.get("advertising_result"),
            execution_log=execution_log,
        )

        return response

    except Exception as e:
        logger.error(f"[QuickAPI] 处理请求时发生异常: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"快速分析失败: {str(e)}"
        )


# ==================== 竞品分析API ====================

class CompetitorAnalyzeRequest(BaseModel):
    """竞品分析请求"""
    product: str
    market: Optional[str] = "中国"
    max_competitors: int = 5


class CompetitorAnalyzeResponse(BaseModel):
    """竞品分析响应"""
    success: bool
    product: str
    market: str
    competitors_count: int
    summary: str
    opportunities: list[str]
    threats: list[str]
    competitive_result: dict
    execution_time_ms: int


@router.post(
    "/competitor/analyze",
    response_model=CompetitorAnalyzeResponse,
    summary="竞品分析",
    description="指定目标商品进行竞品分析，返回竞品列表、价格策略、卖点对比、用户反馈和市场机会",
)
async def analyze_competitors(request: CompetitorAnalyzeRequest) -> CompetitorAnalyzeResponse:
    """
    竞品分析专用接口
    
    Args:
        request: 竞品分析请求，包含商品名称和市场
        
    Returns:
        竞品分析结果
    """
    logger.info(f"[CompetitorAPI] 开始竞品分析: product={request.product}, market={request.market}")
    
    if not request.product or not request.product.strip():
        raise HTTPException(status_code=400, detail="商品名称不能为空")
    
    try:
        start_time = time.time()
        
        initial_state = create_initial_state(
            user_query=f"分析{request.product}的竞品情况",
            target_product=request.product.strip(),
            target_market=request.market.strip(),
        )
        
        result_state = multi_agent_graph.invoke(initial_state)
        
        competitive_result = result_state.get("competitive_result", {})
        
        if not competitive_result:
            raise HTTPException(status_code=500, detail="竞品分析执行失败")
        
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        response = CompetitorAnalyzeResponse(
            success=True,
            product=request.product,
            market=request.market,
            competitors_count=len(competitive_result.get("competitors", [])),
            summary=competitive_result.get("competitive_summary", ""),
            opportunities=competitive_result.get("opportunities", []),
            threats=competitive_result.get("threats", []),
            competitive_result=competitive_result,
            execution_time_ms=execution_time_ms,
        )
        
        logger.info(f"[CompetitorAPI] 竞品分析完成: {response.competitors_count}个竞品, {execution_time_ms}ms")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[CompetitorAPI] 竞品分析失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"竞品分析失败: {str(e)}")


# ==================== 内容营销API ====================

class ContentGenerateRequest(BaseModel):
    """内容生成请求"""
    product: str
    platform: Optional[str] = "淘宝"
    goal: Optional[str] = "日常推广"
    brand_tone: Optional[str] = ""
    selling_points: Optional[list[str]] = []
    target_user: Optional[str] = ""
    title_count: int = 5
    generate_xiaohongshu: bool = True
    generate_detail_page: bool = True


class ContentGenerateResponse(BaseModel):
    """内容生成响应"""
    success: bool
    product: str
    platform: str
    content_summary: str
    titles: list[dict]
    detail_pages: list[dict]
    xiaohongshu: dict
    content_score: dict
    recommendations: list[str]
    execution_time_ms: int


@router.post(
    "/content/generate",
    response_model=ContentGenerateResponse,
    summary="内容生成",
    description="根据商品信息生成营销内容，包括标题、详情页、小红书笔记等",
)
async def generate_content(request: ContentGenerateRequest) -> ContentGenerateResponse:
    """
    内容生成专用接口
    
    Args:
        request: 内容生成请求，包含商品、平台、营销目标等
        
    Returns:
        生成的营销内容
    """
    logger.info(
        f"[ContentAPI] 开始内容生成: product={request.product}, "
        f"platform={request.platform}, goal={request.goal}"
    )
    
    if not request.product or not request.product.strip():
        raise HTTPException(status_code=400, detail="商品名称不能为空")
    
    try:
        start_time = time.time()
        
        # 构建用户查询
        user_query = f"为{request.product}生成{request.platform}平台的{request.goal}内容"
        
        # 创建初始状态
        initial_state = create_initial_state(
            user_query=user_query,
            content_product=request.product.strip(),
            content_platform=request.platform.strip(),
            content_goal=request.goal.strip(),
        )
        
        # 设置额外参数到状态中
        initial_state["content_brand_tone"] = request.brand_tone
        initial_state["content_selling_points"] = request.selling_points
        initial_state["content_target_user"] = request.target_user
        initial_state["content_title_count"] = request.title_count
        initial_state["content_generate_xiaohongshu"] = request.generate_xiaohongshu
        initial_state["content_generate_detail_page"] = request.generate_detail_page
        
        # 执行多Agent工作流
        result_state = multi_agent_graph.invoke(initial_state)
        
        content_result = result_state.get("content_result", {})
        
        if not content_result:
            raise HTTPException(status_code=500, detail="内容生成执行失败")
        
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        response = ContentGenerateResponse(
            success=True,
            product=request.product,
            platform=request.platform,
            content_summary=content_result.get("content_summary", ""),
            titles=content_result.get("titles", []),
            detail_pages=content_result.get("detail_pages", []),
            xiaohongshu=content_result.get("xiaohongshu", {}),
            content_score=content_result.get("content_score", {}),
            recommendations=content_result.get("recommendations", []),
            execution_time_ms=execution_time_ms,
        )
        
        logger.info(
            f"[ContentAPI] 内容生成完成: {len(response.titles)}个标题, "
            f"{len(response.xiaohongshu.get('posts', []))}篇小红书, {execution_time_ms}ms"
        )
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[ContentAPI] 内容生成失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"内容生成失败: {str(e)}")


@router.get("/supported-tasks", summary="获取支持的任务类型")
async def get_supported_tasks():
    """获取系统支持的任务类型和Agent信息"""
    return {
        "task_types": [
            {
                "type": "sales_analysis",
                "name": "销售分析",
                "description": "分析销售数据，包括销售额、订单量、商品排名等",
                "keywords": ["销售", "销量", "销售额", "订单", "业绩"],
            },
            {
                "type": "user_analysis",
                "name": "用户分析",
                "description": "用户画像、行为分析、分层分析",
                "keywords": ["用户", "客户", "复购", "画像", "留存"],
            },
            {
                "type": "competitive_analysis",
                "name": "竞品分析",
                "description": "市场竞争分析、竞品对比、价格策略、卖点分析",
                "keywords": ["竞品", "竞争", "对比", "市场分析", "竞品分析"],
            },
            {
                "type": "content_marketing",
                "name": "内容营销",
                "description": "生成营销内容，包括标题、详情页、小红书笔记、短视频脚本等",
                "keywords": ["内容", "文案", "营销", "推广方案", "标题", "小红书", "种草", "脚本"],
            },
            {
                "type": "growth_strategy",
                "name": "增长策略",
                "description": "生成增长建议和可执行的行动计划",
                "keywords": ["提升", "增长", "优化", "策略", "ROI"],
            },
            {
                "type": "combined",
                "name": "综合分析",
                "description": "多Agent协作，提供端到端的分析和策略",
                "keywords": ["为什么", "原因", "怎么办", "如何提升"],
            },
        ],
        "agents": [
            {
                "name": "supervisor",
                "description": "意图识别和任务调度",
            },
            {
                "name": "sales_agent",
                "description": "销售数据深入分析",
            },
            {
                "name": "user_agent",
                "description": "用户画像和行为分析",
            },
            {
                "name": "competitive_agent",
                "description": "竞品情报和市场竞争分析",
            },
            {
                "name": "content_agent",
                "description": "内容营销生成（标题、详情页、小红书等）",
            },
            {
                "name": "strategy_agent",
                "description": "增长策略生成",
            },
            {
                "name": "report_generator",
                "description": "最终报告整合",
            },
        ],
    }


def _build_execution_log(agents_used: list[str]) -> list[AgentExecutionInfo]:
    """构建执行日志"""
    agent_map = {
        "supervisor": "意图识别与任务调度",
        "sales_agent": "销售数据分析",
        "user_agent": "用户行为分析",
        "competitive_agent": "竞品情报分析",
        "content_agent": "内容营销生成",
        "strategy_agent": "增长策略制定",
        "report_generator": "报告生成",
        "knowledge_retrieval": "知识检索",
    }

    log = []
    for agent in agents_used:
        agent_name = agent_map.get(agent, agent)
        log.append(AgentExecutionInfo(
            agent_name=agent_name,
            status="completed",
            duration_ms=0,
        ))

    return log


# ==================== 会话记忆API ====================

@router.get(
    "/memory/{session_id}",
    summary="获取会话历史",
    description="获取指定会话的历史交互记录",
)
async def get_session_memory(
    session_id: str,
    limit: int = 10,
):
    """
    获取会话历史记录
    
    Args:
        session_id: 会话ID
        limit: 返回条数，默认10条
        
    Returns:
        会话历史，包含交互记录和上下文摘要
    """
    try:
        history = conversation_memory.get_session_history(
            session_id=session_id,
            limit=limit,
            include_context=True,
        )
        return {
            "success": True,
            "data": history,
        }
    except Exception as e:
        logger.error(f"[MemoryAPI] 获取会话历史失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取会话历史失败: {str(e)}"
        )


@router.get(
    "/memory/search",
    summary="搜索相关历史",
    description="基于查询内容搜索相关的历史交互记录",
)
async def search_memory(
    query: str,
    task_type: Optional[str] = None,
    limit: int = 5,
):
    """
    搜索相关历史记录
    
    Args:
        query: 查询内容
        task_type: 任务类型过滤
        limit: 返回条数，默认5条
        
    Returns:
        相关历史记录列表
    """
    try:
        results = conversation_memory.get_relevant_history(
            user_query=query,
            task_type=task_type,
            limit=limit,
        )
        return {
            "success": True,
            "query": query,
            "results_count": len(results),
            "results": results,
        }
    except Exception as e:
        logger.error(f"[MemoryAPI] 搜索历史失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"搜索历史失败: {str(e)}"
        )


@router.delete(
    "/memory/{session_id}",
    summary="清理会话记忆",
    description="清理指定会话的缓存记忆",
)
async def clear_session_memory(session_id: str):
    """
    清理会话缓存
    
    注意：仅清理内存缓存，不删除数据库记录
    
    Args:
        session_id: 会话ID
    """
    try:
        conversation_memory.clear_session_cache(session_id)
        return {
            "success": True,
            "message": f"会话 {session_id} 的缓存已清理",
        }
    except Exception as e:
        logger.error(f"[MemoryAPI] 清理缓存失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"清理缓存失败: {str(e)}"
        )


@router.get(
    "/memory/stats",
    summary="获取记忆统计",
    description="获取会话记忆的统计信息",
)
async def get_memory_stats():
    """获取会话记忆统计信息"""
    try:
        stats = conversation_memory.get_memory_stats()
        return {
            "success": True,
            "stats": stats,
        }
    except Exception as e:
        logger.error(f"[MemoryAPI] 获取统计失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"获取统计失败: {str(e)}"
        )


# ==================== 广告优化API ====================

class AdvertisingAnalyzeRequest(BaseModel):
    """广告优化分析请求"""
    ad_platform: Optional[str] = None  # 广告投放平台 (淘宝/京东/拼多多/抖音)
    ad_date_range: Optional[str] = None  # 时间范围 (最近7天/最近30天/自定义)
    ad_campaign: Optional[str] = None  # 广告活动名称
    user_query: Optional[str] = None  # 额外的分析需求描述
    session_id: Optional[str] = None  # 会话ID


class AdvertisingAnalyzeResponse(BaseModel):
    """广告优化分析响应"""
    success: bool
    summary: str
    health_status: dict
    ad_metrics: dict
    campaign_analysis: list
    material_analysis: dict
    budget_optimization: dict
    audience_suggestions: list
    optimization_suggestions: list
    strategy: str
    execution_time_ms: int
    session_id: str


@router.post(
    "/advertising/analyze",
    response_model=AdvertisingAnalyzeResponse,
    summary="广告优化分析",
    description="分析广告投放效果，提供健康度诊断、预算优化、素材分析和人群建议",
)
async def analyze_advertising(request: AdvertisingAnalyzeRequest) -> AdvertisingAnalyzeResponse:
    """
    广告优化分析接口
    
    功能：
    1. 分析广告关键指标（CTR/CVR/CPA/ROI）
    2. 诊断广告健康度
    3. 分析活动和素材表现
    4. 生成预算优化方案
    5. 提供人群和优化建议
    
    使用场景：
    - 分析指定平台的广告效果
    - 诊断广告账户健康状况
    - 获取预算调整建议
    - 了解素材表现差异
    """
    logger.info(
        f"[AdAPI] 广告分析请求: platform={request.ad_platform}, "
        f"range={request.ad_date_range}, campaign={request.ad_campaign}"
    )
    
    try:
        start_time = time.time()
        session_id = request.session_id or str(uuid.uuid4())
        
        # 构建用户查询
        query_parts = [request.user_query] if request.user_query else ["广告投放效果分析"]
        if request.ad_platform:
            query_parts.append(f"{request.ad_platform}")
        if request.ad_date_range:
            query_parts.append(request.ad_date_range)
        if request.ad_campaign:
            query_parts.append(request.ad_campaign)
        
        user_query = " ".join(query_parts)
        
        # 创建初始状态
        initial_state = create_initial_state(
            user_query=user_query,
            session_id=session_id,
            ad_platform=request.ad_platform,
            ad_date_range=request.ad_date_range,
            ad_campaign=request.ad_campaign,
        )
        
        # 执行工作流
        result_state = multi_agent_graph.invoke(initial_state)
        
        # 获取广告结果
        advertising_result = result_state.get("advertising_result", {})
        
        if not advertising_result:
            raise HTTPException(
                status_code=500,
                detail="广告分析执行失败"
            )
        
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        # 构建响应
        response = AdvertisingAnalyzeResponse(
            success=True,
            summary=advertising_result.get("advertising_summary", ""),
            health_status=advertising_result.get("health_status", {}),
            ad_metrics=advertising_result.get("ad_metrics", {}),
            campaign_analysis=advertising_result.get("campaign_analysis", []),
            material_analysis=advertising_result.get("material_analysis", {}),
            budget_optimization=advertising_result.get("budget_optimization", {}),
            audience_suggestions=advertising_result.get("audience_suggestions", []),
            optimization_suggestions=advertising_result.get("optimization_suggestions", []),
            strategy=advertising_result.get("strategy", ""),
            execution_time_ms=execution_time_ms,
            session_id=session_id,
        )
        
        logger.info(
            f"[AdAPI] 分析完成: 耗时{execution_time_ms}ms, "
            f"健康度={response.health_status.get('status', 'unknown')}"
        )
        
        return response
        
    except Exception as e:
        logger.error(f"[AdAPI] 处理请求时发生异常: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"广告分析失败: {str(e)}"
        )


@router.get(
    "/advertising/platforms",
    summary="获取支持的广告平台",
    description="获取系统支持的广告投放平台列表",
)
async def get_advertising_platforms():
    """获取支持的广告平台列表"""
    return {
        "platforms": [
            {"code": "taobao", "name": "淘宝/天猫", "status": "active"},
            {"code": "jd", "name": "京东", "status": "active"},
            {"code": "pdd", "name": "拼多多", "status": "active"},
            {"code": "douyin", "name": "抖音", "status": "active"},
            {"code": "xiaohongshu", "name": "小红书", "status": "active"},
        ],
        "message": "支持的广告平台列表",
    }


@router.get(
    "/advertising/health-benchmarks",
    summary="获取广告健康度基准",
    description="获取各行业广告效果基准指标",
)
async def get_health_benchmarks():
    """获取广告健康度基准指标"""
    return {
        "benchmarks": {
            "ctr": {"excellent": 4.0, "normal": 2.0, "warning": 1.0},
            "cvr": {"excellent": 3.0, "normal": 1.5, "warning": 0.5},
            "roi": {"excellent": 300, "normal": 150, "warning": 80},
            "cpc": {"excellent": 1.0, "normal": 2.0, "warning": 5.0},
            "cpa": {"excellent": 20, "normal": 50, "warning": 100},
        },
        "description": "广告健康度评估基准值，数值越高越好(CTR/CVR/ROI)或越低越好(CPC/CPA)",
    }
