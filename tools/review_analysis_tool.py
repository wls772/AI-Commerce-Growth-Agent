"""
Review Analysis Tool - 评论分析工具

功能：分析竞品用户评论
输出：情感、关键词、痛点

设计思路：
1. 轻量级情感分析：基于关键词权重打分
2. 多维度提取：情感、主题、痛点、改进建议
3. 批量处理：支持多条评论批量分析
4. 可扩展：预留LLM增强接口
"""

import re
from typing import Optional
from collections import Counter

from pydantic import BaseModel, Field

from app.logger import logger


# ==================== 数据结构 ====================

class SentimentResult(BaseModel):
    """情感分析结果"""
    label: str = "neutral"  # positive/neutral/negative
    score: float = 0.0  # -1.0 到 1.0
    confidence: float = 0.0  # 置信度


class ThemeResult(BaseModel):
    """主题/主题分析结果"""
    topic: str  # 主题
    count: int  # 出现次数
    percentage: float  # 占比


class PainPoint(BaseModel):
    """用户痛点"""
    category: str  # 痛点类别
    description: str  # 痛点描述
    frequency: int  # 出现频次
    severity: str = "medium"  # low/medium/high


class ReviewAnalysisResult(BaseModel):
    """评论分析汇总结果"""
    total_reviews: int
    sentiment_distribution: dict[str, float]  # 情感分布
    avg_rating: float
    common_themes: list[ThemeResult]  # 常见主题
    pain_points: list[PainPoint]  # 痛点列表
    improvement_suggestions: list[str]  # 改进建议
    summary: str  # 分析摘要


# ==================== 评论分析工具 ====================

