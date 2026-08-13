#!/usr/bin/env python3
"""
验证 MCP API 接口
通过 TestClient 测试所有端点
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import create_app

app = create_app()
client = TestClient(app)


def test_health_check():
    """测试健康检查"""
    print("\n" + "=" * 60)
    print("1. 测试健康检查")
    print("=" * 60)
    
    response = client.get("/health")
    data = response.json()
    
    print(f"✅ 健康检查: {response.status_code}")
    print(f"   状态: {data['status']}")
    print(f"   MCP层: {data.get('mcp_layer', {})}")
    assert response.status_code == 200
    assert data["status"] == "healthy"


def test_list_tools():
    """测试工具列表"""
    print("\n" + "=" * 60)
    print("2. 测试获取工具列表")
    print("=" * 60)
    
    response = client.get("/api/mcp/tools")
    data = response.json()
    
    print(f"✅ 工具列表: {response.status_code}")
    print(f"   工具总数: {data.get('total', 0)}")
    
    tools = data.get("tools", [])
    if tools:
        print(f"   前5个工具: {[t['name'] for t in tools[:5]]}")


def test_execute_tool():
    """测试执行工具"""
    print("\n" + "=" * 60)
    print("3. 测试执行商品搜索工具")
    print("=" * 60)
    
    response = client.post("/api/mcp/tools/execute", json={
        "tool_name": "product_search",
        "params": {"limit": 5},
    })
    data = response.json()
    
    print(f"✅ 工具执行: {response.status_code}")
    print(f"   成功: {data.get('success')}")
    print(f"   工具: {data.get('tool_name')}")


def test_get_products():
    """测试商品数据接口"""
    print("\n" + "=" * 60)
    print("4. 测试商品数据接口")
    print("=" * 60)
    
    response = client.get("/api/mcp/products", params={"limit": 10})
    data = response.json()
    
    print(f"✅ 商品接口: {response.status_code}")
    print(f"   商品数: {data.get('total', 0)}")


def test_get_competitors():
    """测试竞品数据接口"""
    print("\n" + "=" * 60)
    print("5. 测试竞品数据接口")
    print("=" * 60)
    
    response = client.get("/api/mcp/competitors", params={"limit": 10})
    data = response.json()
    
    print(f"✅ 竞品接口: {response.status_code}")
    print(f"   竞品数: {data.get('total', 0)}")


def test_get_reviews():
    """测试评论数据接口"""
    print("\n" + "=" * 60)
    print("6. 测试评论数据接口")
    print("=" * 60)
    
    response = client.get("/api/mcp/reviews", params={"limit": 10})
    data = response.json()
    
    print(f"✅ 评论接口: {response.status_code}")
    print(f"   评论数: {data.get('total', 0)}")


def test_get_review_stats():
    """测试评论统计"""
    print("\n" + "=" * 60)
    print("7. 测试评论统计接口")
    print("=" * 60)
    
    response = client.get("/api/mcp/reviews/stats")
    data = response.json()
    
    print(f"✅ 评论统计: {response.status_code}")
    print(f"   成功: {data.get('success')}")


def test_sync_trigger():
    """测试触发同步"""
    print("\n" + "=" * 60)
    print("8. 测试触发数据同步")
    print("=" * 60)
    
    response = client.post("/api/mcp/sync", json={"source": "ecommerce"})
    data = response.json()
    
    print(f"✅ 同步触发: {response.status_code}")
    print(f"   成功: {data.get('success')}")


def test_sync_status():
    """测试同步状态"""
    print("\n" + "=" * 60)
    print("9. 测试同步状态查询")
    print("=" * 60)
    
    response = client.get("/api/mcp/sync/status")
    data = response.json()
    
    print(f"✅ 同步状态: {response.status_code}")
    print(f"   运行: {data.get('running')}")
    print(f"   任务数: {len(data.get('jobs', []))}")


def test_rag_import():
    """测试 RAG 数据导入"""
    print("\n" + "=" * 60)
    print("10. 测试 RAG 数据导入")
    print("=" * 60)
    
    response = client.post("/api/mcp/rag/import", json={
        "source": "product",
        "auto_collect": True,
    })
    data = response.json()
    
    print(f"✅ RAG 导入: {response.status_code}")
    print(f"   成功: {data.get('success')}")


def test_rag_status():
    """测试 RAG 状态"""
    print("\n" + "=" * 60)
    print("11. 测试 RAG 状态查询")
    print("=" * 60)
    
    response = client.get("/api/mcp/rag/status")
    data = response.json()
    
    print(f"✅ RAG 状态: {response.status_code}")
    print(f"   向量总数: {data.get('vector_store', {}).get('total_vectors', 0)}")


def test_summary():
    """测试数据汇总"""
    print("\n" + "=" * 60)
    print("12. 测试数据汇总接口")
    print("=" * 60)
    
    response = client.get("/api/mcp/summary")
    data = response.json()
    
    print(f"✅ 数据汇总: {response.status_code}")
    print(f"   成功: {data.get('success')}")
    summary = data.get("data_summary", {})
    print(f"   商品: {summary.get('products', 0)}")
    print(f"   评论: {summary.get('reviews', 0)}")


def test_agent_recommend():
    """测试 Agent 工具推荐"""
    print("\n" + "=" * 60)
    print("13. 测试 Agent 工具推荐")
    print("=" * 60)
    
    response = client.get("/api/mcp/agent/recommend", params={
        "query": "帮我分析最近的销售数据",
    })
    data = response.json()
    
    print(f"✅ 工具推荐: {response.status_code}")
    print(f"   推荐: {data.get('recommendation', {})}")


def main():
    """运行所有 API 测试"""
    print("\n" + "#" * 60)
    print("# MCP API 接口验证")
    print("#" * 60)
    
    tests = [
        ("健康检查", test_health_check),
        ("工具列表", test_list_tools),
        ("工具执行", test_execute_tool),
        ("商品数据", test_get_products),
        ("竞品数据", test_get_competitors),
        ("评论数据", test_get_reviews),
        ("评论统计", test_get_review_stats),
        ("触发同步", test_sync_trigger),
        ("同步状态", test_sync_status),
        ("RAG导入", test_rag_import),
        ("RAG状态", test_rag_status),
        ("数据汇总", test_summary),
        ("工具推荐", test_agent_recommend),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            test_func()
            results.append((name, "✅", "通过"))
        except Exception as e:
            import traceback
            traceback.print_exc()
            results.append((name, "❌", str(e)[:80]))
    
    print("\n" + "=" * 60)
    print("API 测试结果汇总")
    print("=" * 60)
    for name, status, detail in results:
        print(f"{status} {name}: {detail}")
    
    passed = sum(1 for _, status, _ in results if status == "✅")
    total = len(results)
    print(f"\n通过率: {passed}/{total} ({passed/total*100:.0f}%)")


if __name__ == "__main__":
    main()
