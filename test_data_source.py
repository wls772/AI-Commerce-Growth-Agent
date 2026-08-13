# -*- coding: utf-8 -*-
import sys
import os

sys.path.insert(0, r'd:\AI Growth Operating System\ai-commerce-agent')
os.chdir(r'd:\AI Growth Operating System\ai-commerce-agent')

from mcp.database import MCPDatabase

mcp_db = MCPDatabase()

# 检查产品数据来源
products = mcp_db.search_products(limit=10)
print('=== 产品数据来源 ===')
for p in products[:5]:
    print(f"  {p['name']}: source={p.get('source', 'N/A')}")

# 检查评论数据来源
reviews = mcp_db.get_reviews_by_product(limit=10)
print('\n=== 评论数据来源 ===')
for r in reviews[:5]:
    print(f"  {r.get('product_id', 'N/A')}: source={r.get('source', 'N/A')}")

# 统计不同来源的产品数量
conn = mcp_db._get_connection()
cursor = conn.cursor()
cursor.execute("SELECT source, COUNT(*) as count FROM products GROUP BY source")
print('\n=== 产品来源统计 ===')
for row in cursor.fetchall():
    print(f"  {row['source']}: {row['count']} 个产品")

cursor.execute("SELECT source, COUNT(*) as count FROM reviews GROUP BY source")
print('\n=== 评论来源统计 ===')
for row in cursor.fetchall():
    print(f"  {row['source']}: {row['count']} 条评论")
conn.close()
