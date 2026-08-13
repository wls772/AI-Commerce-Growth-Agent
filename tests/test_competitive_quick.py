"""
Competitive Agent 快速测试
"""
from agents.competitive_agent import competitive_agent_node
from states.agent_state import create_initial_state

# 测试Competitive Agent
state = create_initial_state(
    user_query="分析儿童防晒霜市场竞争情况",
    target_product="儿童防晒霜",
    target_market="中国",
)

result = competitive_agent_node(state)

competitive_result = result.get("competitive_result", {})

print("=" * 60)
print("Competitive Agent 测试结果")
print("=" * 60)

# 摘要
summary = competitive_result.get("competitive_summary", "")
print(f"\n【摘要】")
print(summary[:300])

# 竞品列表
competitors = competitive_result.get("competitors", [])
print(f"\n【竞品列表】共 {len(competitors)} 个竞品")
for i, c in enumerate(competitors, 1):
    price_str = f"¥{c['price']:.0f}" if c.get("price") else "N/A"
    brand = c.get("brand", "未知品牌")
    print(f"  {i}. [{brand}] {c['name']} - {price_str}")

# 价格分析
price_analysis = competitive_result.get("price_analysis", {})
if price_analysis:
    print(f"\n【价格分析】")
    print(f"  最低价: ¥{price_analysis.get('lowest', 'N/A')}")
    print(f"  最高价: ¥{price_analysis.get('highest', 'N/A')}")
    print(f"  均价: ¥{price_analysis.get('average', 'N/A')}")
    insights = price_analysis.get("price_insights", [])
    for ins in insights[:2]:
        print(f"  💡 {ins}")

# 机会
opportunities = competitive_result.get("opportunities", [])
print(f"\n【市场机会】共 {len(opportunities)} 个")
for opp in opportunities:
    print(f"  {opp}")

# 威胁
threats = competitive_result.get("threats", [])
print(f"\n【竞争威胁】共 {len(threats)} 个")
for threat in threats:
    print(f"  {threat}")

print("\n" + "=" * 60)
print("✅ Competitive Agent 测试通过!")
