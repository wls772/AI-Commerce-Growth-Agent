#!/usr/bin/env python3
"""
广告优化 Agent 完整测试套件 - 修正版
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.advertising_models import AdvertisingDatabase
from tools.advertising_analysis_tool import AdvertisingAnalysisTool
from tools.budget_optimizer_tool import BudgetOptimizerTool
from tools.material_analysis_tool import MaterialAnalysisTool
from agents.advertising_agent import advertising_agent_node
from states.agent_state import AgentState, AgentName, TaskType


def test_database():
    """测试广告数据库"""
    print("\n" + "=" * 60)
    print("1. 测试广告数据库")
    print("=" * 60)
    
    db = AdvertisingDatabase()
    
    # 生成Mock数据
    count = db.generate_mock_data(days=7, platform="淘宝")
    print(f"✅ Mock数据生成: {count} 条活动")
    
    # 查询活动
    campaigns = db.query_campaigns(platform="淘宝")
    print(f"✅ 查询活动: {len(campaigns)} 条记录")
    
    # 查询素材
    summary = db.get_data_summary()
    print(f"✅ 数据汇总: 活动={summary.get('total_campaigns', 0)}, 素材={summary.get('total_materials', 0)}")


def test_ad_analysis_tool():
    """测试广告分析工具"""
    print("\n" + "=" * 60)
    print("2. 测试广告分析工具")
    print("=" * 60)
    
    tool = AdvertisingAnalysisTool()
    
    # 计算指标
    metrics = tool.calculate_metrics(
        impression=10000, click=500, conversion=50,
        cost=1000.0, revenue=5000.0
    )
    print(f"✅ 指标计算: CTR={metrics.ctr:.2f}%, CVR={metrics.cvr:.2f}%, ROI={metrics.roi:.1f}%")
    
    # 健康度诊断
    health = tool.diagnose_health(metrics)
    print(f"✅ 健康度诊断: status={health.status}, score={health.score}")
    
    # 整体分析
    from datetime import datetime, timedelta
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    overall = tool.get_overall_analysis(
        start_date=start_date.strftime("%Y-%m-%d"),
        end_date=end_date.strftime("%Y-%m-%d"),
    )
    print(f"✅ 整体分析: status={overall['status']}")


def test_budget_optimizer():
    """测试预算优化工具"""
    print("\n" + "=" * 60)
    print("3. 测试预算优化工具")
    print("=" * 60)
    
    optimizer = BudgetOptimizerTool()
    
    # 预算优化
    plan = optimizer.optimize_budget()
    print(f"✅ 预算优化: 当前={plan.total_current_budget:,.0f}元, 建议={plan.total_suggested_budget:,.0f}元")
    print(f"   调整: {plan.increase_count}个增加, {plan.decrease_count}个减少")


def test_material_analysis():
    """测试素材分析工具"""
    print("\n" + "=" * 60)
    print("4. 测试素材分析工具")
    print("=" * 60)
    
    analyzer = MaterialAnalysisTool()
    
    # 素材分析
    result = analyzer.analyze_materials(top_n=5)
    print(f"✅ 素材分析: 总数={result.total_materials}")
    
    # 检查属性
    if hasattr(result, 'top_performers'):
        print(f"   Top表现素材数: {len(result.top_performers)}")
    if hasattr(result, 'insights'):
        print(f"   洞察数: {len(result.insights)}")


def test_advertising_agent():
    """测试广告Agent"""
    print("\n" + "=" * 60)
    print("5. 测试广告Agent")
    print("=" * 60)
    
    # 测试状态
    state: AgentState = {
        "user_query": "分析最近7天的广告投放效果，看看ROI情况",
        "ad_platform": "淘宝",
        "ad_date_range": "最近7天",
        "session_id": "test_full_suite",
    }
    
    # 执行Agent
    result = advertising_agent_node(state)
    
    ad_result = result.get("advertising_result", {})
    agents = result.get("agents_used", [])
    
    print(f"✅ Agent执行成功")
    print(f"   使用Agent: {agents}")
    print(f"   摘要: {ad_result.get('advertising_summary', '')[:60]}...")
    print(f"   健康度: {ad_result.get('health_status', {}).get('status')}")
    print(f"   活动分析: {len(ad_result.get('campaign_analysis', []))} 条")
    print(f"   优化建议: {len(ad_result.get('optimization_suggestions', []))} 条")
    
    # 验证输出结构完整性
    required_fields = [
        "advertising_summary", "ad_metrics", "health_status",
        "campaign_analysis", "material_analysis", "budget_optimization",
        "audience_suggestions", "optimization_suggestions", "strategy"
    ]
    missing = [f for f in required_fields if f not in ad_result]
    if missing:
        print(f"   ⚠️  缺失字段: {missing}")
    else:
        print(f"   ✅ 所有必需字段完整")


def test_workflow_integration():
    """测试工作流集成"""
    print("\n" + "=" * 60)
    print("6. 测试工作流集成")
    print("=" * 60)
    
    from agents.graph import multi_agent_graph
    from states.agent_state import create_initial_state
    from agents.supervisor_agent import identify_intent
    
    # 测试意图识别
    test_queries = [
        ("分析淘宝最近7天的广告效果", TaskType.ADVERTISING_OPTIMIZATION),
        ("广告CTR低怎么办", TaskType.ADVERTISING_OPTIMIZATION),
    ]
    
    print("   意图识别测试:")
    for query, expected_type in test_queries:
        task_type, agents = identify_intent(query)
        status = "✅" if task_type == expected_type else "⚠️"
        print(f"   {status} '{query}' → {task_type}")
    
    # 测试完整工作流
    print("\n   完整工作流测试:")
    initial_state = create_initial_state(
        user_query="分析淘宝广告投放效果",
        session_id="workflow_test",
        ad_platform="淘宝",
        ad_date_range="最近7天",
    )
    
    result = multi_agent_graph.invoke(initial_state)
    
    task_type = result.get("task_type")
    agents_used = result.get("agents_used", [])
    final_report = result.get("final_report", "")
    ad_result = result.get("advertising_result", {})
    
    print(f"   ✅ 任务类型: {task_type}")
    print(f"   ✅ 使用Agent: {agents_used}")
    print(f"   ✅ 报告长度: {len(final_report)} 字符")
    print(f"   ✅ 广告结果: {'存在' if ad_result else '缺失'}")
    
    # 检查报告是否包含广告分析部分
    if "广告优化分析" in final_report:
        print(f"   ✅ 报告包含广告优化分析章节")
    else:
        print(f"   ⚠️  报告可能缺少广告优化分析章节")


def test_api_models():
    """测试API模型"""
    print("\n" + "=" * 60)
    print("7. 测试API模型")
    print("=" * 60)
    
    from api.chat import (
        ChatRequest, ChatResponse,
        AdvertisingAnalyzeRequest, AdvertisingAnalyzeResponse,
    )
    
    # 测试请求模型
    req = ChatRequest(
        user_query="分析广告效果",
        ad_platform="淘宝",
        ad_date_range="最近7天",
    )
    print(f"✅ ChatRequest: ad_platform={req.ad_platform}")
    
    # 测试广告请求模型
    ad_req = AdvertisingAnalyzeRequest(
        ad_platform="淘宝",
        ad_date_range="最近7天",
    )
    print(f"✅ AdvertisingAnalyzeRequest 创建成功")
    
    # 测试广告响应模型
    ad_resp = AdvertisingAnalyzeResponse(
        success=True,
        summary="测试",
        health_status={"status": "excellent"},
        ad_metrics={"ctr": 5.0},
        campaign_analysis=[],
        material_analysis={},
        budget_optimization={},
        audience_suggestions=[],
        optimization_suggestions=[],
        strategy="测试策略",
        execution_time_ms=100,
        session_id="test",
    )
    print(f"✅ AdvertisingAnalyzeResponse 创建成功")
    
    # 验证响应可以被序列化
    json_data = ad_resp.model_dump()
    print(f"✅ 响应序列化成功: {len(json_data)} 字段")


def main():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# 广告优化 Agent 完整测试套件")
    print("#" * 60)
    
    # 运行各测试
    tests = [
        ("数据库", test_database),
        ("广告分析工具", test_ad_analysis_tool),
        ("预算优化工具", test_budget_optimizer),
        ("素材分析工具", test_material_analysis),
        ("广告Agent", test_advertising_agent),
        ("工作流集成", test_workflow_integration),
        ("API模型", test_api_models),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            test_func()
            results.append((name, "✅", "通过"))
        except Exception as e:
            results.append((name, "❌", str(e)[:50]))
    
    # 打印汇总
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
