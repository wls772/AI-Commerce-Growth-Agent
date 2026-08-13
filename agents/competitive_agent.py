"""
Competitive Intelligence Agent - 竞品分析Agent
负责市场研究和竞品分析

核心能力：
1. 自动收集竞品信息（通过SearchTool）
2. 抓取竞品详细数据（通过ScraperTool）
3. 分析价格策略、卖点、用户反馈
4. 发现市场机会和威胁
5. 生成竞品分析报告

输出结构:
{
    competitive_summary: "",  # 竞品分析摘要
    competitors: [],          # 竞品列表
    price_analysis: {},       # 价格分析
    feature_analysis: {},     # 卖点分析
    review_analysis: {},      # 用户反馈分析
    opportunities: [],        # 市场机会
    threats: []               # 竞争威胁
}
"""

from typing import Any
from datetime import datetime

from states.agent_state import AgentState, AgentName
from tools.search_tool import search_tool
from tools.scraper_tool import scraper_tool
from tools.review_analysis_tool import review_analysis_tool
from app.logger import logger


def competitive_agent_node(state: AgentState) -> dict[str, Any]:
    """
    Competitive Agent 节点
    
    功能：
    1. 解析目标商品和市场
    2. 搜索竞品信息
    3. 抓取竞品详细数据
    4. 分析价格、卖点、评论
    5. 生成竞品分析报告
    
    Args:
        state: 当前AgentState
        
    Returns:
        更新后的状态字段
    """
    logger.info("[CompetitiveAgent] 开始执行竞品分析...")
    
    try:
        user_query = state.get("user_query", "")
        target_product = state.get("target_product", "")
        target_market = state.get("target_market", "中国")
        agents_used = state.get("agents_used", [])
        knowledge_context = state.get("knowledge_context", "")
        
        # 1. 确定分析目标
        product = target_product or _extract_product(user_query)
        market = target_market or _extract_market(user_query)
        
        if not product:
            logger.warning("[CompetitiveAgent] 未能确定分析目标")
            return _build_error_result(state, "未能确定分析的商品目标")
        
        logger.info(
            f"[CompetitiveAgent] 分析目标: product='{product}', market='{market}'"
        )
        
        # 2. 搜索竞品
        search_results = search_tool.search_competitors(
            product=product,
            market=market,
            max_competitors=6,
        )
        
        competitors_basic = _parse_search_results(search_results)
        logger.info(f"[CompetitiveAgent] 搜索到 {len(competitors_basic)} 个竞品")
        
        # 3. 抓取竞品详情
        competitor_urls = [c["url"] for c in competitors_basic if c.get("url")]
        page_contents = scraper_tool.scrape_multiple(
            urls=competitor_urls,
            product_name=product,
            max_reviews_per_site=5,
        )
        
        # 4. 整合竞品数据
        competitors = _merge_competitor_data(competitors_basic, page_contents)
        
        # 5. 价格分析
        price_analysis = _analyze_pricing(competitors)
        
        # 6. 卖点分析
        feature_analysis = _analyze_features(competitors, product, knowledge_context)
        
        # 7. 评论分析
        review_analysis_result = _analyze_competitor_reviews(page_contents)
        
        # 8. 市场机会和威胁
        opportunities = _identify_opportunities(
            competitors, price_analysis, review_analysis_result, knowledge_context
        )
        threats = _identify_threats(competitors, feature_analysis)
        
        # 9. 生成摘要
        competitive_summary = _generate_competitive_summary(
            product, market, competitors, price_analysis, opportunities, threats
        )
        
        logger.info(
            f"[CompetitiveAgent] 竞品分析完成: "
            f"{len(competitors)}个竞品, "
            f"{len(opportunities)}个机会, "
            f"{len(threats)}个威胁"
        )
        
        return {
            "competitive_result": {
                "competitive_summary": competitive_summary,
                "competitors": competitors,
                "price_analysis": price_analysis,
                "feature_analysis": feature_analysis,
                "review_analysis": review_analysis_result,
                "opportunities": opportunities,
                "threats": threats,
            },
            "agents_used": agents_used + [AgentName.COMPETITIVE_AGENT],
        }
        
    except Exception as e:
        logger.error(f"[CompetitiveAgent] 执行失败: {str(e)}", exc_info=True)
        return {
            "competitive_result": {
                "competitive_summary": f"竞品分析执行失败: {str(e)}",
                "competitors": [],
                "price_analysis": {},
                "feature_analysis": {},
                "review_analysis": {},
                "opportunities": [],
                "threats": [],
            },
            "agents_used": agents_used + [AgentName.COMPETITIVE_AGENT],
        }


# ==================== 辅助函数 ====================

