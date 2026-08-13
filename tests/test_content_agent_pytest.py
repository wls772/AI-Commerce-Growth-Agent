"""
Content Agent 单元测试
测试内容营销Agent的核心功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from agents.content_agent import (
    content_agent_node,
    _extract_product,
    _extract_platform,
    _extract_goal,
    _extract_brand_tone,
    _extract_selling_points,
    _extract_target_user,
    _extract_pain_points,
    _extract_differentiation,
    _detect_category,
)
from states.agent_state import AgentState, AgentName, TaskType, create_initial_state


class TestContentAgentNode:
    """测试Content Agent节点"""

    def test_content_agent_with_explicit_params(self):
        """测试使用显式参数生成内容"""
        state = create_initial_state(
            user_query="生成儿童防晒霜618小红书推广内容",
            content_product="儿童防晒霜",
            content_platform="小红书",
            content_goal="618大促",
        )
        
        result = content_agent_node(state)
        content_result = result.get("content_result", {})
        
        assert content_result is not None
        assert "content_summary" in content_result
        assert "titles" in content_result
        assert "xiaohongshu" in content_result
        assert "content_score" in content_result
        assert "recommendations" in content_result
        
        # 检查Agent已使用
        assert AgentName.CONTENT_AGENT in result.get("agents_used", [])

    def test_content_agent_extracts_product_from_query(self):
        """测试从查询中自动提取商品"""
        state = create_initial_state(
            user_query="帮我做婴儿奶粉的淘宝详情页",
        )
        
        result = content_agent_node(state)
        content_result = result.get("content_result", {})
        
        assert content_result is not None
        titles = content_result.get("titles", [])
        assert len(titles) > 0

    def test_content_agent_with_knowledge_context(self):
        """测试带知识增强的内容生成"""
        state = create_initial_state(
            user_query="帮我设计婴儿奶粉淘宝详情页",
            content_product="婴儿奶粉",
            content_platform="淘宝",
        )
        state["knowledge_context"] = "品牌定位：专业安全。核心卖点：接近母乳、DHA、益生菌。目标用户：宝妈。"
        
        result = content_agent_node(state)
        content_result = result.get("content_result", {})
        
        assert content_result is not None
        summary = content_result.get("content_summary", "")
        assert summary != ""

    def test_content_agent_with_competitive_context(self):
        """测试带竞品信息的内容生成"""
        state = create_initial_state(
            user_query="生成儿童防晒霜小红书内容",
            content_product="儿童防晒霜",
        )
        state["competitive_result"] = {
            "feature_analysis": {
                "common_features": [
                    {"feature": "SPF50+", "frequency": 3},
                    {"feature": "温和不刺激", "frequency": 2},
                ]
            },
            "review_analysis": {
                "pain_points": [
                    {"description": "担心防晒效果不好", "category": "效果"},
                ]
            },
            "opportunities": ["高端儿童防晒市场空白"],
        }
        
        result = content_agent_node(state)
        content_result = result.get("content_result", {})
        
        assert content_result is not None

    def test_content_agent_without_product_uses_query(self):
        """测试无商品时使用查询作为降级"""
        state = create_initial_state(
            user_query="你好世界",
        )
        
        result = content_agent_node(state)
        content_result = result.get("content_result", {})
        
        # Agent使用查询作为商品名进行降级生成
        assert content_result is not None
        assert "content_summary" in content_result

    def test_content_agent_result_structure(self):
        """测试结果结构完整性"""
        state = create_initial_state(
            user_query="生成防晒霜淘宝推广内容",
            content_product="防晒霜",
            content_platform="淘宝",
        )
        
        result = content_agent_node(state)
        content_result = result.get("content_result", {})
        
        # 检查所有必需的字段
        assert isinstance(content_result.get("titles"), list)
        assert isinstance(content_result.get("detail_pages"), list)
        assert isinstance(content_result.get("xiaohongshu"), dict)
        assert isinstance(content_result.get("recommendations"), list)
        
        # 检查内容评分结构
        score = content_result.get("content_score", {})
        assert "overall_score" in score
        assert "relevance" in score
        assert "marketing_power" in score


class TestProductExtraction:
    """测试商品提取"""

    def test_extract_product_with_action_words(self):
        """测试带动作词的商品提取"""
        result = _extract_product("生成儿童防晒霜内容")
        assert "儿童防晒霜" in result

    def test_extract_product_with_platform(self):
        """测试带平台词的商品提取"""
        result = _extract_product("做婴儿奶粉淘宝详情页")
        assert "婴儿奶粉" in result

    def test_extract_product_empty_returns_query(self):
        """测试空商品返回原查询"""
        result = _extract_product("生成")
        assert len(result) > 0


class TestPlatformExtraction:
    """测试平台提取"""

    def test_extract_xiaohongshu(self):
        """测试小红书平台识别"""
        result = _extract_platform("小红书种草笔记")
        assert result == "小红书"

    def test_extract_taobao(self):
        """测试淘宝平台识别"""
        result = _extract_platform("淘宝详情页")
        assert result == "淘宝"

    def test_extract_douyin(self):
        """测试抖音平台识别"""
        result = _extract_platform("抖音短视频脚本")
        assert result == "抖音"

    def test_extract_default(self):
        """测试默认平台"""
        result = _extract_platform("普通内容生成")
        assert result == "淘宝"


class TestGoalExtraction:
    """测试目标提取"""

    def test_extract_618_goal(self):
        """测试618目标识别"""
        result = _extract_goal("618大促推广")
        assert result == "618"

    def test_extract_double11_goal(self):
        """测试双11目标识别"""
        result = _extract_goal("双11活动内容")
        assert result == "双11"

    def test_extract_new_product_goal(self):
        """测试新品上市目标"""
        result = _extract_goal("新品首发推广")
        assert result == "新品上市"

    def test_extract_default_goal(self):
        """测试默认目标"""
        result = _extract_goal("普通推广内容")
        assert result == "日常推广"


class TestBrandToneExtraction:
    """测试品牌调性提取"""

    def test_extract_from_knowledge(self):
        """测试从知识中提取品牌调性"""
        context = "品牌定位：专业安全。核心卖点：天然有机。"
        result = _extract_brand_tone(context)
        assert "专业" in result or "安全" in result

    def test_extract_empty_context(self):
        """测试空知识上下文"""
        result = _extract_brand_tone("")
        assert result == "专业可靠"


class TestSellingPointsExtraction:
    """测试卖点提取"""

    def test_extract_from_knowledge(self):
        """测试从知识中提取卖点"""
        context = "产品特点：SPF50+高倍防晒，温和不刺激，敏感肌可用。"
        result = _extract_selling_points("防晒霜", context, {})
        assert len(result) > 0
        assert any("SPF50" in p for p in result)

    def test_extract_with_competitive(self):
        """测试带竞品信息的卖点提取"""
        context = "产品特点：保湿美白。"
        competitive = {
            "feature_analysis": {
                "common_features": [
                    {"feature": "持久", "frequency": 3},
                ]
            }
        }
        result = _extract_selling_points("面霜", context, competitive)
        assert len(result) > 0

    def test_extract_default(self):
        """测试默认卖点"""
        result = _extract_selling_points("普通产品", "", {})
        assert len(result) > 0


class TestTargetUserExtraction:
    """测试目标用户提取"""

    def test_extract_mom_from_knowledge(self):
        """测试从知识中提取宝妈用户"""
        context = "产品专为宝妈设计，适合宝宝使用。"
        result = _extract_target_user(context, {})
        assert result == "宝妈"

    def test_extract_default(self):
        """测试默认目标用户"""
        result = _extract_target_user("", {})
        assert result == "目标消费者"


class TestCategoryDetection:
    """测试品类检测"""

    def test_detect_sunscreen(self):
        """测试防晒霜品类"""
        result = _detect_category("儿童防晒霜")
        assert result == "防晒霜"

    def test_detect_milk_powder(self):
        """测试奶粉品类"""
        result = _detect_category("婴儿奶粉")
        assert result == "奶粉"

    def test_detect_default(self):
        """测试默认品类"""
        result = _detect_category("未知产品")
        assert result == "通用"


class TestContentScore:
    """测试内容评分"""

    def test_content_has_score(self):
        """测试内容有评分"""
        state = create_initial_state(
            user_query="生成防晒霜内容",
            content_product="防晒霜",
        )
        
        result = content_agent_node(state)
        content_result = result.get("content_result", {})
        score = content_result.get("content_score", {})
        
        assert score is not None
        assert "overall_score" in score
        assert score["overall_score"] > 0

    def test_content_has_recommendations(self):
        """测试内容有优化建议"""
        state = create_initial_state(
            user_query="生成面霜推广内容",
            content_product="面霜",
        )
        
        result = content_agent_node(state)
        content_result = result.get("content_result", {})
        
        # 至少有一条建议
        recommendations = content_result.get("recommendations", [])
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
