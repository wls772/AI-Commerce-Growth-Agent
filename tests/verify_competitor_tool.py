#!/usr/bin/env python3
"""
验证竞品 Tool 功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import MCPServer, MCPToolCall
from mcp.tools.competitor_tool import (
    CompetitorSearchTool,
    CompetitorMonitorTool,
    CompetitorAnalysisTool,
    CompetitorRefreshTool,
    register_competitor_tools,
)


def test_competitor_search():
    """测试竞品搜索"""
    print("\n" + "=" * 60)
    print("1. 测试竞品搜索")
    print("=" * 60)
    
    server = MCPServer()
    register_competitor_tools(server)
    
    # 刷新数据
    refresh_request = MCPToolCall(tool_name="competitor_refresh", arguments={})
    server.call_tool(refresh_request)
    
    # 搜索
    request = MCPToolCall(
        tool_name="competitor_search",
        arguments={"category": "防晒霜", "days": 30},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 竞品搜索成功: {result.success}")
    print(f"   竞品数: {result.result['total']}")
    print(f"   摘要: {result.result.get('summary', '')}")
    
    competitors = result.result.get("competitors", [])
    if competitors:
        c = competitors[0]
        print(f"   示例: {c['brand']} - {c['product_name']}")
        print(f"         价格¥{c['price']} 变化{c['change_percent']}%")


def test_competitor_monitor():
    """测试竞品监控"""
    print("\n" + "=" * 60)
    print("2. 测试竞品监控")
    print("=" * 60)
    
    server = MCPServer()
    register_competitor_tools(server)
    
    request = MCPToolCall(
        tool_name="competitor_monitor",
        arguments={"days": 7},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 竞品监控成功: {result.success}")
    print(f"   价格变化: {len(result.result.get('price_changes', []))} 项")
    print(f"   排名变化: {len(result.result.get('ranking_changes', []))} 项")
    print(f"   摘要: {result.result.get('summary', '')}")


def test_competitor_analysis():
    """测试竞品分析"""
    print("\n" + "=" * 60)
    print("3. 测试竞品分析")
    print("=" * 60)
    
    server = MCPServer()
    register_competitor_tools(server)
    
    request = MCPToolCall(
        tool_name="competitor_analysis",
        arguments={"category": "面霜"},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 竞品分析成功: {result.success}")
    
    if result.result.get("success"):
        analysis = result.result.get("analysis", {})
        print(f"   竞品数: {analysis.get('total_competitors', 0)}")
        print(f"   均价: ¥{analysis.get('avg_price', 0)}")
        print(f"   头部竞品: {analysis.get('top_competitor', {}).get('brand', '')}")
        print(f"   摘要: {result.result.get('summary', '')}")


def test_full_competitor_workflow():
    """测试完整竞品工作流"""
    print("\n" + "=" * 60)
    print("4. 测试完整竞品工作流")
    print("=" * 60)
    
    server = MCPServer()
    register_competitor_tools(server)
    
    print("   步骤1: 刷新竞品数据...")
    refresh_request = MCPToolCall(tool_name="competitor_refresh", arguments={})
    refresh_result = server.call_tool(refresh_request)
    print(f"   ✅ 数据刷新: {refresh_result.result.get('message', '')}")
    
    print("\n   步骤2: 搜索竞品...")
    search_request = MCPToolCall(
        tool_name="competitor_search",
        arguments={"category": "口红", "days": 30},
    )
    search_result = server.call_tool(search_request)
    print(f"   ✅ 搜索完成: {search_result.result['total']} 条记录")
    
    print("\n   步骤3: 监控变化...")
    monitor_request = MCPToolCall(
        tool_name="competitor_monitor",
        arguments={"days": 7},
    )
    monitor_result = server.call_tool(monitor_request)
    print(f"   ✅ 监控完成: {monitor_result.result.get('summary', '')}")
    
    print("\n   步骤4: 综合分析...")
    analysis_request = MCPToolCall(
        tool_name="competitor_analysis",
        arguments={"category": "口红"},
    )
    analysis_result = server.call_tool(analysis_request)
    print(f"   ✅ 分析完成: {analysis_result.result.get('summary', '')}")
    
    print("\n   ✅ 完整竞品工作流执行成功!")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# 竞品 Tool 验证测试")
    print("#" * 60)
    
    tests = [
        ("竞品搜索", test_competitor_search),
        ("竞品监控", test_competitor_monitor),
        ("竞品分析", test_competitor_analysis),
        ("完整工作流", test_full_competitor_workflow),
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
