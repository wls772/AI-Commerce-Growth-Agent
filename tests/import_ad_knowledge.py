#!/usr/bin/env python3
"""
导入广告优化知识文档到向量数据库
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from knowledge.rag.retriever import retriever as knowledge_retriever
from knowledge.config import DocumentType, DOCUMENTS_DIR
from app.logger import logger


def import_advertising_knowledge():
    """导入广告优化知识文档"""
    print("=" * 50)
    print("导入广告优化知识文档")
    print("=" * 50)
    
    ad_dir = DOCUMENTS_DIR / "advertising"
    
    if not ad_dir.exists():
        print(f"❌ 广告知识目录不存在: {ad_dir}")
        return
    
    total_chunks = 0
    
    for file_path in sorted(ad_dir.glob("*.md")):
        try:
            chunks = knowledge_retriever.add_knowledge(
                file_path=file_path,
                doc_type=DocumentType.ADVERTISING,
            )
            total_chunks += chunks
            print(f"✅ {file_path.name}: 导入 {chunks} 个文档块")
        except Exception as e:
            print(f"❌ {file_path.name} 导入失败: {e}")
    
    print(f"\n共导入 {total_chunks} 个文档块")


def verify_retrieval():
    """验证知识检索"""
    print("\n" + "=" * 50)
    print("验证知识检索")
    print("=" * 50)
    
    queries = [
        "广告投放ROI优化",
        "CTR低怎么办",
        "大促广告策略",
    ]
    
    for query in queries:
        results = knowledge_retriever.retrieve(
            query=query,
            doc_type="advertising",
            top_k=3,
        )
        if results:
            print(f"\n查询: {query}")
            print(f"  找到 {len(results)} 条结果")
            for i, result in enumerate(results[:2], 1):
                content = result.get("content", "")[:100]
                print(f"  {i}. {content}...")
        else:
            print(f"\n查询: {query} - 未找到结果")


if __name__ == "__main__":
    import_advertising_knowledge()
    verify_retrieval()
