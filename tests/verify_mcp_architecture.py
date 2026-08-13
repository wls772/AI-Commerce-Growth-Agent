#!/usr/bin/env python3
"""
验证 MCP Server 架构
测试：
1. MCPServer 初始化
2. 工具注册与发现
3. 工具调用流程
4. 数据库初始化
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import MCPServer, MCPToolCall, MCPToolResult, BaseMCPTool
from mcp.database import MCPDatabase
from datetime import datetime


# ==================== 测试工具 ====================

class TestProductTool(BaseMCPTool):
    """测试商品工具"""
    name = "product_search"
    description = "搜索商品信息"
    category = "product"
    
    @classmethod
    def get_parameters(cls) -> dict:
        return {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "搜索关键词"},
                "category": {"type": "string", "description": "商品分类"},
                "limit": {"type": "integer", "description": "返回数量"},
            },
            "required": ["keyword"],
        }
    
    def execute(self, **kwargs) -> dict:
        keyword = kwargs.get("keyword", "")
        return {
            "products": [
                {"name": f"{keyword}商品1", "price": 99.9, "sales": 1000},
                {"name": f"{keyword}商品2", "price": 199.9, "sales": 500},
            ],
            "total": 2,
            "source": "test",
        }


class TestHealthTool(BaseMCPTool):
    """测试健康检查工具"""
    name = "health_check"
    description = "检查系统健康状态"
    category = "system"
    
    def execute(self, **kwargs) -> dict:
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
        }


# ==================== 测试函数 ====================

def test_mcp_server_init():
    """测试 MCP Server 初始化"""
    print("\n" + "=" * 60)
    print("1. 测试 MCP Server 初始化")
    print("=" * 60)
    
    server = MCPServer()
    print(f"✅ MCPServer 初始化成功")
    print(f"   初始工具数: {len(server._tools)}")


def test_tool_registration():
    """测试工具注册"""
    print("\n" + "=" * 60)
    print("2. 测试工具注册")
    print("=" * 60)
    
    server = MCPServer()
    
    # 注册工具
    server.register_tool(TestProductTool())
    server.register_tool(TestHealthTool())
    
    tools = server.get_available_tools()
    print(f"✅ 工具注册成功")
    print(f"   工具总数: {len(tools)}")
    
    for tool in tools:
        print(f"   - {tool.name}: {tool.description} ({tool.category})")
    
    # 验证工具信息
    product_info = server.get_tool_info("product_search")
    assert product_info is not None
    assert product_info.name == "product_search"
    assert product_info.category == "product"
    print(f"✅ 工具信息查询正常")


def test_tool_call():
    """测试工具调用"""
    print("\n" + "=" * 60)
    print("3. 测试工具调用")
    print("=" * 60)
    
    server = MCPServer()
    server.register_tool(TestProductTool())
    server.register_tool(TestHealthTool())
    
    # 调用商品搜索
    request = MCPToolCall(
        tool_name="product_search",
        arguments={"keyword": "防晒霜", "limit": 10},
        session_id="test_session",
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 工具调用成功")
    print(f"   成功: {result.success}")
    print(f"   工具: {result.tool_name}")
    print(f"   耗时: {result.execution_time_ms}ms")
    print(f"   工具ID: {result.tool_id}")
    
    # 验证结果
    assert result.success is True
    assert result.result is not None
    assert len(result.result["products"]) == 2
    print(f"   结果: {len(result.result['products'])} 个商品")


def test_error_handling():
    """测试错误处理"""
    print("\n" + "=" * 60)
    print("4. 测试错误处理")
    print("=" * 60)
    
    server = MCPServer()
    
    # 调用不存在的工具
    request = MCPToolCall(
        tool_name="nonexistent_tool",
        arguments={},
    )
    
    result = server.call_tool(request)
    
    print(f"✅ 错误处理正常")
    print(f"   成功: {result.success}")
    print(f"   错误信息: {result.error}")
    
    assert result.success is False
    assert "工具不存在" in result.error


def test_execution_log():
    """测试执行日志"""
    print("\n" + "=" * 60)
    print("5. 测试执行日志")
    print("=" * 60)
    
    server = MCPServer()
    server.register_tool(TestProductTool())
    
    # 执行多次调用
    for i in range(3):
        request = MCPToolCall(
            tool_name="product_search",
            arguments={"keyword": f"商品{i}"},
            session_id=f"session_{i}",
        )
        server.call_tool(request)
    
    # 查询日志
    logs = server.get_execution_log(limit=10)
    
    print(f"✅ 执行日志记录正常")
    print(f"   日志条数: {len(logs)}")
    
    for log in logs:
        print(f"   - [{log['timestamp']}] {log['tool_name']} ({log['execution_time_ms']}ms)")


def test_server_status():
    """测试服务器状态"""
    print("\n" + "=" * 60)
    print("6. 测试服务器状态")
    print("=" * 60)
    
    server = MCPServer()
    server.register_tool(TestProductTool())
    server.register_tool(TestHealthTool())
    
    status = server.get_server_status()
    
    print(f"✅ 服务器状态获取正常")
    print(f"   状态: {status['status']}")
    print(f"   工具数: {status['total_tools']}")
    print(f"   执行次数: {status['total_executions']}")


def test_database():
    """测试 MCP 数据库"""
    print("\n" + "=" * 60)
    print("7. 测试 MCP 数据库")
    print("=" * 60)
    
    db = MCPDatabase()
    
    # 添加商品
    product_id = db.add_product({
        "name": "儿童防晒霜SPF50",
        "brand": "测试品牌",
        "category": "防晒霜",
        "price": 128.0,
        "original_price": 168.0,
        "sales": 5000,
        "rating": 4.8,
        "review_count": 2000,
        "highlights": ["温和不刺激", "防水防汗", "SPF50+"],
        "source": "test",
    })
    print(f"✅ 商品添加成功: {product_id}")
    
    # 添加评论
    review_id = db.add_review({
        "product_id": product_id,
        "content": "防晒效果很好，孩子用了不过敏",
        "sentiment": "positive",
        "sentiment_score": 0.9,
        "keywords": ["不过敏", "效果好"],
        "likes": 50,
        "source": "test",
    })
    print(f"✅ 评论添加成功: {review_id}")
    
    # 添加竞品
    competitor_id = db.add_competitor({
        "brand": "竞品品牌",
        "product_name": "竞品防晒霜",
        "price": 158.0,
        "original_price": 198.0,
        "market_ranking": 5,
        "sales_volume": 3000,
        "change_percent": -5.0,
        "highlights": ["大品牌", "高倍防晒"],
        "source": "test",
    })
    print(f"✅ 竞品添加成功: ID={competitor_id}")
    
    # 添加同步日志
    log_id = db.add_sync_log(
        source="test",
        status="success",
        message="测试同步完成",
        record_count=10,
    )
    print(f"✅ 同步日志添加成功: ID={log_id}")
    
    # 查询数据
    products = db.search_products(keyword="儿童")
    print(f"✅ 商品搜索正常: 找到 {len(products)} 个商品")
    
    reviews = db.get_reviews_by_product(product_id)
    print(f"✅ 评论查询正常: 找到 {len(reviews)} 条评论")
    
    competitors = db.get_competitors()
    print(f"✅ 竞品查询正常: 找到 {len(competitors)} 条记录")
    
    # 数据汇总
    summary = db.get_data_summary()
    print(f"✅ 数据汇总: 商品={summary['products']}, 评论={summary['reviews']}, 竞品={summary['competitors']}")
    
    # 清理测试数据
    db.clear_all_data()
    print(f"✅ 测试数据清理完成")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# MCP Server 架构验证")
    print("#" * 60)
    
    tests = [
        ("Server初始化", test_mcp_server_init),
        ("工具注册", test_tool_registration),
        ("工具调用", test_tool_call),
        ("错误处理", test_error_handling),
        ("执行日志", test_execution_log),
        ("服务器状态", test_server_status),
        ("数据库", test_database),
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
    
    if passed == total:
        print("\n🎉 Step 1 完成: MCP Server 架构已搭建!")
        return True
    else:
        print(f"\n⚠️  有 {total - passed} 项测试失败，请检查")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
