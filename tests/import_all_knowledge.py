#!/usr/bin/env python3
"""
完整导入所有知识文档（包含广告优化）
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from knowledge.rag.retriever import retriever as knowledge_retriever
from knowledge.config import DocumentType, DOCUMENTS_DIR
from app.logger import logger


def import_all_knowledge():
    """导入所有知识文档"""
    print("=" * 50)
    print("导入所有知识文档")
    print("=" * 50)
    
    doc_types = [
        DocumentType.BRAND,
        DocumentType.PRODUCTS,
        DocumentType.MARKETING,
        DocumentType.OPERATION_CASES,
        DocumentType.ADVERTISING,
    ]
    
    total_chunks = 0
    
    for doc_type in doc_types:
        type_dir = DOCUMENTS_DIR / doc_type
        if not type_dir.exists():
            print(f"\n⏭️  跳过 {doc_type}: 目录不存在")
            continue
        
        doc_files = list(type_dir.glob("*.md")) + list(type_dir.glob("*.txt"))
        if not doc_files:
            print(f"\n⏭️  跳过 {doc_type}: 无文档")
            continue
        
        print(f"\n📁 导入 {doc_type} ({len(doc_files)} 个文件):")
        
        for file_path in sorted(doc_files):
            try:
                chunks = knowledge_retriever.add_knowledge(
                    file_path=file_path,
                    doc_type=doc_type,
                )
                total_chunks += chunks
                print(f"  ✅ {file_path.name}: {chunks} 个文档块")
            except Exception as e:
                print(f"  ❌ {file_path.name} 失败: {e}")
    
    print(f"\n{'=' * 50}")
    print(f"共导入 {total_chunks} 个文档块")
    print(f"{'=' * 50}")


def verify_retrieval():
    """验证知识检索"""
    print("\n验证知识检索...")
    
    test_queries = {
        "brand": ["品牌定位", "品牌调性"],
        "products": ["产品卖点", "商品规格"],
        "marketing": ["促销活动", "营销策略"],
        "advertising": ["广告ROI优化", "CTR提升", "大促投放"],
    }
    
    for doc_type, queries in test_queries.items():
        print(f"\n📚 {doc_type}:")
        for query in queries:
            results = knowledge_retriever.retrieve(
                query=query,
                doc_type=doc_type,
                top_k=2,
            )
            count = len(results)
            status = "✅" if count > 0 else "❌"
            print(f"  {status} '{query}': {count} 条结果")


if __name__ == "__main__":
    import_all_knowledge()
    verify_retrieval()