class ReviewAnalysisTool:
    """
    评论分析工具
    
    功能：
    1. 单条评论情感分析
    2. 批量评论主题提取
    3. 用户痛点识别
    4. 竞品改进建议生成
    """
    
    # 情感关键词词典
    POSITIVE_KEYWORDS = [
        "好", "棒", "赞", "喜欢", "推荐", "满意", "不错", "优秀",
        "好用", "有效", "超值", "划算", "惊喜", "惊艳", "完美",
        "回购", "支持", "放心", "舒适", "温和", "不刺激",
        "值得", "性价比高", "质量好", "包装好", "物流快",
    ]
    
    NEGATIVE_KEYWORDS = [
        "差", "不好", "糟糕", "失望", "后悔", "不推荐", "难用",
        "无效", "不值", "坑", "骗", "过敏", "刺激", "不舒服",
        "油腻", "搓泥", "泛白", "闷痘", "刺痛", "红肿",
        "贵", "价格高", "不划算", "性价比低",
        "包装差", "物流慢", "客服差", "售后差",
        "不适", "问题", "瑕疵", "缺陷",
    ]
    
    # 主题分类词典
    THEME_KEYWORDS = {
        "使用感受": [
            "质地", "手感", "轻薄", "油腻", "清爽", "舒服",
            "温和", "刺激", "过敏", "不适", "闷痘",
        ],
        "防晒效果": [
            "防晒", "效果", "晒伤", "变黑", "防晒力", "SPF",
            "防水", "防汗", "持久", "补涂",
        ],
        "安全性": [
            "安全", "成分", "无添加", "无酒精", "无香料",
            "敏感肌", "儿童", "孕妇", "测试", "认证",
        ],
        "价格性价比": [
            "价格", "贵", "便宜", "划算", "性价比", "实惠",
            "活动", "优惠", "折扣", "团购",
        ],
        "包装设计": [
            "包装", "设计", "方便", "便携", "喷头", "挤压",
            "容量", "用量", "耐用",
        ],
        "品牌口碑": [
            "品牌", "口碑", "信任", "回购", "推荐",
            "朋友", "网红", "种草", "拔草",
        ],
    }
    
    # 痛点分类词典
    PAIN_POINT_KEYWORDS = {
        "质地油腻": ["油腻", "油", "厚重", "闷", "不舒服"],
        "刺激过敏": ["刺激", "过敏", "痒", "红", "肿", "刺痛"],
        "防晒效果差": ["没效果", "没防晒", "晒黑", "晒伤", "无效"],
        "价格偏高": ["贵", "价格高", "不值", "性价比低", "太贵"],
        "使用不便": ["不方便", "难用", "喷头坏", "设计差"],
        "用量过多": ["用得快", "不耐用", "用量大", "浪费"],
        "搓泥现象": ["搓泥", "结块", "不吸收"],
        "泛白问题": ["泛白", "假白", "不自然", "发白"],
    }
    
    def __init__(self):
        """初始化评论分析工具"""
        logger.info("[ReviewAnalysisTool] 初始化完成")
    
    def analyze_review(self, review_text: str) -> SentimentResult:
        """
        分析单条评论的情感
        
        Args:
            review_text: 评论文本
            
        Returns:
            SentimentResult
        """
        if not review_text:
            return SentimentResult(label="neutral", score=0.0, confidence=0.0)
        
        # 计算情感分数
        score = self._calculate_sentiment_score(review_text)
        
        # 确定情感标签
        if score > 0.2:
            label = "positive"
        elif score < -0.2:
            label = "negative"
        else:
            label = "neutral"
        
        # 计算置信度
        confidence = min(abs(score) * 1.5, 1.0)
        
        return SentimentResult(
            label=label,
            score=round(score, 3),
            confidence=round(confidence, 3),
        )
    
    def analyze_batch(
        self,
        reviews: list[dict],
        min_confidence: float = 0.3,
    ) -> ReviewAnalysisResult:
        """
        批量分析评论
        
        Args:
            reviews: 评论列表，每条评论包含content字段
            min_confidence: 最小置信度阈值
            
        Returns:
            ReviewAnalysisResult
        """
        if not reviews:
            return self._empty_result(0)
        
        total = len(reviews)
        sentiments = []
        all_texts = []
        ratings = []
        
        # 分析每条评论
        for review in reviews:
            content = review.get("content", "")
            if not content:
                continue
            
            sentiment = self.analyze_review(content)
            sentiments.append(sentiment)
            all_texts.append(content)
            
            # 收集评分
            rating = review.get("rating", 0)
            if rating:
                ratings.append(rating)
        
        # 计算情感分布
        sentiment_counts = Counter(s.label for s in sentiments)
        sentiment_dist = {
            label: round(count / total * 100, 1)
            for label, count in sentiment_counts.items()
        }
        
        # 计算平均评分
        avg_rating = sum(ratings) / len(ratings) if ratings else 0
        
        # 提取主题
        themes = self._extract_themes(all_texts, total)
        
        # 识别痛点
        pain_points = self._identify_pain_points(all_texts, total)
        
        # 生成改进建议
        suggestions = self._generate_suggestions(pain_points, sentiment_dist)
        
        # 生成摘要
        summary = self._generate_summary(
            total, sentiment_dist, avg_rating, themes, pain_points
        )
        
        return ReviewAnalysisResult(
            total_reviews=total,
            sentiment_distribution=sentiment_dist,
            avg_rating=round(avg_rating, 2),
            common_themes=themes,
            pain_points=pain_points,
            improvement_suggestions=suggestions,
            summary=summary,
        )
    
    def analyze_reviews_from_scraper(
        self,
        page_contents: list,
    ) -> ReviewAnalysisResult:
        """
        分析从ScraperTool获取的评论数据
        
        Args:
            page_contents: PageContent列表
            
        Returns:
            ReviewAnalysisResult
        """
        all_reviews = []
        
        for content in page_contents:
            for review in content.reviews:
                all_reviews.append({
                    "content": review.content,
                    "rating": review.rating,
                    "author": review.author,
                    "date": review.date,
                })
        
        return self.analyze_batch(all_reviews)
    
    # ==================== 内部分析方法 ====================
    
    def _calculate_sentiment_score(self, text: str) -> float:
        """计算情感分数（改进版 - 支持否定短语）"""
        score = 0.0
        
        # 否定词列表
        negations = ["不", "没", "无", "非", "别"]
        
        # 积极词匹配（含否定前缀检查）
        for keyword in self.POSITIVE_KEYWORDS:
            if keyword in text:
                # 检查是否有否定词修饰这个积极词
                # 简单启发式：检查关键词前面是否紧跟否定词
                idx = text.find(keyword)
                if idx > 0 and text[idx - 1] in negations:
                    # "不 + 积极词" -> 消极
                    score -= 0.12
                else:
                    score += 0.1
        
        # 消极词匹配（含否定前缀检查）
        for keyword in self.NEGATIVE_KEYWORDS:
            if keyword in text:
                idx = text.find(keyword)
                if idx > 0 and text[idx - 1] in negations:
                    # "不 + 消极词" -> 积极
                    score += 0.08
                else:
                    score -= 0.15
        
        # 修饰词调整（在积极语境中增强，消极语境中减弱）
        intensifiers = ["非常", "特别", "极其", "真的", "真的很", "超级"]
        for intensifier in intensifiers:
            if intensifier in text:
                # 如果整体倾向积极，增强；否则减弱
                score *= 1.3 if score >= 0 else 0.7
        
        # 限制范围
        return max(min(score, 1.0), -1.0)
    
    def _extract_themes(
        self, texts: list[str], total: int
    ) -> list[ThemeResult]:
        """提取评论主题"""
        theme_counts = Counter()
        
        for text in texts:
            for theme, keywords in self.THEME_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in text:
                        theme_counts[theme] += 1
                        break
        
        # 转换为结果列表
        themes = []
        for theme, count in theme_counts.most_common(10):
            percentage = round(count / max(total, 1) * 100, 1)
            themes.append(ThemeResult(
                topic=theme,
                count=count,
                percentage=percentage,
            ))
        
        return themes
    
    def _identify_pain_points(
        self, texts: list[str], total: int
    ) -> list[PainPoint]:
        """识别用户痛点"""
        pain_counts = {}
        
        for text in texts:
            for category, keywords in self.PAIN_POINT_KEYWORDS.items():
                if any(kw in text for kw in keywords):
                    if category not in pain_counts:
                        pain_counts[category] = {
                            "count": 0,
                            "texts": [],
                        }
                    pain_counts[category]["count"] += 1
                    if len(pain_counts[category]["texts"]) < 3:
                        pain_counts[category]["texts"].append(text[:100])
        
        # 转换为痛点列表
        pain_points = []
        for category, data in sorted(
            pain_counts.items(), key=lambda x: x[1]["count"], reverse=True
        ):
            frequency = data["count"]
            severity = self._calculate_severity(frequency, total)
            description = self._generate_pain_description(category, data["texts"])
            
            pain_points.append(PainPoint(
                category=category,
                description=description,
                frequency=frequency,
                severity=severity,
            ))
        
        return pain_points
    
    def _calculate_severity(self, frequency: int, total: int) -> str:
        """计算痛点严重程度"""
        ratio = frequency / max(total, 1)
        if ratio > 0.3:
            return "high"
        elif ratio > 0.15:
            return "medium"
        else:
            return "low"
    
    def _generate_pain_description(
        self, category: str, sample_texts: list[str]
    ) -> str:
        """生成痛点描述"""
        description_map = {
            "质地油腻": "产品质地偏油腻，使用后肤感不佳，用户期望更清爽的配方",
            "刺激过敏": "部分用户使用后出现刺激或过敏反应，需要更温和的配方",
            "防晒效果差": "防晒能力未达预期，用户反馈仍有晒黑或晒伤情况",
            "价格偏高": "产品定价较高，与同类竞品相比性价比不明显",
            "使用不便": "包装设计或使用方式不够人性化，影响使用体验",
            "用量过多": "产品消耗较快，耐用性不足，增加使用成本",
            "搓泥现象": "使用过程中出现搓泥问题，影响产品吸收和肤感",
            "泛白问题": "使用后皮肤出现泛白现象，不自然，影响美观",
        }
        return description_map.get(category, f"{category}问题需要关注")
    
    def _generate_suggestions(
        self,
        pain_points: list[PainPoint],
        sentiment_dist: dict[str, float],
    ) -> list[str]:
        """基于痛点生成改进建议"""
        suggestions = []
        
        # 高优先级痛点
        high_pain_points = [p for p in pain_points if p.severity == "high"]
        for pp in high_pain_points:
            suggestion = self._pain_to_suggestion(pp.category)
            if suggestion:
                suggestions.append(suggestion)
        
        # 情感分析建议
        negative_ratio = sentiment_dist.get("negative", 0)
        if negative_ratio > 20:
            suggestions.append(
                "⚠️ 差评率较高，建议系统性优化产品配方或服务流程"
            )
        
        # 通用建议
        if not suggestions:
            suggestions.extend([
                "保持现有产品优势，持续关注用户反馈",
                "考虑拓展产品系列，满足不同用户需求",
                "加强品牌建设，提升用户忠诚度",
            ])
        
        return suggestions[:5]  # 最多返回5条
    
    def _pain_to_suggestion(self, category: str) -> str:
        """将痛点转换为改进建议"""
        suggestion_map = {
            "质地油腻": "🔬 建议研发更清爽的水感配方，或添加控油成分",
            "刺激过敏": "👩‍⚕️ 建议与皮肤科专家合作，强化安全性测试，针对敏感肌优化",
            "防晒效果差": "☀️ 建议升级防晒配方，增加UVA/UVB防护波段，或添加辅助防晒成分",
            "价格偏高": "💰 建议推出性价比更高的入门线产品，或通过促销活动降低使用门槛",
            "使用不便": "📦 建议优化包装设计，如更换喷头、增加使用说明等",
            "用量过多": "🔄 建议提升产品浓缩度，或优化吸收效率以减少用量",
            "搓泥现象": "🧪 建议调整配方成分相容性，改善产品吸收性",
            "泛白问题": "🎨 建议调整物理防晒剂比例，或加入调色因子使肤色更自然",
        }
        return suggestion_map.get(category, "")
    
    def _generate_summary(
        self,
        total: int,
        sentiment_dist: dict,
        avg_rating: float,
        themes: list[ThemeResult],
        pain_points: list[PainPoint],
    ) -> str:
        """生成分析摘要"""
        parts = []
        
        # 基本数据
        positive_pct = sentiment_dist.get("positive", 0)
        negative_pct = sentiment_dist.get("negative", 0)
        
        parts.append(
            f"共分析 {total} 条评论，平均评分 {avg_rating:.1f}/5.0"
        )
        parts.append(
            f"好评率 {positive_pct}%，差评率 {negative_pct}%"
        )
        
        # 主要主题
        if themes:
            main_themes = [t.topic for t in themes[:3]]
            parts.append(f"用户关注重点：{'、'.join(main_themes)}")
        
        # 主要痛点
        if pain_points:
            main_pains = [p.category for p in pain_points[:2] if p.severity == "high"]
            if main_pains:
                parts.append(f"核心痛点：{'、'.join(main_pains)}")
        
        return " | ".join(parts)
    
    def _empty_result(self, total: int) -> ReviewAnalysisResult:
        """生成空结果"""
        return ReviewAnalysisResult(
            total_reviews=total,
            sentiment_distribution={},
            avg_rating=0.0,
            common_themes=[],
            pain_points=[],
            improvement_suggestions=[],
            summary="暂无评论数据",
        )


# 全局工具实例
review_analysis_tool = ReviewAnalysisTool()
