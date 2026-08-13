"""验证素材分析工具"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.material_analysis_tool import material_analysis_tool

# 1. 基本分析
print("=" * 50)
print("1. 素材分析测试")
print("=" * 50)
result = material_analysis_tool.analyze_materials(platform="淘宝")
print(f"素材总数: {result.total_materials}")
print(f"素材类型: {result.material_types}")

# 2. 类型对比
print("\n" + "=" * 50)
print("2. 类型对比")
print("=" * 50)
for type_name, stats in result.type_comparison.items():
    print(f"  {type_name}:")
    print(f"    数量: {stats['count']}, 平均CTR: {stats['avg_ctr']*100:.2f}%, 平均ROI: {stats['avg_roi']:.1f}%")

# 3. 高表现素材
print("\n" + "=" * 50)
print("3. TOP3 高表现素材")
print("=" * 50)
for m in result.top_performers[:3]:
    print(f"  - {m['name']}: ROI={m['roi']:.1f}%, CTR={m['ctr']*100:.2f}%")

# 4. 低表现素材
print("\n" + "=" * 50)
print("4. TOP3 低表现素材")
print("=" * 50)
for m in result.low_performers[:3]:
    print(f"  - {m['name']}: ROI={m['roi']:.1f}%, CTR={m['ctr']*100:.2f}%")

# 5. 洞察和建议
print("\n" + "=" * 50)
print("5. 洞察和建议")
print("=" * 50)
for insight in result.insights:
    print(f"  [{insight.category}] {insight.description}")

print("\n建议:")
for rec in result.recommendations:
    print(f"  - {rec}")

print("\nStep5 验证成功!")
