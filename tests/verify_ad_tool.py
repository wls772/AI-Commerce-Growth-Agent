"""验证广告指标分析工具"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.advertising_analysis_tool import ad_analysis_tool

# 1. 测试指标计算
print("=" * 50)
print("1. 指标计算测试")
print("=" * 50)
metrics = ad_analysis_tool.calculate_metrics(
    impression=100000,
    click=5000,
    conversion=200,
    cost=15000,
    revenue=60000,
)
print(f"CTR: {metrics.ctr:.2f}%")
print(f"CPC: {metrics.cpc:.2f}元")
print(f"CVR: {metrics.cvr:.2f}%")
print(f"CPA: {metrics.cpa:.2f}元")
print(f"ROI: {metrics.roi:.2f}%")
print(f"客单价: {metrics.avg_order_value:.2f}元")

# 2. 测试健康度诊断
print("\n" + "=" * 50)
print("2. 健康度诊断测试")
print("=" * 50)
health = ad_analysis_tool.diagnose_health(metrics, "淘宝")
print(f"状态: {health.status}")
print(f"评分: {health.score}")
print(f"问题: {health.problems}")
print(f"亮点: {health.highlights}")

# 3. 测试活动分析
print("\n" + "=" * 50)
print("3. 活动分析测试")
print("=" * 50)
analyses = ad_analysis_tool.analyze_campaigns(platform="淘宝")
print(f"分析活动数: {len(analyses)}")
for a in analyses[:3]:
    print(f"\n  {a.campaign_name}:")
    print(f"    状态: {a.health.status}, 评分: {a.health.score}")
    print(f"    CTR: {a.metrics.ctr:.2f}%, ROI: {a.metrics.roi:.1f}%")
    print(f"    问题: {a.health.problems[:2]}")

# 4. 测试问题活动
print("\n" + "=" * 50)
print("4. 问题活动测试")
print("=" * 50)
problems = ad_analysis_tool.get_problem_campaigns(platform="淘宝", limit=3)
print(f"问题活动数: {len(problems)}")
for p in problems:
    print(f"  - {p.campaign_name}: 评分{p.health.score}")

# 5. 测试整体分析
print("\n" + "=" * 50)
print("5. 整体分析测试")
print("=" * 50)
overall = ad_analysis_tool.get_overall_analysis(platform="淘宝")
print(f"状态: {overall['status']}")
if overall['status'] == 'ok':
    print(f"活动数: {overall['campaign_count']}")
    print(f"状态分布: {overall['status_distribution']}")
    print(f"整体CTR: {overall['overall_metrics']['ctr']:.2f}%")
    print(f"整体ROI: {overall['overall_metrics']['roi']:.1f}%")

print("\nStep3 验证成功!")
