"""验证广告数据库模型"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.advertising_models import ad_db

# 生成Mock数据
count = ad_db.generate_mock_data(days=7, platform='淘宝', product='儿童防晒霜')
print(f'生成活动数: {count}')

# 查看数据概览
summary = ad_db.get_data_summary()
print(f'活动总数: {summary["campaign_count"]}')
print(f'素材总数: {summary["material_count"]}')
print(f'平台分布: {summary["platforms"]}')
print(f'日期范围: {summary["date_range"]}')

# 查询活动
campaigns = ad_db.query_campaigns(platform='淘宝')
print('\n前3个活动:')
for c in campaigns[:3]:
    roi = c['revenue'] / max(c['cost'], 1)
    print(f'  - {c["campaign_name"]}: 曝光={c["impression"]}, 点击={c["click"]}, ROI={roi:.1f}')

# 获取统计
stats = ad_db.get_campaign_stats(platform='淘宝')
print('\n整体统计:')
print(f'  总曝光: {stats["total_impression"]}')
print(f'  总点击: {stats["total_click"]}')
print(f'  总花费: {stats["total_cost"]:.2f}')
print(f'  总转化: {stats["total_conversion"]}')
print(f'  总收入: {stats["total_revenue"]:.2f}')

# 获取优质素材
top_materials = ad_db.get_top_materials(platform='淘宝', limit=5, sort_by='roi')
print('\nTOP5素材 (按ROI):')
for m in top_materials:
    print(f'  - {m["material_name"]}: ROI={m["roi"]:.1f}%, CTR={m["ctr"]*100:.2f}%')

print('\nStep2 验证成功!')
