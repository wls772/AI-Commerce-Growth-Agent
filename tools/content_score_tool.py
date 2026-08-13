"""
Content Score Tool - 内容评分工具

功能：评价生成内容的质量
指标：相关性、营销力度、转化潜力、关键词覆盖

设计模式：
1. 多维度评分：4个核心维度
2. 规则评分：基于关键词、结构、表达等规则
3. 改进建议：根据评分提供具体优化方向
"""

from typing import Optional
from collections import Counter

from pydantic import BaseModel, Field

from app.logger import logger


# ==================== 数据模型 ====================

class ContentScore(BaseModel):
    """内容评分"""
    relevance: float = 0.0          # 相关性 (0-1)
    marketing_power: float = 0.0    # 营销力度 (0-1)
    conversion_potential: float = 0.0  # 转化潜力 (0-1)
    keyword_coverage: float = 0.0    # 关键词覆盖 (0-1)
    overall_score: float = 0.0      # 综合评分 (0-100)


class ScoreDetail(BaseModel):
    """评分详情"""
    dimension: str
    score: float
    max_score: float = 1.0
    details: list[str] = Field(default_factory=list)


class ContentScoreTool:
    """
    内容评分工具
    
    功能：
    1. 多维度内容质量评分
    2. 识别内容优缺点
    3. 生成具体优化建议
    """
    
    # 高转化词汇
    CONVERSION_WORDS = [
        "限时", "立即", "马上", "今日", "特价", "折扣", "优惠",
        "爆款", "热销", "抢购", "库存", "最后", "仅此",
        "免费", "赠品", "礼包", "买赠", "满减",
        "推荐", "必买", "必入", "闭眼入", "不踩雷",
        "效果显著", "立竿见影", "肉眼可见",
    ]
    
    # 营销力度词汇
    MARKETING_WORDS = [
        "最佳", "领先", "第一", "顶级", "极致", "卓越",
        "专业", "权威", "认证", "推荐", "好评",
        "创新", "突破", "革命性", "全新", "首创",
        "深度", "强效", "密集", "高浓度", "精华",
    ]
    
    # 信任背书词汇
    TRUST_WORDS = [
        "认证", "检测", "报告", "权威", "专业机构",
        "用户好评", "口碑", "回购", "信赖", "保障",
        "7天无理由", "正品", "行货", "假一赔十",
    ]
    
    # 平台特定特征
    PLATFORM_CHECKS = {
        "淘宝": {
            "min_length": 50,
            "required_elements": ["卖点", "参数", "规格"],
            "bonus_elements": ["促销", "优惠", "赠品"],
        },
        "小红书": {
            "min_length": 150,
            "required_elements": ["体验", "感受", "推荐"],
            "bonus_elements": ["emoji", "标签", "场景"],
        },
        "抖音": {
            "min_length": 30,
            "required_elements": ["钩子", "亮点", "CTA"],
            "bonus_elements": ["限时", "爆款", "福利"],
        },
        "通用": {
            "min_length": 50,
            "required_elements": ["卖点", "优势"],
            "bonus_elements": ["信任", "行动号召"],
        },
    }

    def __init__(self):
        """初始化内容评分工具"""
        pass

    # ==================== 核心方法 ====================

    def score_content(
        self,
        content: str,
        product: str,
        platform: str = "通用",
        selling_points: list[str] = None,
    ) -> ContentScore:
        """
        评分内容质量

        Args:
            content: 待评分内容
            product: 目标商品
            platform: 目标平台
            selling_points: 卖点列表

        Returns:
            ContentScore
        """
        logger.info(f"[ContentScore] 评分内容: product='{product}', platform='{platform}'")
        
        selling_points = selling_points or []
        
        # 计算各维度分数
        relevance = self._score_relevance(content, product, selling_points)
        marketing_power = self._score_marketing_power(content)
        conversion_potential = self._score_conversion(content, platform)
        keyword_coverage = self._score_keyword_coverage(content, product, selling_points)
        
        # 计算综合评分（加权）
        overall = (
            relevance * 0.3 +
            marketing_power * 0.25 +
            conversion_potential * 0.25 +
            keyword_coverage * 0.2
        ) * 100
        
        return ContentScore(
            relevance=round(relevance, 3),
            marketing_power=round(marketing_power, 3),
            conversion_potential=round(conversion_potential, 3),
            keyword_coverage=round(keyword_coverage, 3),
            overall_score=round(overall, 1),
        )

    def generate_suggestions(
        self,
        scores: ContentScore,
        content: str,
        product: str,
        platform: str = "通用",
    ) -> list[str]:
        """
        基于评分生成优化建议

        Args:
            scores: 内容评分
            content: 原始内容
            product: 目标商品
            platform: 目标平台

        Returns:
            优化建议列表
        """
        logger.info(f"[ContentScore] 生成建议: overall={scores.overall_score}")
        
        suggestions = []
        
        # 基于各维度低分提供建议
        if scores.relevance < 0.6:
            suggestions.append("📌 增强相关性：内容应更紧密围绕商品核心卖点和用户需求")
        
        if scores.marketing_power < 0.6:
            suggestions.append("📣 提升营销力度：加入更多有力的形容词和信任背书")
        
        if scores.conversion_potential < 0.6:
            suggestions.append("🎯 增强转化潜力：添加限时优惠、促销信息和明确的行动号召")
        
        if scores.keyword_coverage < 0.5:
            suggestions.append("🔍 提高关键词覆盖：在标题和正文中自然融入更多搜索关键词")
        
        # 通用建议
        if len(content) < self.PLATFORM_CHECKS.get(platform, self.PLATFORM_CHECKS["通用"])["min_length"]:
            suggestions.append("📝 内容偏短，建议补充更多细节和情感表达")
        
        if not suggestions:
            suggestions.append("✅ 内容质量优秀，可直接使用")
        
        return suggestions

    def compare_with_history(
        self, current_score: ContentScore, history_scores: list[ContentScore]
    ) -> dict:
        """
        与历史评分对比

        Args:
            current_score: 当前评分
            history_scores: 历史评分列表

        Returns:
            对比结果
        """
        if not history_scores:
            return {"comparison": "无历史数据", "trend": "N/A"}
        
        avg_history = sum(h.overall_score for h in history_scores) / len(history_scores)
        diff = current_score.overall_score - avg_history
        trend = "上升" if diff > 0 else "下降" if diff < 0 else "持平"
        
        return {
            "current": current_score.overall_score,
            "historical_avg": round(avg_history, 1),
            "difference": round(diff, 1),
            "trend": trend,
        }

    # ==================== 评分维度计算 ====================

    def _score_relevance(
        self, content: str, product: str, selling_points: list[str]
    ) -> float:
        """
        评分相关性
        
        标准：
        - 包含商品名
        - 包含核心卖点
        - 内容与品类相关
        """
        if not content:
            return 0.0
        
        content_lower = content.lower()
        score = 0.0
        
        # 商品名出现
        if product.lower() in content_lower:
            score += 0.4
        
        # 卖点覆盖
        if selling_points:
            found_selling = sum(
                1 for sp in selling_points if sp.lower() in content_lower
            )
            score += min(found_selling / len(selling_points), 1.0) * 0.4
        else:
            score += 0.2  # 无卖点信息给基础分
        
        # 长度合理性
        if len(content) > 50:
            score += 0.2
        
        return min(score, 1.0)

    def _score_marketing_power(self, content: str) -> float:
        """
        评分营销力度
        
        标准：
        - 包含高转化词汇
        - 包含信任背书
        - 情感表达丰富
        """
        if not content:
            return 0.0
        
        content_lower = content.lower()
        score = 0.0
        
        # 高转化词汇
        conversion_count = sum(
            1 for word in self.CONVERSION_WORDS if word.lower() in content_lower
        )
        score += min(conversion_count / 5, 1.0) * 0.4
        
        # 营销形容词
        marketing_count = sum(
            1 for word in self.MARKETING_WORDS if word.lower() in content_lower
        )
        score += min(marketing_count / 5, 1.0) * 0.3
        
        # 信任背书
        trust_count = sum(
            1 for word in self.TRUST_WORDS if word.lower() in content_lower
        )
        score += min(trust_count / 3, 1.0) * 0.3
        
        return min(score, 1.0)

    def _score_conversion(self, content: str, platform: str) -> float:
        """
        评分转化潜力
        
        标准：
        - 明确的CTA
        - 紧迫感
        - 平台特定元素
        """
        if not content:
            return 0.0
        
        content_lower = content.lower()
        score = 0.0
        
        # CTA相关
        cta_words = ["立即", "点击", "购买", "下单", "行动", "抢购", "了解更多"]
        cta_count = sum(1 for word in cta_words if word in content)
        score += min(cta_count / 2, 1.0) * 0.3
        
        # 紧迫感
        urgency_words = ["限时", "今日", "最后", "仅剩", "马上"]
        urgency_count = sum(1 for word in urgency_words if word in content)
        score += min(urgency_count / 2, 1.0) * 0.3
        
        # 平台特定检查
        platform_check = self.PLATFORM_CHECKS.get(
            platform, self.PLATFORM_CHECKS["通用"]
        )
        bonus_count = sum(
            1 for elem in platform_check.get("bonus_elements", []) if elem in content
        )
        score += min(bonus_count / 2, 1.0) * 0.2
        
        # 内容长度
        if len(content) >= platform_check.get("min_length", 50):
            score += 0.2
        
        return min(score, 1.0)

    def _score_keyword_coverage(
        self, content: str, product: str, selling_points: list[str]
    ) -> float:
        """
        评分关键词覆盖率
        
        标准：
        - 商品名出现次数
        - 卖点关键词密度
        - 长尾词覆盖
        """
        if not content:
            return 0.0
        
        content_lower = content.lower()
        score = 0.0
        
        # 商品名密度
        product_count = content_lower.count(product.lower())
        if product_count >= 2:
            score += 0.4
        elif product_count >= 1:
            score += 0.25
        
        # 卖点覆盖率
        if selling_points:
            found = sum(1 for sp in selling_points if sp.lower() in content_lower)
            score += min(found / len(selling_points), 1.0) * 0.4
        else:
            score += 0.2
        
        # 长尾词特征（含问句、比较词等）
        long_tail_patterns = ["怎么样", "好不好", "推荐", "对比", "哪个好", "测评"]
        lt_count = sum(1 for p in long_tail_patterns if p in content)
        score += min(lt_count / 2, 1.0) * 0.2
        
        return min(score, 1.0)


# 全局实例
content_score_tool = ContentScoreTool()
