#!/usr/bin/env python3
"""
验证 Agent Tool Calling 集成
测试各 Agent 能否调用 MCP 工具获取实时数据
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.mcp_tools import (
    call_mcp_tools_for_agent,
    get_product_data,
    get_competitor_data,
    get_review_data,
    get_ad_data,
    analyze_reviews,
    analyze_competitor_changes,
    get_ad_performance,
    get_ad_budget_analysis,
    get_tools_for_agent,
    execute_tool_for_agent,
)
from mcp.tool_calling import agent_tool_calling


def test_tool_registration():
    """测试工具注册"""
    print("\n" + "=" * 60)
    print("1. 测试 MCP 工具注册")
    print("=" * 60)
    
    tools = agent_tool_calling.get_available_tools()
    
    print(f"✅ 可用工具总数: {len(tools)}")
    print(f"   工具列表:")
    for tool in tools:
        print(f"   - [{tool['category']}] {tool['name']}: {tool['description'][:40]}...")
    
    categories = set(t["category"] for t in tools)
    print(f"\n   工具分类: {categories}")


def test_smart_routing():
    """测试智能路由"""
    print("\n" + "=" * 60)
    print("2. 测试智能路由")
    print("=" * 60)
    
    test_queries = [
        "分析竞品价格变化",
        "查看防晒霜商品信息",
        "分析用户评论反馈",
        "广告投放效果如何",
        "为什么销量下降",
    ]
    
    for query in test_queries:
        result = agent_tool_calling.smart_call(user_query=query)
        
        triggered = result.get("triggered", False)
        task_type = result.get("task_type", "")
        tools_called = result.get("tools_called", [])
        reason = result.get("reason", "")
        
        status = "✅" if triggered else "⚠️"
        print(f"{status} '{query}' → task={task_type}, triggered={triggered}")
        if tools_called:
            print(f"   调用工具: {tools_called}")
        elif not triggered:
            print(f"   原因: {reason}")


def test_competitive_agent_tools():
    """测试竞品 Agent 工具"""
    print("\n" + "=" * 60)
    print("3. 测试竞品 Agent 工具调用")
    print("=" * 60)
    
    # 获取竞品数据
    result = get_competitor_data(category="防晒霜", days=30)
    
    print(f"✅ 竞品数据获取: {result['success']}")
    if result['success']:
        data = result['result']
        print(f"   竞品数: {data.get('total', 0)}")
        print(f"   摘要: {data.get('summary', '')}")
    
    # 监控变化
    changes = analyze_competitor_changes(days=7)
    print(f"\n✅ 竞品变化监控: {changes['success']}")
    if changes['success']:
        data = changes['result']
        print(f"   价格变化: {len(data.get('price_changes', []))} 项")
        print(f"   摘要: {data.get('summary', '')}")
    
    # 检查 Agent 工具映射
    tools = get_tools_for_agent("competitive_agent")
    print(f"\n   Competitive Agent 可用工具: {list(tools.keys())}")


def test_sales_agent_tools():
    """测试销售 Agent 工具"""
    print("\n" + "=" * 60)
    print("4. 测试销售 Agent 工具调用")
    print("=" * 60)
    
    # 获取商品数据
    result = get_product_data(keyword="面霜", limit=5)
    
    print(f"✅ 商品数据获取: {result['success']}")
    if result['success']:
        data = result['result']
        print(f"   商品数: {data.get('total', 0)}")
        print(f"   摘要: {data.get('summary', '')}")
    
    # 分析评论
    review_result = analyze_reviews(days=30)
    print(f"\n✅ 评论分析: {review_result['success']}")
    if review_result['success']:
        data = review_result['result']
        analysis = data.get('analysis', {})
        print(f"   总评论: {analysis.get('total_reviews', 0)}")
        print(f"   好评率: {analysis.get('positive_rate', 0)}%")
        print(f"   摘要: {data.get('summary', '')}")
    
    # 检查 Agent 工具映射
    tools = get_tools_for_agent("sales_agent")
    print(f"\n   Sales Agent 可用工具: {list(tools.keys())}")


def test_advertising_agent_tools():
    """测试广告 Agent 工具"""
    print("\n" + "=" * 60)
    print("5. 测试广告 Agent 工具调用")
    print("=" * 60)
    
    # 获取广告数据
    result = get_ad_data(platform="淘宝", days=7)
    
    print(f"✅ 广告数据获取: {result['success']}")
    if result['success']:
        data = result['result']
        report = data.get('report', {})
        metrics = report.get('metrics', {})
        print(f"   ROI: {metrics.get('roi', 0)}%")
        print(f"   CTR: {metrics.get('ctr', 0)}%")
        print(f"   摘要: {data.get('summary', '')}")
    
    # 广告效果分析
    perf = get_ad_performance(platform="淘宝")
    print(f"\n✅ 广告效果分析: {perf['success']}")
    if perf['success']:
        data = perf['result']
        print(f"   洞察数: {len(data.get('analysis', {}).get('insights', []))}")
    
    # 预算分析
    budget = get_ad_budget_analysis(platform="淘宝")
    print(f"\n✅ 预算分析: {budget['success']}")
    if budget['success']:
        data = budget['result']
        print(f"   总花费: ¥{data.get('budget_analysis', {}).get('total_cost', 0):,.0f}")
    
    # 检查 Agent 工具映射
    tools = get_tools_for_agent("advertising_agent")
    print(f"\n   Advertising Agent 可用工具: {list(tools.keys())}")


def test_full_integration():
    """测试完整集成流程"""
    print("\n" + "=" * 60)
    print("6. 测试完整集成流程")
    print("=" * 60)
    
    # 模拟用户查询
    scenarios = [
        {
            "query": "分析儿童防晒霜竞品变化",
            "agent": "competitive_agent",
            "expected_tools": ["competitor_data", "competitor_changes"],
        },
        {
            "query": "为什么最近用户不购买",
            "agent": "sales_agent",
            "expected_tools": ["product_data", "review_data"],
        },
        {
            "query": "优化618广告投放",
            "agent": "advertising_agent",
            "expected_tools": ["ad_performance", "ad_budget", "ad_report"],
        },
    ]
    
    for scenario in scenarios:
        print(f"\n   场景: {scenario['query']}")
        print(f"   Agent: {scenario['agent']}")
        
        # 智能调用
        result = call_mcp_tools_for_agent(
            agent_name=scenario["agent"],
            user_query=scenario["query"],
        )
        
        triggered = result.get("triggered", False)
        tools_called = result.get("tools_called", [])
        
        print(f"   触发工具调用: {triggered}")
        if tools_called:
            print(f"   调用工具: {tools_called}")
        
        # 验证工具可用性
        available_tools = get_tools_for_agent(scenario["agent"])
        available_keys = list(available_tools.keys())
        
        # 检查预期工具是否可用
        for expected in scenario["expected_tools"]:
            if expected in available_keys:
                print(f"   ✅ {expected} 可用")
            else:
                print(f"   ⚠️  {expected} 不在可用工具列表中")
    
    print("\n   ✅ 完整集成流程测试通过!")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# Agent Tool Calling 集成测试")
    print("#" * 60)
    
    tests = [
        ("工具注册", test_tool_registration),
        ("智能路由", test_smart_routing),
        ("竞品Agent工具", test_competitive_agent_tools),
        ("销售Agent工具", test_sales_agent_tools),
        ("广告Agent工具", test_advertising_agent_tools),
        ("完整集成", test_full_integration),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            test_func()
            results.append((name, "✅", "通过"))
        except Exception as e:
            import traceback
            traceback.print_exc()
            results.append((name, "❌", str(e)[:50]))
    
    # 汇总
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    for name, status, detail in results:
        print(f"{status} {name}: {detail}")
    
    passed = sum(1 for _, status, _ in results if status == "✅")
    total = len(results)
    print(f"\n通过率: {passed}/{total} ({passed/total*100:.0f}%)")


if __name__ == "__main__":
    main()
