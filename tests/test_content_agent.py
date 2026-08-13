"""
Content Agent 快速测试
"""
import sys
sys.path.insert(0, ".")

from agents.content_agent import content_agent_node
from states.agent_state import create_initial_state

# 测试1: 直接指定参数
print("=" * 60)
print("测试1: 指定参数生成内容")
print("=" * 60)

state = create_initial_state(
    user_query="生成儿童防晒霜618小红书推广内容",
    content_product="儿童防晒霜",
    content_platform="小红书",
    content_goal="618大促",
)

result = content_agent_node(state)
content_result = result.get("content_result", {})

print(f"\n摘要:")
print(content_result.get("content_summary", "")[:200])

print(f"\n标题 ({len(content_result.get('titles', []))}个):")
for t in content_result.get("titles", [])[:3]:
    print(f"  [{t.get('version','?')}] {t.get('title','')}")

xhs = content_result.get("xiaohongshu", {})
print(f"\n小红书笔记 ({len(xhs.get('posts', []))}篇):")
for post in xhs.get("posts", [])[:2]:
    print(f"  [{post.get('style','')}] {post.get('title','')}")

score = content_result.get("content_score", {})
if score:
    print(f"\n内容评分:")
    print(f"  相关性: {score.get('relevance', 0)}")
    print(f"  营销力度: {score.get('marketing_power', 0)}")
    print(f"  综合: {score.get('overall_score', 0)}/100")

recs = content_result.get("recommendations", [])
if recs:
    print(f"\n优化建议:")
    for r in recs:
        print(f"  {r}")

# 测试2: 带知识增强
print("\n" + "=" * 60)
print("测试2: 带知识增强生成")
print("=" * 60)

state2 = create_initial_state(
    user_query="帮我设计婴儿奶粉淘宝详情页",
    content_product="婴儿奶粉",
    content_platform="淘宝",
    target_product="婴儿奶粉",
)
state2["knowledge_context"] = "品牌定位：专业安全。核心卖点：接近母乳、DHA、益生菌。目标用户：宝妈。"
state2["competitive_result"] = {
    "feature_analysis": {
        "common_features": [
            {"feature": "接近母乳", "frequency": 3},
            {"feature": "DHA", "frequency": 2},
        ]
    },
    "review_analysis": {
        "pain_points": [
            {"description": "担心营养不够全面", "category": "营养"},
        ]
    },
    "opportunities": ["高端有机市场空白：暂无有机认证产品"],
}

result2 = content_agent_node(state2)
content_result2 = result2.get("content_result", {})

print(f"\n摘要:")
print(content_result2.get("content_summary", "")[:200])

print(f"\n详情页段落:")
for page in content_result2.get("detail_pages", []):
    for s in page.get("sections", [])[:3]:
        print(f"  [{s.get('section_type','')}] {s.get('title','')}")

print("\n" + "=" * 60)
print("✅ Content Agent 测试通过!")
