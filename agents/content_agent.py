"""
Content Marketing Agent - 内容营销Agent

职责：根据商品信息、用户画像、品牌知识、竞品数据生成营销内容

核心能力：
1. 商品标题生成（多版本+关键词分析）
2. 商品详情页生成（痛点-方案结构）
3. 小红书内容生成（多风格）
4. 短视频脚本生成（多时长）
5. 广告文案生成（多平台）
6. 内容评分与优化建议

输出结构:
{
    content_summary: "",
    titles: [],
    detail_pages: [],
    xiaohongshu: {titles: [], posts: []},
    video_scripts: [],
    ad_copy: [],
    content_score: {},
    recommendations: []
}
"""

from typing import Any
from datetime import datetime

from states.agent_state import AgentState, AgentName
from tools.content_generator_tool import content_generator_tool
from tools.keyword_analysis_tool import keyword_analysis_tool
from tools.content_score_tool import content_score_tool
from app.logger import logger


def content_agent_node(state: AgentState) -> dict[str, Any]:
    """
    Content Agent 节点
    
    功能：
    1. 解析目标商品、平台、营销目标
    2. 查询品牌/商品/竞品知识
    3. 生成各类营销内容
    4. 评分并优化
    5. 返回结构化内容结果
    
    Args:
        state: 当前AgentState
        
    Returns:
        更新后的状态字段
    """
    logger.info("[ContentAgent] 开始执行内容营销...")
    
    try:
        user_query = state.get("user_query", "")
        product = state.get("content_product") or state.get("target_product", "")
        platform = state.get("content_platform", "")
        goal = state.get("content_goal", "")
        agents_used = state.get("agents_used", [])
        knowledge_context = state.get("knowledge_context", "")
        competitive_result = state.get("competitive_result", {})
        user_result = state.get("user_result", {})
        
        # 1. 解析参数
        if not product:
            product = _extract_product(user_query)
        
        if not product:
            logger.warning("[ContentAgent] 未能确定目标商品")
            return _build_error_result(state, "未能确定内容营销的商品目标")
        
        if not platform:
            platform = _extract_platform(user_query)
        
        if not goal:
            goal = _extract_goal(user_query)
        
        logger.info(
            f"[ContentAgent] 参数: product='{product}', platform='{platform}', goal='{goal}'"
        )
        
        # 2. 提取知识增强信息
        brand_tone = _extract_brand_tone(knowledge_context)
        selling_points = _extract_selling_points(product, knowledge_context, competitive_result)
        target_user = _extract_target_user(knowledge_context, user_result)
        pain_points = _extract_pain_points(knowledge_context, competitive_result)
        differentiation = _extract_differentiation(competitive_result, knowledge_context)
        category = _detect_category(product)
        
        # 3. 关键词分析
        keyword_analysis = keyword_analysis_tool.analyze_keywords(
            product=product,
            category=category,
            platform=platform,
            selling_points=selling_points,
        )
        
        # 4. 生成内容
        titles_result = _generate_titles_batch(
            product, platform, brand_tone, selling_points, target_user, goal
        )
        
        detail_result = _generate_detail_page_batch(
            product, platform, brand_tone, selling_points,
            target_user, pain_points, differentiation
        )
        
        xiaohongshu_result = _generate_xiaohongshu_batch(
            product, brand_tone, selling_points, target_user, goal, differentiation
        )
        
        # 5. 生成摘要
        content_summary = _generate_content_summary(
            product, platform, goal, titles_result, xiaohongshu_result, keyword_analysis
        )
        
        # 6. 内容评分
        all_content_text = _combine_content_text(
            titles_result, detail_result, xiaohongshu_result
        )
        content_score = content_score_tool.score_content(
            content=all_content_text,
            product=product,
            platform=platform or "通用",
            selling_points=selling_points,
        )
        recommendations = content_score_tool.generate_suggestions(
            content_score, all_content_text, product, platform or "通用"
        )
        
        logger.info(
            f"[ContentAgent] 内容生成完成: "
            f"{len(titles_result['titles'])}个标题, "
            f"{len(xiaohongshu_result.get('posts', []))}篇小红书, "
            f"综合评分{content_score.overall_score}"
        )
        
        return {
            "content_result": {
                "content_summary": content_summary,
                "titles": titles_result["titles"],
                "detail_pages": [detail_result] if detail_result else [],
                "xiaohongshu": xiaohongshu_result,
                "video_scripts": [],  # 后续扩展
                "ad_copy": [],  # 后续扩展
                "content_score": {
                    "relevance": content_score.relevance,
                    "marketing_power": content_score.marketing_power,
                    "conversion_potential": content_score.conversion_potential,
                    "keyword_coverage": content_score.keyword_coverage,
                    "overall_score": content_score.overall_score,
                },
                "recommendations": recommendations,
                "keyword_analysis": {
                    "core_keywords": [
                        {"keyword": kw.keyword, "search_volume": kw.search_volume}
                        for kw in keyword_analysis.core_keywords[:5]
                    ],
                    "coverage_score": keyword_analysis.coverage_score,
                },
            },
            "agents_used": agents_used + [AgentName.CONTENT_AGENT],
        }
        
    except Exception as e:
        logger.error(f"[ContentAgent] 执行失败: {str(e)}", exc_info=True)
        return _build_error_result(state, str(e))


