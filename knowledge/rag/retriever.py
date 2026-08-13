"""
Retriever - 知识检索器
为Agent提供简单易用的知识检索接口

特性：
1. 智能路由 - 根据任务类型自动选择知识源
2. 格式化输出 - 转为LLM友好的文本格式
3. 优雅降级 - 知识库为空时不影响主流程
4. 便捷添加 - 一行代码添加知识文档
"""

from pathlib import Path
from typing import Optional

from knowledge.rag.vector_store import VectorStore, vector_store
from knowledge.rag.loader import document_loader
from knowledge.rag.splitter import document_splitter
from knowledge.config import DOCUMENTS_DIR
from app.logger import logger


# 任务类型到知识源的映射
TASK_TYPE_TO_DOC_TYPES: dict[str, list[str]] = {
    "sales_analysis": ["products", "marketing"],
    "user_analysis": ["brand", "products"],
    "growth_strategy": ["marketing", "operation_cases", "products"],
    "competitive_analysis": ["products", "operation_cases"],
    "content_marketing": ["marketing", "products", "brand"],
    "advertising_optimization": ["advertising", "marketing", "operation_cases"],
    "combined": ["brand", "products", "marketing", "operation_cases", "advertising"],
}

# 文档类型显示名
DOC_TYPE_NAMES: dict[str, str] = {
    "brand": "品牌知识",
    "products": "商品知识",
    "marketing": "营销知识",
    "operation_cases": "运营案例",
    "advertising": "广告优化",
}


