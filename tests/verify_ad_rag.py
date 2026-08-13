#!/usr/bin/env python3
"""
测试 Advertising Agent RAG 集成
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from states.agent_state import AgentState, AgentName
from agents.advertising_agent import advertising_agent_node


def test_advertising_with_rag():
    """测试广告Agent与RAG集成"""
    print("=" * 50)
    print("测试 Advertising Agent RAG 集成")
    print("=" * 50)
    
    # 构建测试状态
    state: AgentState = {
        "user_query": "分析最近7天的广告投放效果，看看ROI如何优化",
        "ad_platform": "淘宝",
        "ad_date_range": "最近7天",
        "session_id": "test_rag_session",
    }
    
    print("\n1. 执行 Advertising Agent...")
    result = advertising_agent_node(state)
    
    advertising_result = result.get("advertising_result", {})
    
    print("\n2. 检查结果:")
    print(f"  摘要: {advertising_result.get('advertising_summary', '')[:100]}...")
    print(f"  健康度: {advertising_result.get('health_status', {}).get('status', 'unknown')}")
    print(f"  活动分析数: {len(advertising_result.get('campaign_analysis', []))}")
    print(f"  优化建议数: {len(advertising_result.get('optimization_suggestions', []))}")
    
    # 检查是否使用了RAG知识
    suggestions = advertising_result.get("optimization_suggestions", [])
    has_rag_suggestion = any("行业" in s or "最佳实践" in s or "案例" in s for s in suggestions)
    print(f"  RAG增强建议: {'✅ 是' if has_rag_suggestion else '⚠️ 否（可能知识未完全匹配）'}")
    
    print("\n3. 优化建议:")
    for i, suggestion in enumerate(suggestions, 1):
        print(f"  {i}. {suggestion}")
    
    print("\n4. 预算优化:")
    budget = advertising_result.get("budget_optimization", {})
    if budget:
        print(f"  当前预算: {budget.get('total_current_budget', 0):,.0f}元")
        print(f"  建议预算: {budget.get('total_suggested_budget', 0):,.0f}元")
        print(f"  调整: {budget.get('increase_count', 0)}增加/{budget.get('decrease_count', 0)}减少")
    
    print("\n" + "=" * 50)
    print("RAG 集成测试完成!")
    print("=" * 50)


if __name__ == "__main__":
    test_advertising_with_rag()
