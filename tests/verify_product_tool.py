#!/usr/bin/env python3
"""
验证商品 Tool 功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import MCPServer, MCPToolCall
from mcp.tools.product_tool import (
    ProductSearchTool,
    ProductDetailTool,
    ProductCompareTool,
    ProductStatsTool,
    ProductCategoriesTool,
    ProductRefreshTool,
    register_product_tools,
)


def test_product_search():
    """测试商品搜索"""
    print("\n" + "=" * 60)
    print("1. 测试商品搜索")
    print("=" * 60)
    
    server = MCPServer()
    register_product_tools(server)
    
    # 测试搜索
    request = MCPToolCall(
        tool_name="product_search",
        arguments={"keyword": "防晒霜", "limit": 5},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 商品搜索成功: {result.success}")
    print(f"   商品数: {result.result['total']}")
    print(f"   摘要: {result.result.get('summary', '')}")
    
    # 打印前3个商品
    for i, p in enumerate(result.result.get("products", [])[:3]):
        print(f"   [{i+1}] {p['name'][:30]}... ¥{p['price']} 销量{p['sales']}")


def test_product_detail():
    """测试商品详情"""
    print("\n" + "=" * 60)
    print("2. 测试商品详情")
    print("=" * 60)
    
    server = MCPServer()
    register_product_tools(server)
    
    # 先搜索获取商品ID
    search_request = MCPToolCall(
        tool_name="product_search",
        arguments={"keyword": "面霜", "limit": 1},
    )
    search_result = server.call_tool(search_request)
    products = search_result.result.get("products", [])
    
    if products:
        product_id = products[0]["id"]
        
        # 获取详情
        detail_request = MCPToolCall(
            tool_name="product_detail",
            arguments={"product_id": product_id},
        )
        detail_result = server.call_tool(detail_request)
        
        print(f"✅ 商品详情获取成功: {detail_result.success}")
        product = detail_result.result.get("product", {})
        print(f"   商品: {product.get('name', '')}")
        print(f"   品牌: {product.get('brand', '')}")
        print(f"   价格: ¥{product.get('price', 0)}")
        print(f"   评分: {product.get('rating', 0)}")


def test_product_compare():
    """测试商品对比"""
    print("\n" + "=" * 60)
    print("3. 测试商品对比")
    print("=" * 60)
    
    server = MCPServer()
    register_product_tools(server)
    
    # 搜索获取多个商品
    search_request = MCPToolCall(
        tool_name="product_search",
        arguments={"keyword": "口红", "limit": 3},
    )
    search_result = server.call_tool(search_request)
    products = search_result.result.get("products", [])
    
    if len(products) >= 2:
        product_ids = [p["id"] for p in products[:3]]
        
        # 对比
        compare_request = MCPToolCall(
            tool_name="product_compare",
            arguments={"product_ids": product_ids},
        )
        compare_result = server.call_tool(compare_request)
        
        print(f"✅ 商品对比成功: {compare_result.success}")
        print(f"   摘要: {compare_result.result.get('summary', '')}")
        
        comparison = compare_result.result.get("comparison", {})
        print(f"   对比商品数: {len(comparison.get('products', []))}")
        print(f"   价格区间: ¥{comparison.get('price_range', {}).get('min', 0)} - ¥{comparison.get('price_range', {}).get('max', 0)}")


def test_product_stats():
    """测试商品统计"""
    print("\n" + "=" * 60)
    print("4. 测试商品统计")
    print("=" * 60)
    
    server = MCPServer()
    register_product_tools(server)
    
    # 刷新数据
    refresh_request = MCPToolCall(tool_name="product_refresh", arguments={})
    server.call_tool(refresh_request)
    
    # 获取统计
    stats_request = MCPToolCall(
        tool_name="product_stats",
        arguments={"category": "防晒霜"},
    )
    stats_result = server.call_tool(stats_request)
    
    print(f"✅ 商品统计成功: {stats_result.success}")
    print(f"   摘要: {stats_result.result.get('summary', '')}")


def test_product_categories():
    """测试商品分类"""
    print("\n" + "=" * 60)
    print("5. 测试商品分类")
    print("=" * 60)
    
    server = MCPServer()
    register_product_tools(server)
    
    request = MCPToolCall(
        tool_name="product_categories",
        arguments={},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 商品分类获取成功: {result.success}")
    categories = result.result.get("categories", [])
    print(f"   分类数: {len(categories)}")
    
    for cat in categories[:3]:
        print(f"   - {cat['name']}: {cat['count']}个商品, 均价¥{cat['avg_price']}")


def test_full_workflow():
    """测试完整商品工作流"""
    print("\n" + "=" * 60)
    print("6. 测试完整商品工作流")
    print("=" * 60)
    
    server = MCPServer()
    register_product_tools(server)
    
    print("   步骤1: 刷新商品数据...")
    refresh_request = MCPToolCall(tool_name="product_refresh", arguments={})
    refresh_result = server.call_tool(refresh_request)
    print(f"   ✅ 数据刷新: {refresh_result.result.get('message', '')}")
    
    print("\n   步骤2: 搜索商品...")
    search_request = MCPToolCall(
        tool_name="product_search",
        arguments={"keyword": "儿童防晒霜", "limit": 5},
    )
    search_result = server.call_tool(search_request)
    print(f"   ✅ 搜索完成: {search_result.result['total']} 个商品")
    
    if search_result.result.get("products"):
        product = search_result.result["products"][0]
        print(f"   - Top商品: {product['name'][:30]}... ¥{product['price']}")
    
    print("\n   步骤3: 获取统计数据...")
    stats_request = MCPToolCall(
        tool_name="product_stats",
        arguments={"category": "防晒霜"},
    )
    stats_result = server.call_tool(stats_request)
    print(f"   ✅ 统计完成: {stats_result.result.get('summary', '')}")
    
    print("\n   步骤4: 获取分类列表...")
    categories_request = MCPToolCall(
        tool_name="product_categories",
        arguments={},
    )
    categories_result = server.call_tool(categories_request)
    print(f"   ✅ 分类获取: {categories_result.result['total_categories']} 个分类")
    
    print("\n   ✅ 完整工作流执行成功!")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# 商品 Tool 验证测试")
    print("#" * 60)
    
    tests = [
        ("商品搜索", test_product_search),
        ("商品详情", test_product_detail),
        ("商品对比", test_product_compare),
        ("商品统计", test_product_stats),
        ("商品分类", test_product_categories),
        ("完整工作流", test_full_workflow),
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