class KnowledgeRetriever:
    """
    知识检索器
    
    为Agent提供统一的知识检索接口，封装VectorStore的底层复杂度。
    
    用法：
    ```python
    retriever = KnowledgeRetriever()
    
    # 基础检索
    results = retriever.retrieve("防晒霜", doc_type="products")
    
    # 智能检索（Agent专用）
    context = retriever.retrieve_for_agent("如何提升销量", task_type="growth_strategy")
    
    # 添加知识
    retriever.add_knowledge("brand_positioning.md", doc_type="brand")
    ```
    """

    def __init__(self, store: Optional[VectorStore] = None):
        """
        初始化检索器
        
        Args:
            store: VectorStore实例，默认使用全局实例
        """
        self._store = store or vector_store

    def retrieve(
        self,
        query: str,
        doc_type: Optional[str] = None,
        top_k: int = 5,
        threshold: float = 0.1,
    ) -> list[dict]:
        """
        基础知识检索
        
        Args:
            query: 查询文本
            doc_type: 文档类型过滤 (brand/products/marketing/operation_cases)
            top_k: 返回前K个结果
            threshold: 相似度阈值
            
        Returns:
            搜索结果列表
        """
        if not self._store or self._store.total_count == 0:
            logger.warning("[Retriever] 知识库为空，返回空结果")
            return []

        return self._store.search(
            query=query,
            top_k=top_k,
            doc_type=doc_type,
            threshold=threshold,
        )

    def retrieve_for_agent(
        self,
        query: str,
        task_type: str = "",
        top_k_per_source: int = 3,
    ) -> str:
        """
        Agent专用智能检索
        
        根据任务类型自动选择知识源，检索后格式化输出。
        
        Args:
            query: 用户查询
            task_type: 任务类型 (sales_analysis/user_analysis/growth_strategy/combined)
            top_k_per_source: 每个知识源返回的结果数
            
        Returns:
            格式化的知识上下文文本，供LLM使用
        """
        # 确保store已初始化
        if self._store and not self._store._is_initialized:
            self._store.initialize()
        
        if not self._store or self._store.total_count == 0:
            logger.info("[Retriever] 知识库为空，返回空上下文")
            return ""

        # 确定要检索的文档类型
        doc_types_to_search = TASK_TYPE_TO_DOC_TYPES.get(
            task_type,
            ["brand", "products", "marketing", "operation_cases"],
        )

        logger.info(
            f"[Retriever] 智能检索: query='{query[:30]}...', "
            f"task_type={task_type}, sources={doc_types_to_search}"
        )

        # 分类型检索
        all_results = []
        for doc_type in doc_types_to_search:
            results = self._store.search(
                query=query,
                top_k=top_k_per_source,
                doc_type=doc_type,
                threshold=0.05,  # 放宽阈值以获取更多结果
            )
            all_results.extend(results)

        if not all_results:
            logger.info("[Retriever] 未找到相关知识")
            return ""

        # 去重（基于content）
        seen_contents = set()
        unique_results = []
        for result in all_results:
            content_hash = result["content"][:100]  # 用前100字符去重
            if content_hash not in seen_contents:
                seen_contents.add(content_hash)
                unique_results.append(result)

        # 按相似度排序
        unique_results.sort(key=lambda x: x.get("similarity", 0), reverse=True)

        # 限制总数量
        unique_results = unique_results[:10]

        logger.info(f"[Retriever] 检索完成: {len(unique_results)}条知识")

        # 格式化为LLM友好的文本
        return self.format_context(unique_results)

    def format_context(self, results: list[dict]) -> str:
        """
        将检索结果格式化为LLM友好的文本
        
        格式：
        ```
        ## 相关知识
        
        ### [商品知识] 产品名称
        内容...
        
        ### [营销知识] 活动名称
        内容...
        ```
        
        Args:
            results: 搜索结果列表
            
        Returns:
            格式化的文本
        """
        if not results:
            return ""

        context_parts = ["## 相关知识\n"]

        for i, result in enumerate(results, 1):
            doc_type = result.get("doc_type", "unknown")
            type_name = DOC_TYPE_NAMES.get(doc_type, doc_type)
            content = result.get("content", "")
            headings = result.get("headings", [])

            # 构建标题行
            if headings:
                heading_text = " > ".join(headings[-2:])  # 最近2级标题
                header = f"### [{type_name}] {heading_text}"
            else:
                header = f"### [{type_name}] 知识 {i}"

            # 添加内容（限制长度）
            max_content_len = 300
            if len(content) > max_content_len:
                content = content[:max_content_len] + "..."

            context_parts.append(f"{header}\n{content}")

        context_parts.append("")
        return "\n\n".join(context_parts)

    def add_knowledge(
        self,
        file_path: str | Path,
        doc_type: str,
        source_file: str = "",
    ) -> int:
        """
        便捷添加知识文档
        
        Args:
            file_path: 文档路径
            doc_type: 文档类型 (brand/products/marketing/operation_cases)
            source_file: 来源文件名（可选）
            
        Returns:
            添加的切片数量
        """
        file_path = Path(file_path)

        if not file_path.exists():
            logger.error(f"[Retriever] 文件不存在: {file_path}")
            return 0

        logger.info(f"[Retriever] 添加知识: {file_path.name} -> {doc_type}")

        try:
            # 加载文档
            doc = document_loader.load(file_path, file_name=source_file or file_path.name)

            # 切分文档
            chunks = document_splitter.split(
                doc.content,
                source_file=source_file or file_path.name,
                metadata={"doc_type": doc_type},
            )

            if not chunks:
                logger.warning("[Retriever] 文档切分结果为空")
                return 0

            # 添加到向量存储
            self._store.add_document(
                chunks=chunks,
                doc_type=doc_type,
                source_file=source_file or file_path.name,
            )

            logger.info(f"[Retriever] 知识添加成功: {len(chunks)}个切片")
            return len(chunks)

        except Exception as e:
            logger.error(f"[Retriever] 添加知识失败: {str(e)}")
            return 0

    def add_knowledge_from_bytes(
        self,
        file_content: bytes,
        file_name: str,
        doc_type: str,
    ) -> int:
        """
        从字节内容添加知识（用于上传场景）
        
        Args:
            file_content: 文件字节内容
            file_name: 文件名
            doc_type: 文档类型
            
        Returns:
            添加的切片数量
        """
        logger.info(f"[Retriever] 从字节添加知识: {file_name} -> {doc_type}")

        try:
            # 加载文档
            doc = document_loader.load_from_bytes(file_content, file_name)

            # 切分文档
            chunks = document_splitter.split(
                doc.content,
                source_file=file_name,
                metadata={"doc_type": doc_type},
            )

            if not chunks:
                return 0

            # 添加到向量存储
            self._store.add_document(
                chunks=chunks,
                doc_type=doc_type,
                source_file=file_name,
            )

            return len(chunks)

        except Exception as e:
            logger.error(f"[Retriever] 字节添加知识失败: {str(e)}")
            return 0

    def init_default_knowledge(self) -> int:
        """
        初始化默认知识库（加载示例文档）
        
        Returns:
            添加的切片总数
        """
        logger.info("[Retriever] 初始化默认知识库...")

        doc_dirs = {
            "brand": DOCUMENTS_DIR / "brand",
            "products": DOCUMENTS_DIR / "products",
            "marketing": DOCUMENTS_DIR / "marketing",
            "operation_cases": DOCUMENTS_DIR / "operation_cases",
        }

        total_chunks = 0
        for doc_type, doc_dir in doc_dirs.items():
            if not doc_dir.exists():
                continue

            docs = document_loader.batch_load(doc_dir)
            for doc in docs:
                chunks = document_splitter.split(
                    doc.content,
                    source_file=doc.file_name,
                    metadata={"doc_type": doc_type},
                )
                if chunks:
                    self._store.add_document(
                        chunks=chunks,
                        doc_type=doc_type,
                        source_file=doc.file_name,
                    )
                    total_chunks += len(chunks)

        logger.info(f"[Retriever] 默认知识库初始化完成: {total_chunks}个切片")
        return total_chunks

    def get_knowledge_stats(self) -> dict:
        """获取知识库统计信息"""
        store_stats = self._store.get_stats()
        db_stats = self._store._get_db_stats() if hasattr(self._store, '_get_db_stats') else {}

        return {
            "vector_store": store_stats,
            "database": db_stats,
        }

    def clear_knowledge(self):
        """清空所有知识"""
        self._store.clear()
        logger.info("[Retriever] 知识库已清空")


# 全局检索器实例
retriever = KnowledgeRetriever()
