"""
Content Generator Tool 快速测试
"""
import sys
sys.path.insert(0, ".")

from tools.content_generator_tool import content_generator_tool

print("=" * 60)
print("Content Generator Tool 测试")
print("=" * 60)

# 测试1: 标题生成
print("\n【测试1】标题生成")
titles_result = content_generator_tool.generate_titles(
    product="儿童防晒霜",
    platform="淘宝",
    brand_tone="专业、安全、温和",
    selling_points="SPF50+、温和不刺激、敏感肌可用",
    target_user="宝妈、家长",
    goal="618大促",
    count=3,
)
for t in titles_result["titles"]:
    print(f"  版本{t['version']}: {t['title']}")
    print(f"    关键词: {t['keywords']}")
    print(f"    搜索热度: {t['search_volume']}")

# 测试2: 详情页生成
print("\n【测试2】详情页生成")
detail_result = content_generator_tool.generate_detail_page(
    product="儿童防晒霜",
    platform="淘宝",
    brand_tone="专业、安全、温和",
    selling_points="SPF50+、温和不刺激、敏感肌可用",
    target_user="宝妈、家长",
    pain_points="担心刺激、担心防晒效果不够、担心闷痘",
    differentiation="专为儿童研发、皮肤科推荐",
)
for section in detail_result["sections"]:
    print(f"  [{section['section_type']}] {section['title']}")
    print(f"    {section['content'][:80]}...")

# 测试3: 小红书内容
print("\n【测试3】小红书内容生成")
xhs_result = content_generator_tool.generate_xiaohongshu(
    product="儿童防晒霜",
    brand_tone="专业、安全、温和",
    selling_points="SPF50+、温和不刺激、敏感肌可用",
    target_user="宝妈、家长",
    goal="618推广",
    differentiation="专为儿童研发、皮肤科推荐",
)
print(f"  标题数量: {len(xhs_result['titles'])}")
print(f"  笔记数量: {len(xhs_result['posts'])}")
if xhs_result["titles"]:
    print(f"  第一个标题: {xhs_result['titles'][0]}")
if xhs_result["posts"]:
    post = xhs_result["posts"][0]
    print(f"  第一篇笔记 ({post['style']}): {post['content'][:100]}...")

print("\n" + "=" * 60)
print("✅ Content Generator Tool 测试通过!")
