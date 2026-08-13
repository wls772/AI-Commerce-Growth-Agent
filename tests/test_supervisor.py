"""
Supervisor Agent 单元测试
测试意图识别、任务分发功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from agents.supervisor_agent import (
    identify_intent,
    _check_combined_intent,
    _resolve_combined_task,
    _calculate_intent_score,
    supervisor_node,
)
from states.agent_state import AgentState, TaskType, AgentName, create_initial_state


class TestIntentRecognition:
    """测试意图识别"""

    def test_sales_analysis_intent(self):
        """测试销售分析意图识别"""
        task_type, agents = identify_intent("分析一下我们最近的销售情况")
        assert task_type == TaskType.SALES_ANALYSIS
        assert AgentName.SALES_AGENT in agents

    def test_user_analysis_intent(self):
        """测试用户分析意图识别"""
        task_type, agents = identify_intent("分析我们的用户画像和复购情况")
        assert task_type == TaskType.USER_ANALYSIS
        assert AgentName.USER_AGENT in agents

    def test_growth_strategy_intent(self):
        """测试增长策略意图识别"""
        task_type, agents = identify_intent("如何提升销量和用户转化率")
        assert task_type == TaskType.GROWTH_STRATEGY
        assert AgentName.STRATEGY_AGENT in agents

    def test_combined_intent_cause_and_solution(self):
        """测试组合意图：原因分析+解决方案"""
        task_type, agents = identify_intent("为什么销售下降，怎么解决")
        assert task_type == TaskType.COMBINED
        assert AgentName.SALES_AGENT in agents

    def test_combined_intent_problem_solution(self):
        """测试组合意图：问题+解决方案"""
        task_type, agents = identify_intent("用户复购率低怎么办")
        assert task_type == TaskType.COMBINED

    def test_empty_query_defaults_to_sales(self):
        """测试空查询默认返回销售分析"""
        task_type, agents = identify_intent("测试abc123无法识别的查询xyz")
        assert task_type == TaskType.SALES_ANALYSIS


class TestCombinedIntent:
    """测试组合意图检测"""

    def test_combined_with_keyword(self):
        """测试通过关键词触发组合"""
        assert _check_combined_intent("分析销售下降的原因") is True

    def test_combined_with_cause_and_solution(self):
        """测试原因+解决方案模式"""
        assert _check_combined_intent("为什么转化率下降，如何提升") is True

    def test_combined_with_problem_indicator(self):
        """测试问题指标模式"""
        assert _check_combined_intent("复购率低怎么办") is True

    def test_not_combined_single_intent(self):
        """测试单一意图不应被判定为组合"""
        assert _check_combined_intent("分析用户画像") is False


class TestIntentScoring:
    """测试意图评分"""

    def test_score_with_long_keyword(self):
        """测试长关键词权重更高"""
        score = _calculate_intent_score("销售分析", ["销售分析"])
        assert score == 3  # 3字关键词 +3

    def test_score_with_two_char_keyword(self):
        """测试双字词权重"""
        score = _calculate_intent_score("销售数据", ["销售"])
        assert score == 2  # 双字词 +2

    def test_score_with_single_char(self):
        """测试单字关键词"""
        score = _calculate_intent_score("用户分析", ["户"])
        assert score == 1  # 单字 +1

    def test_score_no_match(self):
        """测试无匹配"""
        score = _calculate_intent_score("测试查询", ["销售", "用户"])
        assert score == 0


class TestSupervisorNode:
    """测试Supervisor节点"""

    def test_supervisor_node_execution(self):
        """测试Supervisor节点执行"""
        state = create_initial_state("分析销售数据")
        result = supervisor_node(state)

        assert result.get("task_type") != ""
        assert len(result.get("agents_to_call", [])) > 0
        assert AgentName.SUPERVISOR in result.get("agents_used", [])

    def test_supervisor_node_empty_query(self):
        """测试空查询处理"""
        state = create_initial_state("")
        result = supervisor_node(state)

        assert result.get("error") == "用户查询为空"
        assert result.get("task_type") == TaskType.SALES_ANALYSIS


class TestTaskConstants:
    """测试任务类型常量"""

    def test_task_types(self):
        """测试任务类型常量"""
        assert TaskType.SALES_ANALYSIS == "sales_analysis"
        assert TaskType.USER_ANALYSIS == "user_analysis"
        assert TaskType.GROWTH_STRATEGY == "growth_strategy"
        assert TaskType.COMBINED == "combined"

    def test_agent_names(self):
        """测试Agent名称常量"""
        assert AgentName.SUPERVISOR == "supervisor"
        assert AgentName.SALES_AGENT == "sales_agent"
        assert AgentName.USER_AGENT == "user_agent"
        assert AgentName.STRATEGY_AGENT == "strategy_agent"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
