"""
Vector Store - 向量存储
基于NumPy实现轻量级向量存储和检索
支持持久化到磁盘，支持按文档类型过滤

特性：
1. NumPy数组存储向量
2. SQLite存储元数据（文本、来源、类型）
3. 支持持久化到磁盘
4. 支持按doc_type过滤检索
5. 纯Python实现，无C++依赖
"""

import json
import os
from pathlib import Path
from typing import Optional

import numpy as np
from pydantic import BaseModel

from knowledge.config import VECTOR_DB_DIR
from knowledge.embeddings import embedding_service
from knowledge.database import knowledge_db
from knowledge.rag.splitter import DocumentChunk
from app.logger import logger


class StoredChunk(BaseModel):
    """存储的知识块"""
    index_id: int
    chunk_id: str
    content: str
    embedding: list[float] = []  # 存储embedding以便持久化
    source_file: str
    doc_type: str
    headings: list[str] = []
    metadata: dict = {}


class VectorStore:
    """
    向量存储（纯Python实现）
    
    使用NumPy数组进行向量存储和余弦相似度计算。
    优势：无C++依赖，跨平台兼容。
    
    用法：
    ```python
    store = VectorStore()
    store.initialize()
    
    store.add_document(chunks, doc_type="brand")
    results = store.search("防晒霜", top_k=5, doc_type="products")
    ```
    """

    def __init__(
        self,
        persist_dir: Optional[Path] = None,
        vector_size: int = 384,
    ):
        self._persist_dir = persist_dir or VECTOR_DB_DIR
        self._vector_size = vector_size
        self._vectors = None  # NumPy数组
        self._metadata: dict[int, StoredChunk] = {}
        self._is_initialized = False

    def initialize(self):
        """初始化或加载向量索引"""
        if self._is_initialized:
            return

        self._persist_dir.mkdir(parents=True, exist_ok=True)

        vectors_path = self._persist_dir / "vectors.npy"
        metadata_path = self._persist_dir / "metadata.json"

        if vectors_path.exists() and metadata_path.exists():
            logger.info(f"[VectorStore] 加载已有索引: {vectors_path}")
            self._vectors = np.load(str(vectors_path))

            with open(metadata_path, "r", encoding="utf-8") as f:
                metadata_list = json.load(f)
                for item in metadata_list:
                    chunk = StoredChunk(**item)
                    self._metadata[chunk.index_id] = chunk

            logger.info(f"[VectorStore] 索引加载成功: {len(self._metadata)} 条记录")
        else:
            logger.info("[VectorStore] 创建新的向量存储")
            self._vectors = np.zeros((0, self._vector_size), dtype=np.float32)
            self._metadata = {}

        self._is_initialized = True

    @property
    def total_count(self) -> int:
        """获取向量总数"""
        return len(self._metadata)

    def add_document(
        self,
        chunks: list[DocumentChunk],
        doc_type: str = "unknown",
        source_file: str = "",
    ) -> list[int]:
        """添加文档切片到向量存储"""
        self.initialize()

        if not chunks:
            return []

        logger.info(f"[VectorStore] 添加文档: {len(chunks)}个切片, 类型={doc_type}")

        # 向量化
        texts = [chunk.content for chunk in chunks]
        embeddings = embedding_service.embed_texts(texts)

        if not embeddings or all(all(v == 0.0 for v in emb) for emb in embeddings):
            logger.warning("[VectorStore] 向量化失败，跳过添加")
            return []

        # 添加向量
        new_vectors = np.array(embeddings, dtype=np.float32)
        start_id = len(self._metadata)
        
        if len(self._vectors) == 0:
            self._vectors = new_vectors
        else:
            self._vectors = np.vstack([self._vectors, new_vectors])

        # 记录元数据
        added_ids = []
        for i, chunk in enumerate(chunks):
            index_id = start_id + i
            stored = StoredChunk(
                index_id=index_id,
                chunk_id=chunk.chunk_id,
                content=chunk.content,
                embedding=embeddings[i],
                source_file=source_file or chunk.metadata.get("source_file", ""),
                doc_type=doc_type,
                headings=chunk.metadata.get("headings", []),
                metadata=chunk.metadata,
            )
            self._metadata[index_id] = stored
            added_ids.append(index_id)

        # 持久化
        self._save()

        logger.info(f"[VectorStore] 文档添加成功: {len(added_ids)}个向量")

        # 记录到数据库
        knowledge_db.add_document(
            file_name=source_file or doc_type,
            doc_type=doc_type,
            chunk_count=len(chunks),
        )

        return added_ids

    def search(
        self,
        query: str,
        top_k: int = 5,
        doc_type: Optional[str] = None,
        threshold: float = 0.1,
    ) -> list[dict]:
        """
        搜索相关知识
        
        Args:
            query: 查询文本
            top_k: 返回前K个结果
            doc_type: 文档类型过滤
            threshold: 相似度阈值（0-1，越大越宽松）
        """
        self.initialize()

        if not self._metadata or len(self._vectors) == 0:
            logger.warning("[VectorStore] 索引为空，无法搜索")
            return []

        # 查询向量化
        query_embedding = embedding_service.embed_text(query)
        query_vector = np.array(query_embedding, dtype=np.float32)

        # 计算余弦相似度
        similarities = self._compute_similarity(query_vector)

        # 获取候选索引（按类型过滤）
        candidate_indices = list(range(len(self._metadata)))
        if doc_type:
            candidate_indices = [
                idx for idx in candidate_indices
                if idx in self._metadata and self._metadata[idx].doc_type == doc_type
            ]

        if not candidate_indices:
            return []

        # 按相似度排序
        scored_indices = [
            (idx, similarities[idx])
            for idx in candidate_indices
            if idx < len(similarities)
        ]
        scored_indices.sort(key=lambda x: x[1], reverse=True)

        # 取top_k
        results = []
        for idx, score in scored_indices[:top_k]:
            if score >= threshold:
                chunk = self._metadata.get(idx)
                if chunk:
                    results.append({
                        "content": chunk.content,
                        "doc_type": chunk.doc_type,
                        "source_file": chunk.source_file,
                        "headings": chunk.headings,
                        "similarity": float(score),
                        "index_id": idx,
                    })

        logger.info(f"[VectorStore] 搜索完成: 找到 {len(results)} 个结果")
        return results

    def _compute_similarity(self, query_vector: np.ndarray) -> np.ndarray:
        """计算查询向量与所有向量的余弦相似度（自动处理维度不匹配）"""
        if len(self._vectors) == 0:
            return np.array([])

        # 维度对齐处理
        stored_dim = self._vectors.shape[1]
        query_dim = query_vector.shape[0]

        if stored_dim != query_dim:
            min_dim = min(stored_dim, query_dim)
            aligned_vectors = self._vectors[:, :min_dim] if stored_dim > query_dim else self._vectors
            aligned_query = query_vector[:min_dim] if query_dim > stored_dim else query_vector
        else:
            aligned_vectors = self._vectors
            aligned_query = query_vector

        # 归一化查询向量
        query_norm = np.linalg.norm(aligned_query)
        if query_norm > 0:
            aligned_query = aligned_query / query_norm

        # 批量计算余弦相似度
        norms = np.linalg.norm(aligned_vectors, axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-10)
        normalized_vectors = aligned_vectors / norms

        # 点积即为余弦相似度
        similarities = np.dot(normalized_vectors, aligned_query)
        return similarities

    def get_stats(self) -> dict:
        """获取存储统计"""
        self.initialize()

        type_counts: dict[str, int] = {}
        for chunk in self._metadata.values():
            doc_type = chunk.doc_type
            type_counts[doc_type] = type_counts.get(doc_type, 0) + 1

        return {
            "total_vectors": len(self._vectors) if self._vectors is not None else 0,
            "total_chunks": len(self._metadata),
            "by_type": type_counts,
            "is_initialized": self._is_initialized,
        }

    def clear(self):
        """清空所有数据"""
        self._vectors = np.zeros((0, self._vector_size), dtype=np.float32)
        self._metadata = {}
        self._save()
        logger.info("[VectorStore] 索引已清空")

    def _save(self):
        """持久化到磁盘"""
        if not self._is_initialized:
            return

        self._persist_dir.mkdir(parents=True, exist_ok=True)

        # 保存向量
        vectors_path = self._persist_dir / "vectors.npy"
        np.save(str(vectors_path), self._vectors)

        # 保存元数据（不含embedding以减小文件大小）
        metadata_path = self._persist_dir / "metadata.json"
        metadata_list = []
        for chunk in self._metadata.values():
            item = chunk.model_dump()
            item.pop("embedding", None)  # embedding已单独存储
            metadata_list.append(item)

        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(metadata_list, f, ensure_ascii=False, indent=2)

    def get_all_chunks(self, doc_type: Optional[str] = None) -> list[dict]:
        """获取所有存储的切片"""
        chunks = []
        for idx, chunk in self._metadata.items():
            if doc_type and chunk.doc_type != doc_type:
                continue
            chunks.append({
                "index_id": idx,
                "content": chunk.content,
                "doc_type": chunk.doc_type,
                "source_file": chunk.source_file,
                "headings": chunk.headings,
            })
        return chunks


# 全局向量存储实例
vector_store = VectorStore()
