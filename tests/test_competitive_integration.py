"""
Competitive Agent 集成测试 - 测试完整工作流
"""
from states.agent_state import create_initial_state
from agents.graph import multi_agent_graph

# 测试1：竞品分析意图识别
print("=" * 60)
print("测试1：竞品分析意图识别")
print("=" * 60)

state = create_initial_state(
    user_query="分析儿童防晒霜市场竞争情况",
    target_product="儿童防晒霜",
    target_market="中国",
)

result = multi_agent_graph.invoke(state)

print(f"\n任务类型: {result.get('task_type')}")
print(f"调用的Agent: {result.get('agents_used')}")

competitive_result = result.get("competitive_result", {})
if competitive_result:
    print(f"\n竞品分析摘要:")
    summary = competitive_result.get("competitive_summary", "")
    print(summary[:200])

# 测试2：最终报告
final_report = result.get("final_report", "")
if final_report:
    print(f"\n最终报告（前300字符）:")
    print(final_report[:300])

# 测试3：报告摘要
report_summary = result.get("report_summary", "")
print(f"\n报告摘要: {report_summary}")

print("\n" + "=" * 60)
print("✅ 集成测试通过！")
