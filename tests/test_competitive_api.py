"""
API 层测试 - 竞品分析接口
"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.chat import CompetitorAnalyzeRequest, analyze_competitors


async def test_competitor_api():
    """测试竞品分析API"""
    print("=" * 60)
    print("测试竞品分析API")
    print("=" * 60)
    
    request = CompetitorAnalyzeRequest(
        product="益生菌",
        market="中国",
        max_competitors=5,
    )
    
    try:
        response = await analyze_competitors(request)
        
        print(f"\n✅ 分析成功: {response.success}")
        print(f"商品: {response.product}")
        print(f"市场: {response.market}")
        print(f"竞品数量: {response.competitors_count}")
        print(f"耗时: {response.execution_time_ms}ms")
        
        print(f"\n摘要:")
        print(response.summary[:300])
        
        print(f"\n市场机会:")
        for opp in response.opportunities:
            print(f"  • {opp}")
        
        print(f"\n竞争威胁:")
        for threat in response.threats:
            print(f"  • {threat}")
            
        print("\n" + "=" * 60)
        print("✅ API测试通过！")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_competitor_api())
