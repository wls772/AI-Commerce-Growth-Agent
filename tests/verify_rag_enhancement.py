#!/usr/bin/env python3
"""
验证 RAG 实时数据增强
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.rag_connector import RealTimeDataRAG, realtime_data_rag, import_realtime_data, get_rag_status


def test_rag_init():
    """测试 RAG 初始化"""
    print("\n" + "=" * 60)
    print("1. 测试 RAG 实时模块初始化")
    print("=" * 60)
    
    rag = RealTimeDataRAG()
    status = rag.get_rag_status()
    
    print(f"✅ RAG 初始化成功")
    print(f"   数据向量数: {status['vector_store']['total_vectors']}")
    print(f"   数据来源: {status['data_sources']}")


def test_import_product_data():
    """测试导入商品数据"""
    print("\n" + "=" * 60)
    print("2. 测试导入商品数据到 RAG")
    print("=" * 60)
    
    # 构造模拟数据
    product_data = {
        "products": [
            {
                "id": "test_001",
                "name": "美白精华液",
                "brand": "TestBrand",
                "category": "skincare",
                "price": 299,
                "sales": 15000,
                "rating": 4.8,
                "highlights": ["快速美白", "温和不刺激", "高性价比"],
            },
            {
                "id": "test_002",
                "name": "防晒霜 SPF50+",
                "brand": "TestBrand",
                "category": "skincare",
                "price": 159,
                "sales": 28000,
                "rating": 4.6,
                "highlights": ["防水防汗", "轻薄不油腻", "敏感肌可用"],
            },
        ]
    }
    
    result = realtime_data_rag.import_data(source="product", data=product_data)
    print(f"✅ 商品数据导入: {result.get('success')}")
    print(f"   导入块数: {result.get('imported_chunks', 0)}")


def test_import_competitor_data():
    """测试导入竞品数据"""
    print("\n" + "=" * 60)
    print("3. 测试导入竞品数据到 RAG")
    print("=" * 60)
    
    competitor_data = {
        "competitors": [
            {
                "brand": "竞品A",
                "product_name": "竞品A美白精华",
                "price": 359,
                "market_ranking": 3,
                "change_percent": 15.5,
                "highlights": ["高端定位", "线下渠道强", "口碑好"],
                "tracked_date": "2026-08-01",
            }
        ]
    }
    
    result = realtime_data_rag.import_data(source="competitor", data=competitor_data)
    print(f"✅ 竞品数据导入: {result.get('success')}")
    print(f"   导入块数: {result.get('imported_chunks', 0)}")


def test_import_review_data():
    """测试导入评论数据"""
    print("\n" + "=" * 60)
    print("4. 测试导入评论数据到 RAG")
    print("=" * 60)
    
    review_data = {
        "summary": "用户对美白效果评价积极，吸收速度快",
        "analysis": {
            "sentiment_distribution": {
                "positive": 85,
                "neutral": 10,
                "negative": 5,
            },
            "pain_points": [
                {"content": "包装不够环保", "keyword": "包装"},
                {"content": "价格偏高", "keyword": "价格"},
            ],
        },
    }
    
    result = realtime_data_rag.import_data(source="review", data=review_data)
    print(f"✅ 评论数据导入: {result.get('success')}")
    print(f"   导入块数: {result.get('imported_chunks', 0)}")


def test_import_ads_data():
    """测试导入广告数据"""
    print("\n" + "=" * 60)
    print("5. 测试导入广告数据到 RAG")
    print("=" * 60)
    
    ads_data = {
        "report": {
            "platform": "淘宝",
            "metrics": {
                "impression": 500000,
                "click": 25000,
                "conversion": 3500,
                "cost": 50000,
                "revenue": 1750000,
                "roi": 3500,
                "ctr": 5.0,
                "cvr": 14.0,
            },
            "health_status": {
                "status": "healthy",
                "score": 92,
            },
            "campaigns": [
                {
                    "campaign_name": "618大促主推",
                    "impression": 200000,
                    "click": 12000,
                    "ctr": 6.0,
                    "cvr": 15.5,
                    "cost": 25000,
                    "roi": 4200,
                }
            ],
        }
    }
    
    result = realtime_data_rag.import_data(source="ads", data=ads_data)
    print(f"✅ 广告数据导入: {result.get('success')}")
    print(f"   导入块数: {result.get('imported_chunks', 0)}")


def test_full_import():
    """测试全量导入"""
    print("\n" + "=" * 60)
    print("6. 测试全量实时数据导入")
    print("=" * 60)
    
    result = import_realtime_data(source="all", auto_collect=True)
    print(f"✅ 全量导入: {result.get('success')}")
    print(f"   总导入块数: {result.get('total_imported_chunks', 0)}")
    
    for detail in result.get("details", []):
        status = "✅" if detail.get("success") else "❌"
        print(f"   {status} {detail.get('source', '?')}: {detail.get('imported_chunks', 0)} 块")


def test_final_status():
    """测试最终状态"""
    print("\n" + "=" * 60)
    print("7. 测试最终 RAG 状态")
    print("=" * 60)
    
    status = get_rag_status()
    print(f"✅ RAG 状态查询成功")
    print(f"   向量总数: {status['vector_store']['total_vectors']}")
    print(f"   数据来源: {status['data_sources']}")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# RAG 实时数据增强验证")
    print("#" * 60)
    
    tests = [
        ("RAG初始化", test_rag_init),
        ("商品数据导入", test_import_product_data),
        ("竞品数据导入", test_import_competitor_data),
        ("评论数据导入", test_import_review_data),
        ("广告数据导入", test_import_ads_data),
        ("全量导入", test_full_import),
        ("最终状态", test_final_status),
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
    print("测试结果汇总")
    print("=" * 60)
    for name, status, detail in results:
        print(f"{status} {name}: {detail}")
    
    passed = sum(1 for _, status, _ in results if status == "✅")
    total = len(results)
    print(f"\n通过率: {passed}/{total} ({passed/total*100:.0f}%)")


if __name__ == "__main__":
    main()
