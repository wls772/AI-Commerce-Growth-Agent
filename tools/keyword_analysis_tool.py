"""
Keyword Analysis Tool - 关键词分析工具

功能：分析商品关键词、搜索词、热门卖点
输出：核心关键词、长尾词、搜索热度、竞争难度

设计模式：
1. 电商关键词库（内置行业关键词）
2. 搜索热度估算（基于关键词特征）
3. 关键词竞争度评估
4. 长尾词机会识别
"""

import re
from typing import Optional
from collections import Counter

from pydantic import BaseModel, Field

from app.logger import logger


# ==================== 数据模型 ====================

class KeywordInfo(BaseModel):
    """关键词信息"""
    keyword: str
    search_volume: str = "中"  # 高/中/低
    competition: str = "中"  # 高/中/低
    opportunity: str = "中"  # 高/中/低
    category: str = "core"  # core/long_tail/trend


class KeywordAnalysisResult(BaseModel):
    """关键词分析结果"""
    product: str
    category: str
    core_keywords: list[KeywordInfo] = Field(default_factory=list)
    hot_selling_points: list[KeywordInfo] = Field(default_factory=list)
    long_tail_keywords: list[KeywordInfo] = Field(default_factory=list)
    trend_keywords: list[KeywordInfo] = Field(default_factory=list)
    total_keywords: int = 0
    coverage_score: float = 0.0  # 关键词覆盖率 0-1


