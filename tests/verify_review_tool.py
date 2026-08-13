#!/usr/bin/env python3
"""
验证评论 Tool 功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import MCPServer, MCPToolCall
from mcp.tools.review_tool import (
    ReviewSearchTool,
    ReviewAnalyzeTool,
    ReviewSentimentTool,
    ReviewRefreshTool,
    register_review_tools,
)


def test_review_search():
    """测试评论搜索"""
    print("\n" + "=" * 60)
    print("1. 测试评论搜索")
    print("=" * 60)
    
    server = MCPServer()
    register_review_tools(server)
    
    # 刷新数据
    refresh_request = MCPToolCall(tool_name="review_refresh", arguments={})
    server.call_tool(refresh_request)
    
    # 搜索评论
    request = MCPToolCall(
        tool_name="review_search",
        arguments={"limit": 10},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 评论搜索成功: {result.success}")
    print(f"   评论数: {result.result['total']}")
    print(f"   摘要: {result.result.get('summary', '')}")
    
    reviews = result.result.get("reviews", [])
    if reviews:
        r = reviews[0]
        print(f"   示例: [{r['sentiment']}] {r['content'][:40]}...")


def test_review_analyze():
    """测试评论分析"""
    print("\n" + "=" * 60)
    print("2. 测试评论分析")
    print("=" * 60)
    
    server = MCPServer()
    register_review_tools(server)
    
    request = MCPToolCall(
        tool_name="review_analyze",
        arguments={"days": 30},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 评论分析成功: {result.success}")
    
    if result.result.get("success"):
        analysis = result.result.get("analysis", {})
        print(f"   总评论数: {analysis.get('total_reviews', 0)}")
        print(f"   好评率: {analysis.get('positive_rate', 0)}%")
        print(f"   情感分布: {analysis.get('sentiment_distribution', {})}")
        
        insights = result.result.get("insights", [])
        print(f"   洞察数: {len(insights)}")
        for insight in insights:
            print(f"   - {insight}")
        
        pain_points = analysis.get("pain_points", [])
        if pain_points:
            print(f"   痛点示例: {pain_points[0]['content'][:30]}...")


def test_review_sentiment():
    """测试情感分析"""
    print("\n" + "=" * 60)
    print("3. 测试情感分析")
    print("=" * 60)
    
    server = MCPServer()
    register_review_tools(server)
    
    request = MCPToolCall(
        tool_name="review_sentiment",
        arguments={},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 情感分析成功: {result.success}")
    
    if result.result.get("success"):
        sentiment = result.result.get("sentiment", {})
        print(f"   满意度等级: {sentiment.get('satisfaction_level', '')}")
        print(f"   好评率: {sentiment.get('positive_rate', 0)}%")
        print(f"   情感分布: {sentiment.get('distribution', {})}")
        print(f"   摘要: {result.result.get('summary', '')}")


def test_full_review_workflow():
    """测试完整评论工作流"""
    print("\n" + "=" * 60)
    print("4. 测试完整评论工作流")
    print("=" * 60)
    
    server = MCPServer()
    register_review_tools(server)
    
    print("   步骤1: 刷新评论数据...")
    refresh_request = MCPToolCall(tool_name="review_refresh", arguments={})
    refresh_result = server.call_tool(refresh_request)
    print(f"   ✅ 数据刷新: {refresh_result.result.get('message', '')}")
    
    print("\n   步骤2: 搜索评论...")
    search_request = MCPToolCall(
        tool_name="review_search",
        arguments={"limit": 5},
    )
    search_result = server.call_tool(search_request)
    print(f"   ✅ 搜索完成: {search_result.result['total']} 条评论")
    
    print("\n   步骤3: 情感分析...")
    sentiment_request = MCPToolCall(
        tool_name="review_sentiment",
        arguments={},
    )
    sentiment_result = server.call_tool(sentiment_request)
    print(f"   ✅ 情感分析: {sentiment_result.result.get('summary', '')}")
    
    print("\n   步骤4: 综合分析...")
    analysis_request = MCPToolCall(
        tool_name="review_analyze",
        arguments={"days": 30},
    )
    analysis_result = server.call_tool(analysis_request)
    print(f"   ✅ 综合分析: {analysis_result.result.get('summary', '')}")
    
    print("\n   ✅ 完整评论工作流执行成功!")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# 评论 Tool 验证测试")
    print("#" * 60)
    
    tests = [
        ("评论搜索", test_review_search),
        ("评论分析", test_review_analyze),
        ("情感分析", test_review_sentiment),
        ("完整工作流", test_full_review_workflow),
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