# ==================== 生成辅助函数 ====================

def _generate_titles_batch(
    product: str, platform: str, brand_tone: str,
    selling_points: list[str], target_user: str, goal: str
) -> dict:
    """批量生成标题"""
    selling_str = "、".join(selling_points[:3]) if selling_points else ""
    
    result = content_generator_tool.generate_titles(
        product=product,
        platform=platform or "淘宝",
        brand_tone=brand_tone,
        selling_points=selling_str,
        target_user=target_user,
        goal=goal,
        count=5,
    )
    
    # 为每个标题添加关键词分析
    for title_info in result["titles"]:
        search_terms = keyword_analysis_tool.extract_search_terms(title_info["title"])
        if not title_info.get("keywords"):
            title_info["keywords"] = search_terms[:4]
    
    return result


def _generate_detail_page_batch(
    product: str, platform: str, brand_tone: str,
    selling_points: list[str], target_user: str,
    pain_points: list[str], differentiation: str
) -> dict:
    """生成详情页"""
    return content_generator_tool.generate_detail_page(
        product=product,
        platform=platform or "淘宝",
        brand_tone=brand_tone,
        selling_points="、".join(selling_points[:3]) if selling_points else "",
        target_user=target_user,
        pain_points="、".join(pain_points[:3]) if pain_points else "",
        differentiation=differentiation,
    )


def _generate_xiaohongshu_batch(
    product: str, brand_tone: str, selling_points: list[str],
    target_user: str, goal: str, differentiation: str
) -> dict:
    """生成小红书内容"""
    return content_generator_tool.generate_xiaohongshu(
        product=product,
        brand_tone=brand_tone,
        selling_points="、".join(selling_points[:3]) if selling_points else "",
        target_user=target_user,
        goal=goal,
        differentiation=differentiation,
    )


# ==================== 信息提取辅助函数 ====================

def _extract_product(query: str) -> str:
    """从查询中提取商品"""
    product = query
    for word in ["生成", "制作", "设计", "写", "创作", "内容", "文案", "推广", "营销", "方案"]:
        product = product.replace(word, "")
    for word in ["小红书", "淘宝", "抖音", "京东", "天猫", "拼多多", "详情页", "标题", "脚本", "广告"]:
        product = product.replace(word, "")
    product = product.strip()
    return product if product else query[:10]


def _extract_platform(query: str) -> str:
    """从查询中提取平台"""
    platforms = {
        "小红书": ["小红书", "红书", "笔记"],
        "淘宝": ["淘宝", "天猫"],
        "抖音": ["抖音", "短视频", "脚本"],
        "京东": ["京东"],
        "拼多多": ["拼多多"],
    }
    for platform, keywords in platforms.items():
        if any(kw in query for kw in keywords):
            return platform
    return "淘宝"


def _extract_goal(query: str) -> str:
    """从查询中提取营销目标"""
    goals = {
        "618": ["618", "618大促"],
        "双11": ["双11", "11.11", "双十一"],
        "新品上市": ["新品", "首发", "上市", "发布"],
        "日常推广": ["日常", "推广", "种草"],
        "品牌建设": ["品牌", "形象", "建设"],
    }
    for goal, keywords in goals.items():
        if any(kw in query for kw in keywords):
            return goal
    return "日常推广"


def _extract_brand_tone(knowledge_context: str) -> str:
    """从知识中提取品牌调性"""
    if not knowledge_context:
        return "专业可靠"
    
    tones = ["专业", "安全", "温和", "高端", "亲民", "时尚", "年轻", "天然"]
    found = [t for t in tones if t in knowledge_context]
    return "、".join(found[:3]) if found else "专业可靠"


def _extract_selling_points(
    product: str, knowledge_context: str, competitive_result: dict
) -> list[str]:
    """提取核心卖点"""
    points = []
    
    # 从知识中提取
    selling_keywords = [
        "SPF50+", "高倍防晒", "温和", "不刺激", "敏感肌", "儿童专用",
        "防水防汗", "轻薄", "持久", "保湿", "美白", "抗老",
        "天然", "有机", "无添加", "安全认证",
    ]
    for kw in selling_keywords:
        if kw in knowledge_context or kw in product:
            points.append(kw)
    
    # 从竞品分析中获取差异化卖点
    if competitive_result:
        feature_analysis = competitive_result.get("feature_analysis", {})
        common = feature_analysis.get("common_features", [])
        for f in common[:3]:
            if isinstance(f, dict) and f.get("feature"):
                points.append(f["feature"])
    
    # 默认卖点
    if not points:
        points = ["高品质", "好体验", "值得信赖"]
    
    return list(dict.fromkeys(points))[:5]  # 去重，最多5个


