"""
多Agent工作流集成测试
测试完整的LangGraph工作流执行
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from agents.graph import (
    multi_agent_graph,
    report_generator_node,
    route_after_supervisor,
    route_after_knowledge,
    route_after_agent,
)
from states.agent_state import (
    AgentState,
    AgentName,
    create_initial_state,
)


class TestGraphCreation:
    """测试图创建"""

    def test_graph_exists(self):
        """测试图实例存在"""
        assert multi_agent_graph is not None

    def test_graph_invocable(self):
        """测试图可调用"""
        state = create_initial_state("测试")
        result = multi_agent_graph.invoke(state)
        assert isinstance(result, dict)


class TestSalesAnalysisFlow:
    """测试销售分析流程"""

    def test_sales_analysis_completes(self):
        """测试销售分析完整流程"""
        state = create_initial_state("分析销售数据表现")
        result = multi_agent_graph.invoke(state)

        assert result.get("task_type") == "sales_analysis"
        assert "supervisor" in result.get("agents_used", [])
        assert "sales_agent" in result.get("agents_used", [])
        assert result.get("final_report") != ""
        assert result.get("report_summary") != ""

    def test_sales_agent_produces_result(self):
        """测试Sales Agent产生结果"""
        state = create_initial_state("销售分析")
        result = multi_agent_graph.invoke(state)

        sales_result = result.get("sales_result")
        assert sales_result is not None
        assert "sales_summary" in sales_result


class TestUserAnalysisFlow:
    """测试用户分析流程"""

    def test_user_analysis_completes(self):
        """测试用户分析完整流程"""
        state = create_initial_state("分析用户画像和复购行为")
        result = multi_agent_graph.invoke(state)

        assert result.get("task_type") == "user_analysis"
        assert "user_agent" in result.get("agents_used", [])
        assert result.get("final_report") != ""


class TestStrategyFlow:
    """测试策略流程"""

    def test_strategy_completes(self):
        """测试策略分析完整流程"""
        state = create_initial_state("如何提升转化率")
        result = multi_agent_graph.invoke(state)

        assert result.get("task_type") == "growth_strategy"
        assert "strategy_agent" in result.get("agents_used", [])
        assert result.get("strategy_result") is not None


class TestCombinedFlow:
    """测试综合分析流程"""

    def test_combined_analysis_runs_multiple_agents(self):
        """测试综合分析运行多个Agent"""
        state = create_initial_state("为什么销售下降，怎么解决")
        result = multi_agent_graph.invoke(state)

        assert result.get("task_type") == "combined"
        agents_used = result.get("agents_used", [])
        assert len(agents_used) >= 3  # supervisor + 2 professional agents

    def test_combined_produces_integrated_report(self):
        """测试综合分析产生整合报告"""
        state = create_initial_state("用户复购率低怎么办")
        result = multi_agent_graph.invoke(state)

        assert result.get("final_report") != ""
        assert len(result.get("final_report", "")) > 100


class TestReportGenerator:
    """测试报告生成器"""

    def test_report_generator_with_sales_data(self):
        """测试有销售数据的报告生成"""
        state = create_initial_state("分析销售")
        state["sales_result"] = {
            "sales_summary": "测试销售摘要",
            "key_metrics": {"total_revenue": 50000},
            "problems": ["问题1"],
            "data_insights": ["洞察1"],
        }
        state["task_type"] = "sales_analysis"
        state["agents_used"] = ["supervisor", "sales_agent"]

        result = report_generator_node(state)
        assert result.get("final_report") != ""
        assert "销售分析" in result.get("final_report", "")

    def test_report_generator_with_strategy_data(self):
        """测试有策略数据的报告生成"""
        state = create_initial_state("策略建议")
        state["strategy_result"] = {
            "strategy_summary": "测试策略摘要",
            "recommendations": ["建议1", "建议2"],
            "action_plan": [{"phase": "短期", "actions": ["行动1"]}],
        }
        state["task_type"] = "growth_strategy"
        state["agents_used"] = ["supervisor", "strategy_agent"]

        result = report_generator_node(state)
        assert "增长策略" in result.get("final_report", "")


class TestRouting:
    """测试路由逻辑"""

    def test_route_after_knowledge_to_sales(self):
        """测试知识检索后路由到Sales Agent"""
        state = create_initial_state("销售分析")
        state["agents_to_call"] = [AgentName.SALES_AGENT]
        state["agents_used"] = [AgentName.SUPERVISOR, AgentName.KNOWLEDGE_AGENT]

        next_node = route_after_knowledge(state)
        assert next_node == AgentName.SALES_AGENT

    def test_route_after_knowledge_to_report(self):
        """测试知识检索后路由到报告生成（无Agent需要调用）"""
        state = create_initial_state("测试")
        state["agents_to_call"] = []
        state["agents_used"] = [AgentName.SUPERVISOR, AgentName.KNOWLEDGE_AGENT]

        next_node = route_after_knowledge(state)
        assert next_node == AgentName.REPORT_GENERATOR

    def test_route_after_sales_to_user(self):
        """测试Sales Agent后路由到User Agent"""
        state = create_initial_state("综合分析")
        state["agents_to_call"] = [AgentName.SALES_AGENT, AgentName.USER_AGENT]
        state["agents_used"] = [AgentName.SUPERVISOR, AgentName.SALES_AGENT]

        next_node = route_after_agent(state, AgentName.SALES_AGENT)
        assert next_node == AgentName.USER_AGENT

    def test_route_after_all_agents_to_report(self):
        """测试所有Agent完成后路由到报告"""
        state = create_initial_state("分析")
        state["agents_to_call"] = [AgentName.SALES_AGENT]
        state["agents_used"] = [AgentName.SUPERVISOR, AgentName.SALES_AGENT]

        next_node = route_after_agent(state, AgentName.SALES_AGENT)
        assert next_node == AgentName.REPORT_GENERATOR


class TestEdgeCases:
    """测试边界情况"""

    def test_very_long_query(self):
        """测试超长查询"""
        long_query = "分析" + "销售数据" * 100
        state = create_initial_state(long_query)
        result = multi_agent_graph.invoke(state)
        assert result.get("error") is None

    def test_special_characters_query(self):
        """测试特殊字符查询"""
        state = create_initial_state("分析！@#￥%…&*（）数据")
        result = multi_agent_graph.invoke(state)
        assert result.get("error") is None

    def test_empty_query_handling(self):
        """测试空查询处理"""
        state = create_initial_state("")
        result = multi_agent_graph.invoke(state)
        assert result.get("task_type") != ""  # 应默认返回sales_analysis


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
