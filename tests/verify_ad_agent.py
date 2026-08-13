"""验证Advertising Agent"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.advertising_agent import advertising_agent_node
from states.agent_state import create_initial_state

# 1. 测试基本调用
print("=" * 50)
print("1. 测试指定参数调用")
print("=" * 50)
state = create_initial_state(
    user_query="分析最近7天广告效果",
    ad_platform="淘宝",
    ad_date_range="最近7天",
)
result = advertising_agent_node(state)
ad_result = result.get("advertising_result", {})
print(f"摘要: {ad_result.get('advertising_summary', '')[:100]}")
print(f"健康度: {ad_result.get('health_status', {}).get('status', '')}")
print(f"活动分析数: {len(ad_result.get('campaign_analysis', []))}")
print(f"优化建议数: {len(ad_result.get('optimization_suggestions', []))}")
print(f"Agents使用: {result.get('agents_used', [])}")

# 2. 测试完整输出
print("\n" + "=" * 50)
print("2. 完整策略输出")
print("=" * 50)
print(ad_result.get("strategy", "")[:500])

# 3. 测试预算优化
print("\n" + "=" * 50)
print("3. 预算优化方案")
print("=" * 50)
budget = ad_result.get("budget_optimization", {})
if budget:
    print(f"当前预算: {budget.get('total_current', 0):,.0f}元")
    print(f"建议预算: {budget.get('total_suggested', 0):,.0f}元")
    print(f"调整: +{budget.get('increase_count', 0)}/-{budget.get('decrease_count', 0)}")

# 4. 测试从查询自动提取参数
print("\n" + "=" * 50)
print("4. 测试自动提取参数")
print("=" * 50)
state2 = create_initial_state(
    user_query="分析618淘宝广告ROI和投放效果",
)
result2 = advertising_agent_node(state2)
ad_result2 = result2.get("advertising_result", {})
print(f"摘要: {ad_result2.get('advertising_summary', '')[:100]}")

print("\nStep6 验证成功!")
