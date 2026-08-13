#!/usr/bin/env python3
"""
诊断知识库状态
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from knowledge.rag.vector_store import vector_store

# 初始化并检查
vector_store.initialize()

print(f"向量总数: {vector_store.total_count}")
print(f"元数据记录数: {len(vector_store._metadata)}")

# 检查metadata结构
if vector_store._metadata:
    # metadata 是 dict[int, dict] 结构
    first_key = next(iter(vector_store._metadata))
    first_value = vector_store._metadata[first_key]
    print(f"\nmetadata结构示例: key={first_key}, value_type={type(first_value)}")
    if isinstance(first_value, dict):
        print(f"  字段: {list(first_value.keys())}")
        
        from collections import Counter
        doc_types = Counter(v.get("doc_type", "unknown") for v in vector_store._metadata.values() if isinstance(v, dict))
        print("\n文档类型分布:")
        for dt, count in doc_types.items():
            print(f"  {dt}: {count}")

# 测试搜索
print("\n测试搜索 '广告投放':")
results = vector_store.search("广告投放", top_k=3)
print(f"  结果数: {len(results)}")
for r in results:
    print(f"  - [{r.get('doc_type', '')}] {r.get('content', '')[:80]}...")
