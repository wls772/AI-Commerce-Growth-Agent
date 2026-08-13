"""验证预算优化工具"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.budget_optimizer_tool import budget_optimizer_tool

# 1. 基本优化
print("=" * 50)
print("1. 预算优化测试")
print("=" * 50)
plan = budget_optimizer_tool.optimize_budget(platform="淘宝")
print(f"总预算: {plan.total_current_budget:,.0f} → {plan.total_suggested_budget:,.0f}元")
print(f"预算变化: {plan.total_change:,.0f}元 ({plan.total_change_percent:.1f}%)")
print(f"调整统计: 增加{plan.increase_count}, 减少{plan.decrease_count}, 暂停{plan.stop_count}, 保持{plan.keep_count}")
print(f"\n摘要: {plan.summary}")

# 2. 显示前3个调整
print("\n" + "=" * 50)
print("2. 前3个预算调整")
print("=" * 50)
for adj in plan.adjustments[:3]:
    action_icon = {"increase": "📈", "decrease": "📉", "stop": "⏹️", "keep": "✏️"}.get(adj.action, "❓")
    print(f"\n  {action_icon} {adj.campaign_name}:")
    print(f"    {adj.current_budget:,.0f} → {adj.suggested_budget:,.0f}元 ({adj.change_percent:+.1f}%)")
    print(f"    原因: {adj.reason}")

print("\nStep4 验证成功!")