class KeywordAnalysisTool:
    """
    关键词分析工具
    
    功能：
    1. 分析商品核心关键词
    2. 识别热门卖点关键词
    3. 挖掘长尾关键词机会
    4. 评估关键词搜索热度
    5. 计算关键词覆盖率
    """
    
    # 电商行业关键词词典
    INDUSTRY_KEYWORDS = {
        "防晒霜": {
            "core": ["防晒霜", "防晒", "SPF50+", "防晒乳", "防晒喷雾"],
            "selling": ["不油腻", "防水防汗", "轻薄", "敏感肌", "儿童专用", "物理防晒"],
            "long_tail": ["防晒霜推荐", "防晒霜测评", "防晒霜哪个好", "防晒霜排行榜", "防晒霜成分"],
            "trend": ["2024新款", "爆款", "网红同款", "李佳琦推荐", "618特价"],
        },
        "奶粉": {
            "core": ["奶粉", "婴儿奶粉", "婴幼儿奶粉", "配方奶粉"],
            "selling": ["接近母乳", "易消化", "增强免疫", "DHA", "益生菌", "有机"],
            "long_tail": ["奶粉品牌推荐", "奶粉哪个好", "奶粉测评", "奶粉成分分析"],
            "trend": ["进口奶粉", "草饲奶粉", "A2奶粉", "水解奶粉"],
        },
        "美妆": {
            "core": ["口红", "粉底", "眼影", "遮瑕", "散粉"],
            "selling": ["持久", "不脱色", "哑光", "滋润", "控油", "防晒"],
            "long_tail": ["口红推荐", "口红试色", "粉底液测评", "持妆粉底液"],
            "trend": ["新款首发", "限定色号", "断货色", "明星同款"],
        },
        "默认": {
            "core": [],
            "selling": ["高品质", "好体验", "专业", "可靠"],
            "long_tail": ["推荐", "测评", "哪个好", "选购指南"],
            "trend": ["新款", "爆款", "限时优惠", "热销"],
        },
    }
    
    # 平台关键词适配
    PLATFORM_MODIFIERS = {
        "淘宝": ["淘宝", "天猫", "官方旗舰店", "正品"],
        "京东": ["京东", "自营", "正品保障"],
        "小红书": ["小红书", "种草", "测评", "分享"],
        "抖音": ["抖音", "直播推荐", "爆款", "短视频同款"],
        "拼多多": ["拼多多", "百亿补贴", "特价"],
    }

    def __init__(self):
        """初始化关键词分析工具"""
        pass

    # ==================== 核心方法 ====================

    def analyze_keywords(
        self,
        product: str,
        category: str = "",
        platform: str = "",
        selling_points: list[str] = None,
    ) -> KeywordAnalysisResult:
        """
        分析商品关键词

        Args:
            product: 商品名称
            category: 商品品类
            platform: 目标平台
            selling_points: 卖点列表

        Returns:
            KeywordAnalysisResult
        """
        logger.info(f"[KeywordAnalysis] 分析关键词: product='{product}', category='{category}'")

        selling_points = selling_points or []
        
        # 确定关键词库
        keyword_dict = self._get_keyword_dict(product, category)
        
        # 分析各类关键词
        core_keywords = self._analyze_core_keywords(product, keyword_dict)
        hot_selling_points = self._analyze_selling_points(selling_points, keyword_dict)
        long_tail_keywords = self._analyze_long_tail(product, keyword_dict)
        trend_keywords = self._analyze_trend(product, keyword_dict, platform)
        
        # 计算覆盖率
        all_keywords = core_keywords + hot_selling_points + long_tail_keywords + trend_keywords
        coverage_score = self._calculate_coverage(all_keywords, product)
        
        return KeywordAnalysisResult(
            product=product,
            category=category or self._detect_category(product),
            core_keywords=core_keywords,
            hot_selling_points=hot_selling_points,
            long_tail_keywords=long_tail_keywords,
            trend_keywords=trend_keywords,
            total_keywords=len(all_keywords),
            coverage_score=coverage_score,
        )

    def extract_search_terms(self, title: str) -> list[str]:
        """
        从标题中提取搜索词

        Args:
            title: 商品标题

        Returns:
            搜索词列表
        """
        logger.info(f"[KeywordAnalysis] 提取搜索词: title='{title}'")
        
        # 分词提取（简单的按常见词切分）
        terms = []
        
        # 提取品牌/品类词
        words = re.findall(r'[\u4e00-\u9fa5]+|[A-Za-z]+[0-9+]*', title)
        for i in range(len(words)):
            # 单个词
            if len(words[i]) >= 2:
                terms.append(words[i])
            # 相邻两词组合
            if i + 1 < len(words):
                combined = words[i] + words[i + 1]
                if len(combined) >= 3:
                    terms.append(combined)
        
        # 去重并保持顺序
        seen = set()
        unique_terms = []
        for t in terms:
            if t not in seen:
                seen.add(t)
                unique_terms.append(t)
        
        return unique_terms[:10]

    def score_keyword_coverage(
        self, content: str, product: str, selling_points: list[str] = None
    ) -> float:
        """
        计算内容关键词覆盖率

        Args:
            content: 内容文本
            product: 商品名称
            selling_points: 卖点列表

        Returns:
            覆盖率 0-1
        """
        logger.info(f"[KeywordAnalysis] 计算覆盖率: product='{product}'")
        
        selling_points = selling_points or []
        keyword_dict = self._get_keyword_dict(product, "")
        
        # 统计出现的关键词
        all_expected = (
            keyword_dict.get("core", [])
            + keyword_dict.get("selling", [])
            + keyword_dict.get("long_tail", [])
        )
        
        # 加入商品名和卖点
        if product not in all_expected:
            all_expected.append(product)
        for sp in selling_points:
            if sp not in all_expected:
                all_expected.append(sp)
        
        if not all_expected:
            return 0.0
        
        # 计算覆盖率
        content_lower = content.lower()
        found = sum(1 for kw in all_expected if kw.lower() in content_lower)
        coverage = round(found / len(all_expected), 3)
        
        return min(coverage, 1.0)

    # ==================== 内部方法 ====================

    def _get_keyword_dict(self, product: str, category: str) -> dict:
        """获取关键词词典"""
        # 先尝试品类匹配
        if category and category in self.INDUSTRY_KEYWORDS:
            return self.INDUSTRY_KEYWORDS[category]
        
        # 再尝试商品名匹配
        for key in self.INDUSTRY_KEYWORDS:
            if key != "默认" and key in product:
                return self.INDUSTRY_KEYWORDS[key]
        
        return self.INDUSTRY_KEYWORDS["默认"]

    def _detect_category(self, product: str) -> str:
        """检测商品品类"""
        for key in self.INDUSTRY_KEYWORDS:
            if key != "默认" and key in product:
                return key
        return "默认"

    def _analyze_core_keywords(self, product: str, keyword_dict: dict) -> list[KeywordInfo]:
        """分析核心关键词"""
        core_kw = keyword_dict.get("core", [])
        
        # 将商品名加入核心词
        if product not in core_kw:
            core_kw.insert(0, product)
        
        results = []
        for kw in core_kw[:6]:
            # 核心词通常搜索量大、竞争高
            results.append(KeywordInfo(
                keyword=kw,
                search_volume="高" if kw == product or len(kw) <= 4 else "中",
                competition="高",
                opportunity="中",
                category="core",
            ))
        
        return results

    def _analyze_selling_points(
        self, selling_points: list[str], keyword_dict: dict
    ) -> list[KeywordInfo]:
        """分析卖点关键词"""
        # 合并用户提供的卖点和词典卖点
        dict_selling = keyword_dict.get("selling", [])
        all_selling = list(set(selling_points + dict_selling))
        
        results = []
        for sp in all_selling[:6]:
            results.append(KeywordInfo(
                keyword=sp,
                search_volume="中",
                competition="中",
                opportunity="高",  # 卖点词机会大
                category="selling",
            ))
        
        return results

    def _analyze_long_tail(self, product: str, keyword_dict: dict) -> list[KeywordInfo]:
        """分析长尾关键词"""
        long_tail = keyword_dict.get("long_tail", [])
        
        results = []
        for kw in long_tail[:4]:
            results.append(KeywordInfo(
                keyword=kw,
                search_volume="低",
                competition="低",
                opportunity="高",  # 长尾词机会大
                category="long_tail",
            ))
        
        return results

    def _analyze_trend(
        self, product: str, keyword_dict: dict, platform: str
    ) -> list[KeywordInfo]:
        """分析趋势关键词"""
        trend_kw = keyword_dict.get("trend", [])
        
        # 添加平台相关的趋势词
        if platform and platform in self.PLATFORM_MODIFIERS:
            trend_kw.extend(self.PLATFORM_MODIFIERS[platform])
        
        results = []
        for kw in list(set(trend_kw))[:4]:
            results.append(KeywordInfo(
                keyword=kw,
                search_volume="高",
                competition="中",
                opportunity="高",
                category="trend",
            ))
        
        return results

    def _calculate_coverage(
        self, keywords: list[KeywordInfo], product: str
    ) -> float:
        """计算关键词覆盖率"""
        if not keywords:
            return 0.0
        
        # 计算各类关键词的覆盖
        categories = Counter(kw.category for kw in keywords)
        category_count = len(categories)
        
        # 基础分：有内容就有分
        base_score = min(len(keywords) / 15, 0.5)
        
        # 分类多样性加分
        diversity_score = category_count / 4 * 0.3
        
        # 包含商品名加分
        product_score = 0.2 if any(product in kw.keyword for kw in keywords) else 0.0
        
        return round(min(base_score + diversity_score + product_score, 1.0), 3)


# 全局实例
keyword_analysis_tool = KeywordAnalysisTool()