def _extract_target_user(knowledge_context: str, user_result: dict) -> str:
    """提取目标用户"""
    if user_result and user_result.get("user_profile"):
        profile = user_result["user_profile"]
        # 从用户画像中提取关键描述
        if "宝妈" in profile or "妈妈" in profile:
            return "宝妈"
        if "年轻" in profile or "18" in profile or "25" in profile:
            return "年轻女性"
    
    if knowledge_context:
        if "儿童" in knowledge_context or "宝宝" in knowledge_context:
            return "宝妈"
        if "敏感肌" in knowledge_context:
            return "敏感肌用户"
    
    return "目标消费者"


def _extract_pain_points(knowledge_context: str, competitive_result: dict) -> list[str]:
    """提取用户痛点"""
    pains = []
    
    # 从竞品评论分析中提取
    if competitive_result:
        review_analysis = competitive_result.get("review_analysis", {})
        pain_points = review_analysis.get("pain_points", [])
        for p in pain_points[:3]:
            if isinstance(p, dict) and p.get("description"):
                pains.append(p["description"])
            elif isinstance(p, dict) and p.get("category"):
                pains.append(p["category"])
    
    # 默认痛点
    if not pains:
        pains = ["担心效果不好", "价格犹豫", "选择困难"]
    
    return pains[:3]


def _extract_differentiation(competitive_result: dict, knowledge_context: str) -> str:
    """提取差异化卖点"""
    if competitive_result:
        opportunities = competitive_result.get("opportunities", [])
        if opportunities:
            # 取第一个机会作为差异化
            opp = opportunities[0]
            # 清理emoji前缀
            for prefix in ["💎", "💰", "🎯", "📦", "💧", "🏆"]:
                opp = opp.replace(prefix, "")
            return opp.strip()
    
    return "品质更优、体验更好"


def _detect_category(product: str) -> str:
    """检测商品品类"""
    categories = {
        "防晒霜": "防晒霜",
        "奶粉": "奶粉",
        "口红": "美妆",
        "粉底": "美妆",
        "洁面": "洁面",
        "面膜": "面膜",
    }
    for keyword, category in categories.items():
        if keyword in product:
            return category
    return "通用"


# ==================== 内容摘要生成 ====================

def _generate_content_summary(
    product: str, platform: str, goal: str,
    titles_result: dict, xiaohongshu_result: dict,
    keyword_analysis
) -> str:
    """生成内容摘要"""
    parts = []
    
    parts.append(f"📝 {product} 内容营销方案")
    parts.append(f"   目标平台：{platform}")
    parts.append(f"   营销目标：{goal}")
    
    # 标题统计
    title_count = len(titles_result.get("titles", []))
    parts.append(f"\n【标题方案】生成 {title_count} 个版本")
    
    # 小红书统计
    xhs_count = len(xiaohongshu_result.get("posts", []))
    xhs_titles = len(xiaohongshu_result.get("titles", []))
    parts.append(f"【小红书】{xhs_titles} 个标题 + {xhs_count} 篇笔记")
    
    # 关键词
    core_kw = [kw.keyword for kw in keyword_analysis.core_keywords[:3]]
    if core_kw:
        parts.append(f"【核心关键词】{', '.join(core_kw)}")
    
    parts.append(f"\n📅 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    return "\n".join(parts)


def _combine_content_text(
    titles_result: dict, detail_result: dict, xiaohongshu_result: dict
) -> str:
    """组合所有内容文本用于评分"""
    texts = []
    
    # 标题
    for t in titles_result.get("titles", []):
        texts.append(t.get("title", ""))
    
    # 详情页
    if detail_result:
        for s in detail_result.get("sections", []):
            texts.append(s.get("content", ""))
    
    # 小红书
    for post in xiaohongshu_result.get("posts", []):
        texts.append(post.get("content", ""))
    
    return " ".join(texts)


def _build_error_result(state: AgentState, error_message: str) -> dict[str, Any]:
    """构建错误结果"""
    agents_used = state.get("agents_used", [])
    return {
        "content_result": {
            "content_summary": f"内容生成失败：{error_message}",
            "titles": [],
            "detail_pages": [],
            "xiaohongshu": {"titles": [], "posts": []},
            "video_scripts": [],
            "ad_copy": [],
            "content_score": {},
            "recommendations": [],
        },
        "agents_used": agents_used + [AgentName.CONTENT_AGENT],
    }