def _extract_product(query: str) -> str:
    """从用户查询中提取商品名称"""
    # 商品关键词模式
    patterns = [
        r"(?:分析|研究|调研|了解).{0,10}?(?:市场|行业|竞争)",
        r"(?:市场|行业|竞争).{0,10}?分析",
        r"([\u4e00-\u9fa5]+?)(?:市场|行业|竞品|竞争)",
        r"(?:我们的|我方|自家).{0,10}?(?:产品|商品).{0,10}?(?:竞品|对比|优势)",
    ]
    
    for pattern in patterns:
        import re
        match = re.search(pattern, query)
        if match:
            # 尝试提取具体商品名
            text = match.group(0)
            # 移除前缀
            for prefix in ["分析", "研究", "调研", "了解", "我们的", "我方", "自家"]:
                if text.startswith(prefix):
                    text = text[len(prefix):]
            # 移除后缀
            for suffix in ["市场", "行业", "竞争", "竞品", "对比", "优势", "分析"]:
                text = text.replace(suffix, "")
            if text.strip():
                return text.strip()
    
    # 默认提取：从查询中移除常见分析词后返回
    product = query
    for word in ["分析", "竞品", "竞争", "市场", "行业", "对比", "研究", "调研"]:
        product = product.replace(word, "")
    product = product.strip()
    
    return product if product else query[:20]


def _extract_market(query: str) -> str:
    """从用户查询中提取市场范围"""
    market_keywords = {
        "全球": ["全球", "世界", "国际"],
        "中国": ["中国", "国内", "大陆"],
        "美国": ["美国", "北美"],
        "日本": ["日本", "东瀛"],
        "欧洲": ["欧洲", "欧盟"],
        "东南亚": ["东南亚", "亚洲"],
    }
    
    for market, keywords in market_keywords.items():
        if any(kw in query for kw in keywords):
            return market
    
    return "中国"  # 默认中国市场


def _parse_search_results(search_results) -> list[dict]:
    """解析搜索结果"""
    competitors = []
    
    for result in search_results.results:
        competitor = {
            "name": result.title,
            "url": result.url,
            "snippet": result.snippet,
            "source": result.source,
            "score": result.score,
        }
        competitors.append(competitor)
    
    return competitors


def _merge_competitor_data(
    basic_data: list[dict], page_contents: list
) -> list[dict]:
    """合并搜索结果和抓取详情"""
    competitors = []
    
    for i, basic in enumerate(basic_data):
        competitor = {
            "name": basic["name"],
            "brand": "",
            "url": basic.get("url", ""),
            "price": None,
            "price_range": None,
            "description": basic.get("snippet", ""),
            "category": "",
            "availability": "unknown",
            "source": basic.get("source", ""),
            "scraped": False,
        }
        
        # 从抓取结果中补充数据
        if i < len(page_contents) and page_contents[i].success:
            content = page_contents[i]
            competitor["brand"] = content.product.brand
            competitor["price"] = content.product.price
            competitor["price_range"] = content.product.price_range
            competitor["description"] = content.product.description or competitor["description"]
            competitor["category"] = content.product.category
            competitor["availability"] = content.product.availability
            competitor["scraped"] = True
            competitor["review_count"] = len(content.reviews)
        
        competitors.append(competitor)
    
    return competitors


