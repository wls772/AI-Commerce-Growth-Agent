#!/usr/bin/env python3
"""
测试广告优化 API 功能
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.chat import AdvertisingAnalyzeRequest, AdvertisingAnalyzeResponse
from agents.graph import multi_agent_graph
from states.agent_state import create_initial_state


def test_advertising_api():
    """测试广告优化 API"""
    print("=" * 50)
    print("测试广告优化 API")
    print("=" * 50)
    
    # 1. 测试请求模型
    print("\n1. 测试请求模型...")
    request = AdvertisingAnalyzeRequest(
        ad_platform="淘宝",
        ad_date_range="最近7天",
        ad_campaign="618大促",
        user_query="分析广告投放效果",
    )
    print(f"   ✅ 请求模型创建成功")
    print(f"      platform: {request.ad_platform}")
    print(f"      date_range: {request.ad_date_range}")
    
    # 2. 测试响应模型
    print("\n2. 测试响应模型...")
    response = AdvertisingAnalyzeResponse(
        success=True,
        summary="测试摘要",
        health_status={"status": "excellent", "score": 90},
        ad_metrics={"ctr": 5.0, "roi": 300},
        campaign_analysis=[],
        material_analysis={},
        budget_optimization={},
        audience_suggestions=[],
        optimization_suggestions=[],
        strategy="测试策略",
        execution_time_ms=1000,
        session_id="test_session",
    )
    print(f"   ✅ 响应模型创建成功")
    
    # 3. 测试完整广告分析流程
    print("\n3. 测试完整广告分析流程...")
    session_id = "api_test_session"
    
    initial_state = create_initial_state(
        user_query="分析淘宝最近7天的广告投放效果",
        session_id=session_id,
        ad_platform="淘宝",
        ad_date_range="最近7天",
    )
    
    print(f"   创建初始状态: ✅")
    print(f"   - ad_platform: {initial_state.get('ad_platform')}")
    print(f"   - ad_date_range: {initial_state.get('ad_date_range')}")
    
    # 执行工作流
    result = multi_agent_graph.invoke(initial_state)
    
    advertising_result = result.get("advertising_result", {})
    
    print(f"\n   执行结果:")
    print(f"   - 任务类型: {result.get('task_type')}")
    print(f"   - 使用Agent: {result.get('agents_used')}")
    print(f"   - 有广告结果: {'✅' if advertising_result else '❌'}")
    
    if advertising_result:
        print(f"\n   广告分析结果:")
        print(f"   - 摘要: {advertising_result.get('advertising_summary', '')[:80]}...")
        print(f"   - 健康度: {advertising_result.get('health_status', {}).get('status')}")
        print(f"   - 活动数: {len(advertising_result.get('campaign_analysis', []))}")
        print(f"   - 建议数: {len(advertising_result.get('optimization_suggestions', []))}")
    
    print("\n" + "=" * 50)
    print("API 测试完成!")
    print("=" * 50)


if __name__ == "__main__":
    test_advertising_api()
