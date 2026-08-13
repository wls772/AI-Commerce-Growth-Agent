"""
Sprint 5 Tools 综合测试
"""
import sys
sys.path.insert(0, ".")

from tools.content_generator_tool import content_generator_tool
from tools.keyword_analysis_tool import keyword_analysis_tool
from tools.content_score_tool import content_score_tool

print("=" * 60)
print("Sprint 5 Tools 测试")
print("=" * 60)

product = "儿童防晒霜"
selling_points = ["SPF50+", "温和不刺激", "敏感肌可用"]
platform = "淘宝"

# ============ 测试1: 关键词分析 ============
print("\n【测试1】关键词分析")
kw_result = keyword_analysis_tool.analyze_keywords(
    product=product,
    category="防晒霜",
    platform=platform,
    selling_points=selling_points,
)
print(f"核心关键词: {[k.keyword for k in kw_result.core_keywords[:3]]}")
print(f"卖点关键词: {[k.keyword for k in kw_result.hot_selling_points[:3]]}")
print(f"长尾关键词: {[k.keyword for k in kw_result.long_tail_keywords[:3]]}")
print(f"关键词总数: {kw_result.total_keywords}")
print(f"覆盖率: {kw_result.coverage_score}")

# ============ 测试2: 内容生成 ============
print("\n【测试2】内容生成")
titles = content_generator_tool.generate_titles(
    product=product, platform=platform,
    selling_points="、".join(selling_points),
    target_user="宝妈", count=3,
)
detail = content_generator_tool.generate_detail_page(
    product=product, platform=platform,
    selling_points="、".join(selling_points),
    pain_points="担心刺激、防晒不足",
)

# ============ 测试3: 内容评分 ============
print("\n【测试3】内容评分")
# 组合所有生成内容
all_content = " ".join(
    [t["title"] for t in titles["titles"]] +
    [s["content"] for s in detail["sections"]]
)
score = content_score_tool.score_content(
    content=all_content,
    product=product,
    platform=platform,
    selling_points=selling_points,
)
print(f"相关性: {score.relevance}")
print(f"营销力度: {score.marketing_power}")
print(f"转化潜力: {score.conversion_potential}")
print(f"关键词覆盖: {score.keyword_coverage}")
print(f"综合评分: {score.overall_score}/100")

# 生成建议
suggestions = content_score_tool.generate_suggestions(
    score, all_content, product, platform
)
print(f"\n优化建议:")
for s in suggestions:
    print(f"  {s}")

print("\n" + "=" * 60)
print("✅ 所有工具测试通过!")