def _analyze_pricing(competitors: list[dict]) -> dict:
    """分析价格策略"""
    prices = []
    price_ranges = []
    
    for c in competitors:
        if c.get("price"):
            prices.append(c["price"])
        if c.get("price_range"):
            price_ranges.append(c["price_range"])
    
    if not prices:
        return {
            "lowest": None,
            "highest": None,
            "average": None,
            "median": None,
            "price_distribution": {},
            "price_insights": ["暂无价格数据"],
        }
    
    sorted_prices = sorted(prices)
    avg_price = sum(prices) / len(prices)
    median_price = sorted_prices[len(sorted_prices) // 2]
    
    # 价格带分析
    price_bands = {
        "高端(>200)": 0,
        "中高端(150-200)": 0,
        "中端(100-150)": 0,
        "大众(50-100)": 0,
        "入门(<50)": 0,
    }
    
    for price in prices:
        if price > 200:
            price_bands["高端(>200)"] += 1
        elif price > 150:
            price_bands["中高端(150-200)"] += 1
        elif price > 100:
            price_bands["中端(100-150)"] += 1
        elif price > 50:
            price_bands["大众(50-100)"] += 1
        else:
            price_bands["入门(<50)"] += 1
    
    # 价格洞察
    insights = []
    insights.append(f"市场均价约 ¥{avg_price:.0f}，中位价 ¥{median_price:.0f}")
    
    if price_bands.get("中端(100-150)", 0) > 0:
        insights.append("中端价位竞争最激烈")
    if price_bands.get("高端(>200)", 0) > 0:
        insights.append("高端市场存在溢价空间")
    if price_bands.get("入门(<50)", 0) > 0:
        insights.append("低价竞争激烈，差异化是关键")
    
    return {
        "lowest": min(prices),
        "highest": max(prices),
        "average": round(avg_price, 2),
        "median": round(median_price, 2),
        "price_distribution": price_bands,
        "price_insights": insights,
    }


def _analyze_features(
    competitors: list[dict], product: str, knowledge_context: str = ""
) -> dict:
    """分析竞品卖点"""
    # 收集所有描述
    all_descriptions = []
    for c in competitors:
        if c.get("description"):
            all_descriptions.append(c["description"])
    
    # 提取卖点关键词
    feature_keywords = _extract_feature_keywords(all_descriptions)
    
    # 分析共同卖点和差异卖点
    common_features = []
    unique_features = []
    
    if feature_keywords:
        # 共同卖点：出现在多个竞品中的特征
        for keyword, count in feature_keywords.items():
            if count >= len(competitors) * 0.5:
                common_features.append({
                    "feature": keyword,
                    "frequency": count,
                    "type": "common",
                })
            elif count == 1:
                unique_features.append({
                    "feature": keyword,
                    "frequency": count,
                    "type": "unique",
                })
    
    # 基于知识上下文的分析
    knowledge_insights = []
    if knowledge_context:
        if "定位" in knowledge_context or "品牌" in knowledge_context:
            knowledge_insights.append("竞品普遍强调品牌定位和调性")
        if "儿童" in product or "敏感" in product:
            knowledge_insights.append("安全性是儿童/敏感肌品类的核心卖点")
    
    return {
        "common_features": common_features,
        "unique_features": unique_features,
        "knowledge_insights": knowledge_insights,
        "total_features_analyzed": len(feature_keywords),
    }


def _extract_feature_keywords(descriptions: list[str]) -> dict[str, int]:
    """从描述中提取卖点关键词"""
    feature_dict = {
        "SPF50+": 0,
        "高倍防晒": 0,
        "温和配方": 0,
        "无刺激": 0,
        "敏感肌": 0,
        "儿童专用": 0,
        "防水防汗": 0,
        "轻薄质地": 0,
        "不油腻": 0,
        "无需卸妆": 0,
        "物理防晒": 0,
        "化学防晒": 0,
        "天然成分": 0,
        "植物提取物": 0,
        "维生素": 0,
        "修护": 0,
        "持久": 0,
        "清爽": 0,
        "安全认证": 0,
        "皮肤科推荐": 0,
    }
    
    full_text = " ".join(descriptions)
    text_lower = full_text.lower()
    
    for keyword in feature_dict:
        if keyword.lower() in text_lower:
            feature_dict[keyword] += full_text.lower().count(keyword.lower())
    
    # 只返回出现过的关键词
    return {k: v for k, v in feature_dict.items() if v > 0}


def _analyze_competitor_reviews(page_contents: list) -> dict:
    """分析竞品评论"""
    if not page_contents:
        return {
            "total_reviews": 0,
            "sentiment_distribution": {},
            "common_themes": [],
            "pain_points": [],
            "key_findings": ["暂无评论数据"],
        }
    
    # 使用ReviewAnalysisTool分析
    analysis = review_analysis_tool.analyze_reviews_from_scraper(page_contents)
    
    # 关键发现
    key_findings = []
    if analysis.sentiment_distribution:
        positive = analysis.sentiment_distribution.get("positive", 0)
        negative = analysis.sentiment_distribution.get("negative", 0)
        
        if positive > 60:
            key_findings.append(f"用户好评率较高（{positive}%），产品认可度好")
        elif negative > 30:
            key_findings.append(f"用户差评率较高（{negative}%），存在明显改进空间")
    
    if analysis.pain_points:
        top_pain = analysis.pain_points[0]
        key_findings.append(
            f"核心痛点：{top_pain.category}，"
            f"出现频率 {top_pain.frequency} 次"
        )
    
    return {
        "total_reviews": analysis.total_reviews,
        "avg_rating": analysis.avg_rating,
        "sentiment_distribution": analysis.sentiment_distribution,
        "common_themes": [
            {"topic": t.topic, "count": t.count, "percentage": t.percentage}
            for t in analysis.common_themes
        ],
        "pain_points": [
            {
                "category": p.category,
                "description": p.description,
                "severity": p.severity,
                "frequency": p.frequency,
            }
            for p in analysis.pain_points
        ],
        "improvement_suggestions": analysis.improvement_suggestions,
        "key_findings": key_findings,
    }


def _identify_opportunities(
    competitors: list[dict],
    price_analysis: dict,
    review_analysis: dict,
    knowledge_context: str = "",
) -> list[str]:
    """识别市场机会"""
    opportunities = []
    
    # 价格机会
    avg_price = price_analysis.get("average", 0)
    if avg_price:
        # 如果存在高端空间
        if price_analysis.get("price_distribution", {}).get("高端(>200)", 0) == 0:
            opportunities.append(
                "💎 高端市场空白：暂无200元以上产品，存在溢价空间"
            )
        # 如果存在低端空间
        if price_analysis.get("price_distribution", {}).get("入门(<50)", 0) == 0:
            opportunities.append(
                "💰 入门市场机会：50元以下市场未被充分覆盖"
            )
    
    # 差异化机会
    if review_analysis.get("pain_points"):
        for pain in review_analysis["pain_points"]:
            if pain.get("severity") == "high":
                opportunities.append(
                    f"🎯 差异化机会：解决{pain['category']}痛点可形成竞争优势"
                )
    
    # 知识驱动的机会
    if knowledge_context:
        if "便携" in knowledge_context or "小包装" in knowledge_context:
            opportunities.append("📦 便携包装机会：满足户外/旅行场景需求")
        if "不油腻" in knowledge_context or "水感" in knowledge_context:
            opportunities.append("💧 质地创新：清爽不油腻配方是用户关注重点")
        if "认证" in knowledge_context or "安全" in knowledge_context:
            opportunities.append("🏆 安全认证：权威认证可增强产品信任感")
    
    # 通用机会
    if len(opportunities) < 2:
        opportunities.extend([
            "📊 市场教育：通过KOL种草和科普内容教育市场",
            "🤝 渠道创新：线上线下融合，覆盖更多消费场景",
        ])
    
    return opportunities[:6]  # 最多返回6条


def _identify_threats(
    competitors: list[dict], feature_analysis: dict
) -> list[str]:
    """识别竞争威胁"""
    threats = []
    
    # 市场集中度
    if len(competitors) >= 5:
        threats.append("⚠️ 市场竞争激烈，存在5个以上主要竞品")
    
    # 价格威胁
    common_features = feature_analysis.get("common_features", [])
    if common_features and len(common_features) >= 3:
        threats.append("🔄 产品同质化严重，3个以上共同卖点")
    
    # 品牌威胁
    for c in competitors:
        brand = c.get("brand", "")
        if brand and any(
            b in brand
            for b in ["ANESSA", "薇诺娜", "兰蔻", "雅诗兰黛", "La Mer"]
        ):
            threats.append(f"🏷️ 强势品牌竞品：{brand}占据市场领导地位")
            break
    
    if not threats:
        threats.append("✅ 当前未发现明显威胁，市场存在进入空间")
    
    return threats[:4]


def _generate_competitive_summary(
    product: str,
    market: str,
    competitors: list[dict],
    price_analysis: dict,
    opportunities: list[str],
    threats: list[str],
) -> str:
    """生成竞品分析摘要"""
    parts = []
    
    # 标题
    parts.append(f"📊 {product}竞品分析报告 ({market}市场)")
    
    # 基本信息
    parts.append(f"\n【市场概览】")
    parts.append(f"  • 分析竞品数量：{len(competitors)}个")
    if price_analysis.get("average"):
        parts.append(f"  • 市场均价：¥{price_analysis['average']:.0f}")
    if price_analysis.get("lowest") and price_analysis.get("highest"):
        parts.append(
            f"  • 价格区间：¥{price_analysis['lowest']:.0f} - ¥{price_analysis['highest']:.0f}"
        )
    
    # 主要竞品
    parts.append(f"\n【主要竞品】")
    for i, c in enumerate(competitors[:5], 1):
        brand_info = f" ({c['brand']})" if c.get("brand") else ""
        price_info = f" ¥{c['price']:.0f}" if c.get("price") else ""
        parts.append(f"  {i}. {c['name']}{brand_info}{price_info}")
    
    # 市场机会
    if opportunities:
        parts.append(f"\n【市场机会】")
        for opp in opportunities[:3]:
            parts.append(f"  • {opp}")
    
    # 竞争威胁
    if threats:
        parts.append(f"\n【竞争威胁】")
        for threat in threats[:2]:
            parts.append(f"  • {threat}")
    
    # 分析时间
    parts.append(f"\n📅 分析时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    return "\n".join(parts)


def _build_error_result(state: AgentState, error_message: str) -> dict[str, Any]:
    """构建错误结果"""
    agents_used = state.get("agents_used", [])
    return {
        "competitive_result": {
            "competitive_summary": f"竞品分析失败：{error_message}",
            "competitors": [],
            "price_analysis": {},
            "feature_analysis": {},
            "review_analysis": {},
            "opportunities": [],
            "threats": [],
        },
        "agents_used": agents_used + [AgentName.COMPETITIVE_AGENT],
    }
