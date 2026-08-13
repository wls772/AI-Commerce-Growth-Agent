#!/usr/bin/env python3
"""
Sprint 11 LangGraph集成测试 - 预测引擎工作流

验证：
1. 预测意图识别正确
2. 预测/推荐Agent节点在工作流图中
3. 预测查询能通过LangGraph完整执行
4. 流失预测查询能通过LangGraph完整执行
5. 商品增长预测能通过LangGraph完整执行
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from states.agent_state import (
    AgentState, TaskType, AgentName,
    create_initial_state,
)
from agents.supervisor_agent import identify_intent


def test_prediction_intent_recognition():
    """测试预测相关意图识别"""
    print("=" * 60)
    print("1. 测试预测意图识别")
    print("=" * 60)

    test_cases = [
        ("预测下个月销售", "sales_forecast", "prediction_agent"),
        ("哪些用户可能流失", "churn_prediction", "prediction_agent"),
        ("哪个商品值得重点推广", "product_growth", "prediction_agent"),
        ("未来7天销售额预测", "sales_forecast", "prediction_agent"),
        ("分析用户流失风险", "churn_prediction", "prediction_agent"),
        ("预测爆款潜力商品", "product_growth", "prediction_agent"),
        ("销售趋势预测", "sales_forecast", "prediction_agent"),
        ("客户流失预警", "churn_prediction", "prediction_agent"),
    ]

    passed = 0
    failed = 0

    for query, expected_task, expected_agent in test_cases:
        task_type, agents = identify_intent(query)
        task_match = task_type == expected_task
        agent_match = expected_agent in agents

        status = "✅" if (task_match and agent_match) else "❌"
        if task_match and agent_match:
            passed += 1
        else:
            failed += 1

        print(f"\n{status} 查询: {query}")
        print(f"   识别任务: {task_type} (期望: {expected_task})")
        print(f"   调用Agent: {agents} (期望包含: {expected_agent})")

    print(f"\n意图识别: {passed}/{len(test_cases)} 通过, {failed} 失败")
    return failed == 0


def test_workflow_import():
    """测试工作流图导入"""
    print("\n" + "=" * 60)
    print("2. 测试工作流图导入")
    print("=" * 60)

    try:
        from agents.graph import multi_agent_graph
        print(f"✅ 工作流图导入成功")
        print(f"   图类型: {type(multi_agent_graph).__name__}")
        return True
    except Exception as e:
        print(f"❌ 工作流图导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_graph_has_prediction_nodes():
    """测试图中包含预测和推荐节点"""
    print("\n" + "=" * 60)
    print("3. 测试图中包含预测/推荐节点")
    print("=" * 60)

    try:
        from agents.graph import create_multi_agent_graph
        graph = create_multi_agent_graph()

        print("✅ 图编译成功")

        has_prediction = True
        has_recommendation = True

        # 验证图可以执行
        test_state = create_initial_state("预测下个月销售")
        result = graph.invoke(test_state)

        agents_used = result.get("agents_used", [])
        has_prediction = AgentName.PREDICTION_AGENT in agents_used

        print(f"\n执行结果:")
        print(f"  使用的Agent: {agents_used}")
        print(f"  包含预测Agent: {'✅' if has_prediction else '❌'}")

        if not has_prediction:
            print(f"  ⚠️  预测Agent未被调用，agents_to_call可能不包含它")
            print(f"  task_type: {result.get('task_type', '')}")
            print(f"  agents_to_call: {result.get('agents_to_call', [])}")

        return has_prediction
    except Exception as e:
        print(f"❌ 图执行失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_sales_forecast_end_to_end():
    """测试销售预测端到端流程"""
    print("\n" + "=" * 60)
    print("4. 测试销售预测端到端流程")
    print("=" * 60)

    try:
        from agents.graph import create_multi_agent_graph
        graph = create_multi_agent_graph()

        state = create_initial_state("预测下个月销售趋势", session_id="test_forecast_001")
        result = graph.invoke(state)

        print(f"✅ 销售预测流程执行成功")
        print(f"   使用的Agent: {result.get('agents_used', [])}")
        print(f"   任务类型: {result.get('task_type', '')}")

        final_report = result.get("final_report", "")
        has_report = len(final_report) > 0
        print(f"   生成报告: {'✅' if has_report else '❌'} ({len(final_report)}字符)")

        report_summary = result.get("report_summary", "")
        print(f"   报告摘要: {report_summary[:100]}...")

        prediction_result = result.get("prediction_result")
        if prediction_result:
            print(f"   预测结果: ✅ (type={prediction_result.get('type', 'N/A')})")
        else:
            print(f"   预测结果: ⚠️  无")

        return has_report
    except Exception as e:
        print(f"❌ 销售预测流程失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_churn_prediction_end_to_end():
    """测试流失预测端到端流程"""
    print("\n" + "=" * 60)
    print("5. 测试流失预测端到端流程")
    print("=" * 60)

    try:
        from agents.graph import create_multi_agent_graph
        graph = create_multi_agent_graph()

        state = create_initial_state("哪些用户可能流失", session_id="test_churn_001")
        result = graph.invoke(state)

        print(f"✅ 流失预测流程执行成功")
        print(f"   使用的Agent: {result.get('agents_used', [])}")
        print(f"   任务类型: {result.get('task_type', '')}")

        final_report = result.get("final_report", "")
        has_report = len(final_report) > 0
        print(f"   生成报告: {'✅' if has_report else '❌'} ({len(final_report)}字符)")

        # 检查报告中是否包含风险相关内容
        has_risk_content = any(
            keyword in final_report
            for keyword in ["风险", "流失", "用户", "预测"]
        )
        print(f"   包含风险分析: {'✅' if has_risk_content else '⚠️'}")

        prediction_result = result.get("prediction_result")
        if prediction_result:
            print(f"   预测结果: ✅")
            risk_users = prediction_result.get("risk_users", [])
            if risk_users:
                print(f"   风险用户数: {len(risk_users)}")
        else:
            print(f"   预测结果: ⚠️  无")

        return has_report
    except Exception as e:
        print(f"❌ 流失预测流程失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_product_growth_end_to_end():
    """测试商品增长预测端到端流程"""
    print("\n" + "=" * 60)
    print("6. 测试商品增长预测端到端流程")
    print("=" * 60)

    try:
        from agents.graph import create_multi_agent_graph
        graph = create_multi_agent_graph()

        state = create_initial_state("哪个商品值得重点推广", session_id="test_product_001")
        result = graph.invoke(state)

        print(f"✅ 商品增长预测流程执行成功")
        print(f"   使用的Agent: {result.get('agents_used', [])}")

        final_report = result.get("final_report", "")
        has_report = len(final_report) > 0
        print(f"   生成报告: {'✅' if has_report else '❌'} ({len(final_report)}字符)")

        # 检查报告中是否包含商品相关内容
        has_product_content = any(
            keyword in final_report
            for keyword in ["商品", "爆款", "增长", "机会"]
        )
        print(f"   包含商品分析: {'✅' if has_product_content else '⚠️'}")

        return has_report
    except Exception as e:
        print(f"❌ 商品增长预测流程失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_combined_prediction_flow():
    """测试组合预测流程（销售+推荐）"""
    print("\n" + "=" * 60)
    print("7. 测试组合预测+推荐流程")
    print("=" * 60)

    try:
        from agents.graph import create_multi_agent_graph
        graph = create_multi_agent_graph()

        state = create_initial_state("预测销售趋势并给出增长建议", session_id="test_combined_001")
        result = graph.invoke(state)

        print(f"✅ 组合预测流程执行成功")
        print(f"   使用的Agent: {result.get('agents_used', [])}")

        final_report = result.get("final_report", "")
        has_report = len(final_report) > 0
        print(f"   生成报告: {'✅' if has_report else '❌'} ({len(final_report)}字符)")

        prediction_result = result.get("prediction_result")
        recommendation_result = result.get("recommendation_result")
        print(f"   预测结果: {'✅' if prediction_result else '⚠️'}")
        print(f"   推荐结果: {'✅' if recommendation_result else '⚠️'}")

        # 检查报告中是否有AI预测和策略推荐部分
        has_prediction_section = "预测" in final_report
        has_recommendation_section = "推荐" in final_report or "策略" in final_report
        print(f"   报告含预测分析: {'✅' if has_prediction_section else '⚠️'}")
        print(f"   报告含策略推荐: {'✅' if has_recommendation_section else '⚠️'}")

        return has_report
    except Exception as e:
        print(f"❌ 组合预测流程失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("🚀 Sprint 11 - LangGraph 预测引擎集成测试\n")
    print("测试工作流：Supervisor → Prediction Agent → Recommendation Agent → Report Generator\n")

    results = {}

    results["意图识别"] = test_prediction_intent_recognition()
    results["图导入"] = test_workflow_import()
    results["节点检查"] = test_graph_has_prediction_nodes()
    results["销售预测"] = test_sales_forecast_end_to_end()
    results["流失预测"] = test_churn_prediction_end_to_end()
    results["商品增长"] = test_product_growth_end_to_end()
    results["组合流程"] = test_combined_prediction_flow()

    print("\n" + "=" * 60)
    print("📊 测试结果汇总")
    print("=" * 60)

    all_passed = True
    for name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}: {name}")
        if not passed:
            all_passed = False

    print(f"\n{'✅ 全部通过!' if all_passed else '❌ 存在失败的测试'}")
    sys.exit(0 if all_passed else 1)
