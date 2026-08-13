"""
Agent状态单元测试
测试AgentState、状态工厂、结果结构
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from states.agent_state import (
    AgentState,
    SalesResult,
    UserResult,
    StrategyResult,
    TaskType,
    AgentName,
    create_initial_state,
)


class TestAgentState:
    """测试AgentState结构"""

    def test_state_creation(self):
        """测试状态创建"""
        state = AgentState(
            user_query="测试查询",
            task_type="",
            agents_to_call=[],
            agents_used=[],
        )
        assert state["user_query"] == "测试查询"

    def test_state_optional_fields(self):
        """测试可选字段"""
        state = AgentState(user_query="测试")
        assert state.get("file_name") is None
        assert state.get("sales_result") is None
        assert state.get("final_report") is None


class TestInitialStateFactory:
    """测试初始状态工厂"""

    def test_create_basic_state(self):
        """测试创建基础状态"""
        state = create_initial_state("分析销售")
        assert state["user_query"] == "分析销售"
        assert state["task_type"] == ""
        assert state["agents_to_call"] == []
        assert state["agents_used"] == []
        assert state["sales_result"] is None
        assert state["user_result"] is None
        assert state["strategy_result"] is None
        assert state["final_report"] == ""
        assert state["report_summary"] == ""
        assert state["error"] is None

    def test_create_state_with_file(self):
        """测试创建带文件的状态"""
        file_content = b"test content"
        state = create_initial_state("分析数据", "test.xlsx", file_content)
        assert state["file_name"] == "test.xlsx"
        assert state["file_content"] == file_content

    def test_create_state_without_file(self):
        """测试创建无文件状态"""
        state = create_initial_state("查询")
        assert state["file_name"] is None
        assert state["file_content"] is None


class TestSalesResult:
    """测试销售结果结构"""

    def test_sales_result_creation(self):
        """测试创建销售结果"""
        result = SalesResult(
            sales_summary="销售摘要",
            key_metrics={"total_revenue": 10000},
            problems=["问题1"],
            data_insights=["洞察1"],
        )
        assert result["sales_summary"] == "销售摘要"
        assert result["key_metrics"]["total_revenue"] == 10000
        assert len(result["problems"]) == 1

    def test_sales_result_optional(self):
        """测试可选字段"""
        result = SalesResult(sales_summary="摘要")
        assert "key_metrics" not in result


class TestUserResult:
    """测试用户结果结构"""

    def test_user_result_creation(self):
        """测试创建用户结果"""
        result = UserResult(
            user_profile="用户画像",
            user_segments={"high_value": 10},
            user_insights=["洞察1"],
        )
        assert result["user_profile"] == "用户画像"
        assert result["user_segments"]["high_value"] == 10


class TestStrategyResult:
    """测试策略结果结构"""

    def test_strategy_result_creation(self):
        """测试创建策略结果"""
        result = StrategyResult(
            strategy_summary="策略摘要",
            recommendations=["建议1", "建议2"],
            action_plan=[{"phase": "短期", "actions": ["行动1"]}],
        )
        assert result["strategy_summary"] == "策略摘要"
        assert len(result["recommendations"]) == 2
        assert len(result["action_plan"]) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
