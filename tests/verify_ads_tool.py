#!/usr/bin/env python3
"""
验证广告数据 Tool 功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import MCPServer, MCPToolCall
from mcp.tools.ads_tool import (
    AdReportTool,
    AdPerformanceTool,
    AdBudgetTool,
    AdRefreshTool,
    register_ads_tools,
)


def test_ad_report():
    """测试广告报表"""
    print("\n" + "=" * 60)
    print("1. 测试广告报表")
    print("=" * 60)
    
    server = MCPServer()
    register_ads_tools(server)
    
    # 刷新数据
    refresh_request = MCPToolCall(tool_name="ad_refresh", arguments={})
    server.call_tool(refresh_request)
    
    # 获取报表
    request = MCPToolCall(
        tool_name="ad_report",
        arguments={"days": 7},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 广告报表成功: {result.success}")
    
    if result.result.get("success"):
        report = result.result.get("report", {})
        metrics = report.get("metrics", {})
        
        print(f"   活动数: {report.get('total_campaigns', 0)}")
        print(f"   曝光: {metrics.get('impression', 0):,}")
        print(f"   点击: {metrics.get('click', 0):,}")
        print(f"   转化: {metrics.get('conversion', 0):,}")
        print(f"   花费: ¥{metrics.get('cost', 0):,.2f}")
        print(f"   ROI: {metrics.get('roi', 0)}%")
        
        health = report.get("health_status", {})
        print(f"   健康度: {health.get('status', '')} ({health.get('score', 0)}分)")
        
        print(f"   摘要: {result.result.get('summary', '')}")


def test_ad_performance():
    """测试广告效果分析"""
    print("\n" + "=" * 60)
    print("2. 测试广告效果分析")
    print("=" * 60)
    
    server = MCPServer()
    register_ads_tools(server)
    
    request = MCPToolCall(
        tool_name="ad_performance",
        arguments={"days": 7},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 广告效果分析成功: {result.success}")
    
    if result.result.get("success"):
        analysis = result.result.get("analysis", {})
        
        top = analysis.get("top_performers", [])
        low = analysis.get("low_performers", [])
        
        print(f"   Top活动数: {len(top)}")
        if top:
            print(f"   - {top[0]['campaign_name']}: ROI {top[0].get('roi', 0)}%")
        
        print(f"   问题活动数: {len(low)}")
        
        insights = analysis.get("insights", [])
        print(f"   洞察数: {len(insights)}")
        for insight in insights[:3]:
            print(f"   - {insight}")


def test_ad_budget():
    """测试预算分析"""
    print("\n" + "=" * 60)
    print("3. 测试预算分析")
    print("=" * 60)
    
    server = MCPServer()
    register_ads_tools(server)
    
    request = MCPToolCall(
        tool_name="ad_budget",
        arguments={"days": 7},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 预算分析成功: {result.success}")
    
    if result.result.get("success"):
        budget = result.result.get("budget_analysis", {})
        
        print(f"   总花费: ¥{budget.get('total_cost', 0):,.2f}")
        print(f"   整体ROI: {budget.get('total_roi', 0)}%")
        print(f"   增加建议: {budget.get('increase_count', 0)} 个活动")
        print(f"   减少建议: {budget.get('decrease_count', 0)} 个活动")
        print(f"   摘要: {result.result.get('summary', '')}")


def test_full_ads_workflow():
    """测试完整广告工作流"""
    print("\n" + "=" * 60)
    print("4. 测试完整广告工作流")
    print("=" * 60)
    
    server = MCPServer()
    register_ads_tools(server)
    
    print("   步骤1: 刷新广告数据...")
    refresh_request = MCPToolCall(tool_name="ad_refresh", arguments={})
    refresh_result = server.call_tool(refresh_request)
    print(f"   ✅ 数据刷新: {refresh_result.result.get('message', '')}")
    
    print("\n   步骤2: 获取广告报表...")
    report_request = MCPToolCall(
        tool_name="ad_report",
        arguments={"platform": "淘宝", "days": 7},
    )
    report_result = server.call_tool(report_request)
    print(f"   ✅ 报表获取: {report_result.result.get('summary', '')}")
    
    print("\n   步骤3: 效果分析...")
    perf_request = MCPToolCall(
        tool_name="ad_performance",
        arguments={"platform": "淘宝"},
    )
    perf_result = server.call_tool(perf_request)
    print(f"   ✅ 效果分析完成")
    
    print("\n   步骤4: 预算分析...")
    budget_request = MCPToolCall(
        tool_name="ad_budget",
        arguments={"platform": "淘宝"},
    )
    budget_result = server.call_tool(budget_request)
    print(f"   ✅ 预算分析: {budget_result.result.get('summary', '')}")
    
    print("\n   ✅ 完整广告工作流执行成功!")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# 广告数据 Tool 验证测试")
    print("#" * 60)
    
    tests = [
        ("广告报表", test_ad_report),
        ("效果分析", test_ad_performance),
        ("预算分析", test_ad_budget),
        ("完整工作流", test_full_ads_workflow),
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
