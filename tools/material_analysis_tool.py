"""
Material Analysis Tool - 素材分析工具

功能：分析广告素材效果，识别高转化素材特征
分析维度：素材类型、标题、卖点、转化效果

设计模式：
1. 多维度分析：类型、标题、描述、CTR/CVR/ROI
2. 归因分析：识别影响转化的关键因素
3. 改进建议：基于数据提供素材优化方向
"""

from typing import Optional
from collections import Counter
from pydantic import BaseModel, Field

from database.advertising_models import ad_db
from app.logger import logger


# ==================== 数据模型 ====================

class MaterialInsight(BaseModel):
    """素材洞察"""
    category: str  # high_performer / low_performer / trend
    description: str
    supporting_data: dict = Field(default_factory=dict)


class MaterialAnalysisResult(BaseModel):
    """素材分析结果"""
    total_materials: int = 0
    material_types: dict = Field(default_factory=dict)  # {type: count}
    top_performers: list[dict] = Field(default_factory=list)  # 高表现素材
    low_performers: list[dict] = Field(default_factory=list)  # 低表现素材
    type_comparison: dict = Field(default_factory=dict)  # 类型对比
    title_analysis: dict = Field(default_factory=dict)  # 标题分析
    insights: list[MaterialInsight] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class MaterialAnalysisTool:
    """
    素材分析工具
    
    功能：
    1. 分析各类型素材的表现差异
    2. 识别高转化素材的特征
    3. 诊断低表现素材的问题
    4. 提供素材优化建议
    """

    # 素材类型定义
    MATERIAL_TYPES = {
        "image": {
            "name": "图片素材",
            " subtypes": ["主图", "场景图", "对比图", "卖点图", "细节图"],
        },
        "video": {
            "name": "视频素材",
            "subtypes": ["短视频", "测评视频", "直播切片", "教程视频"],
        },
        "copy": {
            "name": "文案素材",
            "subtypes": ["爆款文案", "种草文案", "知识文案", "情感文案"],
        },
    }

    # 高转化标题特征词
    HIGH_PERFORMANCE_WORDS = [
        "限时", "爆款", "立即", "今日", "特惠", "折扣",
        "测评", "真实", "分享", "必看", "值得",
        "对比", "效果", "前后", "肉眼可见",
        "宝妈", "真实体验", "深度测评",
    ]

    # 低转化标题特征词
    LOW_PERFORMANCE_WORDS = [
        "欢迎光临", "感谢", "敬请", "期待",
        "官方", "正品", "保障",
    ]

    def __init__(self):
        self.db = ad_db
        logger.info("[MaterialAnalysis] 素材分析工具初始化完成")

    # ==================== 核心分析方法 ====================

    def analyze_materials(
        self,
        campaign_id: Optional[int] = None,
        platform: Optional[str] = None,
        top_n: int = 10,
    ) -> MaterialAnalysisResult:
        """
        分析素材效果
        
        Args:
            campaign_id: 指定活动ID
            platform: 平台过滤
            top_n: 返回前N个素材
            
        Returns:
            MaterialAnalysisResult 分析结果
        """
        # 1. 获取素材数据
        materials = self._fetch_materials(campaign_id, platform)

        if not materials:
            return MaterialAnalysisResult(
                insights=[MaterialInsight(
                    category="info",
                    description="暂无素材数据"
                )]
            )

        # 2. 基础统计
        total = len(materials)
        type_counts = Counter(m["material_type"] for m in materials)

        # 3. 高/低表现素材
        sorted_by_roi = sorted(materials, key=lambda x: x["roi"], reverse=True)
        top_performers = sorted_by_roi[:top_n]
        low_performers = sorted_by_roi[-top_n:]

        # 4. 类型对比
        type_comparison = self._compare_by_type(materials)

        # 5. 标题分析
        title_analysis = self._analyze_titles(materials)

        # 6. 生成洞察
        insights = self._generate_insights(
            materials, type_comparison, top_performers, low_performers
        )

        # 7. 生成建议
        recommendations = self._generate_recommendations(insights, type_comparison)

        return MaterialAnalysisResult(
            total_materials=total,
            material_types=dict(type_counts),
            top_performers=[
                {
                    "name": m["material_name"],
                    "type": m["material_type"],
                    "ctr": m["ctr"],
                    "cvr": m["cvr"],
                    "roi": m["roi"],
                    "title": m.get("title", ""),
                }
                for m in top_performers
            ],
            low_performers=[
                {
                    "name": m["material_name"],
                    "type": m["material_type"],
                    "ctr": m["ctr"],
                    "cvr": m["cvr"],
                    "roi": m["roi"],
                    "title": m.get("title", ""),
                }
                for m in low_performers
            ],
            type_comparison=type_comparison,
            title_analysis=title_analysis,
            insights=insights,
            recommendations=recommendations,
        )

    def get_best_materials(
        self,
        platform: Optional[str] = None,
        material_type: Optional[str] = None,
        metric: str = "roi",
        limit: int = 5,
    ) -> list[dict]:
        """
        获取优质素材
        
        Args:
            platform: 平台过滤
            material_type: 素材类型过滤
            metric: 排序指标 (roi/ctr/cvr)
            limit: 返回数量
            
        Returns:
            优质素材列表
        """
        materials = self.db.get_top_materials(
            platform=platform, limit=limit, sort_by=metric
        )

        result = []
        for m in materials:
            if material_type and m["material_type"] != material_type:
                continue
            result.append({
                "id": m["id"],
                "name": m["material_name"],
                "type": m["material_type"],
                "ctr": m["ctr"],
                "cvr": m["cvr"],
                "roi": m["roi"],
                "campaign": m.get("campaign_name", ""),
            })

        return result[:limit]

    # ==================== 私有方法 ====================

    def _fetch_materials(
        self,
        campaign_id: Optional[int] = None,
        platform: Optional[str] = None,
    ) -> list[dict]:
        """获取素材数据"""
        if campaign_id:
            return self.db.get_materials_by_campaign(campaign_id)
        else:
            return self.db.get_top_materials(
                platform=platform, limit=100, sort_by="roi"
            )

    def _compare_by_type(self, materials: list[dict]) -> dict:
        """按类型对比素材表现"""
        type_stats = {}

        for material_type in self.MATERIAL_TYPES:
            type_materials = [
                m for m in materials
                if m["material_type"] == material_type
            ]

            if not type_materials:
                continue

            count = len(type_materials)
            avg_ctr = sum(m["ctr"] for m in type_materials) / count if count > 0 else 0
            avg_cvr = sum(m["cvr"] for m in type_materials) / count if count > 0 else 0
            avg_roi = sum(m["roi"] for m in type_materials) / count if count > 0 else 0

            type_stats[material_type] = {
                "count": count,
                "avg_ctr": round(avg_ctr, 4),
                "avg_cvr": round(avg_cvr, 4),
                "avg_roi": round(avg_roi, 2),
                "best_ctr": round(max(m["ctr"] for m in type_materials), 4),
                "best_roi": round(max(m["roi"] for m in type_materials), 2),
            }

        return type_stats

    def _analyze_titles(self, materials: list[dict]) -> dict:
        """分析素材标题特征"""
        titles_with_performance = []

        for m in materials:
            title = m.get("title", "") or m.get("material_name", "")
            titles_with_performance.append({
                "title": title,
                "roi": m["roi"],
                "ctr": m["ctr"],
                "is_high_performer": m["roi"] > 200,  # ROI > 200% 为高表现
            })

        # 统计高频词
        all_words = []
        high_performer_words = []
        low_performer_words = []

        for item in titles_with_performance:
            title = item["title"]
            # 简单分词（中文按字，英文按词）
            words = list(title) + title.split()

            all_words.extend(words)

            if item["is_high_performer"]:
                high_performer_words.extend(words)
            else:
                low_performer_words.extend(words)

        high_word_freq = Counter(high_performer_words).most_common(10)
        low_word_freq = Counter(low_performer_words).most_common(10)

        # 高表现素材的标题特征
        high_titles = [
            t["title"] for t in titles_with_performance
            if t["is_high_performer"]
        ][:5]

        return {
            "high_performer_keywords": high_word_freq[:5],
            "low_performer_keywords": low_word_freq[:5],
            "high_performer_titles": high_titles,
            "total_titles_analyzed": len(titles_with_performance),
        }

    def _generate_insights(
        self,
        materials: list[dict],
        type_comparison: dict,
        top_performers: list[dict],
        low_performers: list[dict],
    ) -> list[MaterialInsight]:
        """生成素材洞察"""
        insights = []

        # 1. 类型表现差异
        if len(type_comparison) >= 2:
            sorted_types = sorted(
                type_comparison.items(),
                key=lambda x: x[1]["avg_roi"],
                reverse=True,
            )
            best_type = sorted_types[0]
            worst_type = sorted_types[-1]

            if best_type[1]["avg_roi"] > worst_type[1]["avg_roi"] * 1.5:
                insights.append(MaterialInsight(
                    category="type_difference",
                    description=f"{best_type[0]}类素材平均ROI({best_type[1]['avg_roi']:.0f}%)明显优于{worst_type[0]}类({worst_type[1]['avg_roi']:.0f}%)",
                    supporting_data={
                        "best_type": best_type[0],
                        "best_roi": best_type[1]["avg_roi"],
                        "worst_type": worst_type[0],
                        "worst_roi": worst_type[1]["avg_roi"],
                    },
                ))

        # 2. 高转化素材特征
        if top_performers:
            best_roi_material = top_performers[0]
            insights.append(MaterialInsight(
                category="high_performer",
                description=f"最佳素材「{best_roi_material['material_name']}」ROI高达{best_roi_material['roi']:.0f}%",
                supporting_data={
                    "material": best_roi_material["material_name"],
                    "roi": best_roi_material["roi"],
                    "ctr": best_roi_material["ctr"],
                    "cvr": best_roi_material["cvr"],
                    "type": best_roi_material["material_type"],
                },
            ))

        # 3. 低表现素材问题
        poor_performers = [m for m in low_performers if m["roi"] < 100]
        if poor_performers:
            insights.append(MaterialInsight(
                category="low_performer",
                description=f"{len(poor_performers)}个素材ROI低于100%，建议优化或替换",
                supporting_data={
                    "count": len(poor_performers),
                    "lowest_roi": min(m["roi"] for m in poor_performers),
                },
            ))

        # 4. 标题特征洞察
        titles_analysis = self._analyze_titles(materials)
        if titles_analysis["high_performer_keywords"]:
            top_keywords = [w for w, _ in titles_analysis["high_performer_keywords"][:3]]
            insights.append(MaterialInsight(
                category="title_insight",
                description=f"高表现素材标题常用词: {', '.join(top_keywords)}",
                supporting_data={"keywords": top_keywords},
            ))

        if not insights:
            insights.append(MaterialInsight(
                category="info",
                description="素材表现整体均衡，建议持续监控",
            ))

        return insights

    def _generate_recommendations(
        self,
        insights: list[MaterialInsight],
        type_comparison: dict,
    ) -> list[str]:
        """生成素材优化建议"""
        recommendations = []

        # 基于类型差异的建议
        for insight in insights:
            if insight.category == "type_difference":
                data = insight.supporting_data
                recommendations.append(
                    f"增加{data['best_type']}素材的制作，减少{data['worst_type']}的投放"
                )
            elif insight.category == "low_performer":
                recommendations.append(
                    "清理ROI低于100%的素材，释放预算给高表现素材"
                )
            elif insight.category == "title_insight":
                keywords = insight.supporting_data.get("keywords", [])
                if keywords:
                    recommendations.append(
                        f"在新素材标题中参考使用高表现词汇: {', '.join(keywords)}"
                    )

        # 通用建议
        if not recommendations:
            recommendations.append("继续保持当前素材策略，建议A/B测试新创意")

        recommendations.append("建议每7天更新素材库，保持内容新鲜度")

        return recommendations


# 全局工具实例
material_analysis_tool = MaterialAnalysisTool()
