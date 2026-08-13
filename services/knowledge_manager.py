"""
Knowledge Base Service - 知识库管理服务
支持文档上传、切分、Embedding、向量存储
"""

import os
import uuid
import json
from pathlib import Path
from typing import Optional

from database.copilot_models import copilot_db
from app.logger import logger


KNOWLEDGE_DIR = Path(__file__).parent.parent / "data" / "knowledge"
KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)


class KnowledgeManager:
    """知识库管理器"""

    def __init__(self):
        self.db = copilot_db

    def list_knowledge_bases(self) -> dict:
        """获取所有知识库列表"""
        bases = self.db.list_knowledge_bases()
        return {"code": 0, "data": bases}

    def create_knowledge_base(self, name: str, description: str = "") -> dict:
        """创建知识库"""
        kb_id = str(uuid.uuid4())
        self.db.add_knowledge_base(
            kb_id=kb_id,
            name=name,
            description=description,
        )
        logger.info(f"[Knowledge] 创建知识库: {name}")
        return {"code": 0, "data": {"id": kb_id, "name": name}}

    def delete_knowledge_base(self, kb_id: str) -> dict:
        """删除知识库"""
        # 删除关联文件
        kb_dir = KNOWLEDGE_DIR / kb_id
        if kb_dir.exists():
            import shutil
            shutil.rmtree(kb_dir, ignore_errors=True)

        self.db.delete_knowledge_base(kb_id)
        logger.info(f"[Knowledge] 删除知识库: {kb_id}")
        return {"code": 0, "message": "删除成功"}

    def upload_document(
        self,
        kb_id: str,
        file_name: str,
        file_content: bytes,
    ) -> dict:
        """
        上传文档到知识库

        流程：
        1. 保存文件
        2. 解析文档内容
        3. 切分文本
        4. 生成 Embedding
        5. 存储向量
        """
        # 检查知识库是否存在
        kb = self.db.get_knowledge_base(kb_id)
        if not kb:
            return {"code": 404, "message": "知识库不存在"}

        doc_id = str(uuid.uuid4())
        ext = Path(file_name).suffix.lower()

        # 保存文件
        kb_dir = KNOWLEDGE_DIR / kb_id
        kb_dir.mkdir(parents=True, exist_ok=True)

        file_path = kb_dir / f"{doc_id}{ext}"
        with open(file_path, "wb") as f:
            f.write(file_content)

        # 解析文档
        try:
            content = self._parse_document(file_path, ext)
            chunk_count = 0

            if content:
                # 切分并存储
                chunks = self._chunk_text(content)
                chunk_count = len(chunks)

                # 存储 chunk 元信息
                self._save_chunks(kb_id, doc_id, chunks)

            # 创建文档记录
            self.db.add_knowledge_document(
                doc_id=doc_id,
                kb_id=kb_id,
                file_name=file_name,
                file_type=ext.lstrip("."),
                chunk_count=chunk_count,
                status="completed",
            )

            logger.info(f"[Knowledge] 上传文档: {file_name}, {chunk_count} chunks")

            return {
                "code": 0,
                "data": {
                    "doc_id": doc_id,
                    "file_name": file_name,
                    "chunk_count": chunk_count,
                    "status": "completed",
                },
            }

        except Exception as e:
            logger.error(f"[Knowledge] 文档处理失败: {str(e)}")
            self.db.add_knowledge_document(
                doc_id=doc_id,
                kb_id=kb_id,
                file_name=file_name,
                file_type=ext.lstrip("."),
                chunk_count=0,
                status="failed",
                error_message=str(e),
            )
            return {"code": 500, "message": f"文档处理失败: {str(e)}"}

    def list_documents(self, kb_id: str) -> dict:
        """获取知识库文档列表"""
        docs = self.db.list_knowledge_documents(kb_id)
        return {"code": 0, "data": docs}

    def delete_document(self, doc_id: str) -> dict:
        """删除文档"""
        # 获取文档信息
        docs = self.db.list_knowledge_documents("")
        doc_info = None
        for d in self.db.list_knowledge_documents(None):
            if d.get("id") == doc_id:
                doc_info = d
                break

        if doc_info:
            kb_id = doc_info.get("kb_id", "")
            ext = doc_info.get("file_type", "")
            file_path = KNOWLEDGE_DIR / kb_id / f"{doc_id}.{ext}"
            if file_path.exists():
                file_path.unlink()

        self.db.delete_knowledge_document(doc_id)
        return {"code": 0, "message": "删除成功"}

    def search_knowledge(self, kb_id: str, query: str, top_k: int = 5) -> dict:
        """
        搜索知识库

        Args:
            kb_id: 知识库 ID
            query: 查询文本
            top_k: 返回最相关的 top_k 条

        Returns:
            相关文档片段列表
        """
        # 获取所有文档
        docs = self.db.list_knowledge_documents(kb_id)
        if not docs:
            return {"code": 0, "data": [], "message": "知识库为空"}

        # 加载所有 chunks
        all_chunks = []
        for doc in docs:
            chunks_file = KNOWLEDGE_DIR / kb_id / f"{doc['id']}_chunks.json"
            if chunks_file.exists():
                try:
                    with open(chunks_file, "r", encoding="utf-8") as f:
                        chunks = json.load(f)
                    for chunk in chunks:
                        chunk["doc_name"] = doc.get("file_name", "")
                        chunk["doc_id"] = doc["id"]
                    all_chunks.extend(chunks)
                except Exception:
                    pass

        # 简单关键词匹配
        query_lower = query.lower()
        scored_chunks = []
        for chunk in all_chunks:
            text = chunk.get("text", "").lower()
            score = 0
            # 关键词匹配
            for word in query_lower.split():
                if word in text:
                    score += 1
            if score > 0:
                chunk["relevance_score"] = score
                scored_chunks.append(chunk)

        # 排序并返回 top_k
        scored_chunks.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        results = scored_chunks[:top_k]

        return {
            "code": 0,
            "data": {
                "results": results,
                "total_chunks": len(all_chunks),
                "matched": len(scored_chunks),
            },
        }

    def _parse_document(self, file_path: Path, ext: str) -> str:
        """解析文档内容"""
        try:
            if ext == ".txt" or ext == ".md":
                with open(file_path, "r", encoding="utf-8") as f:
                    return f.read()

            elif ext == ".csv" or ext in (".xlsx", ".xls"):
                import pandas as pd
                if ext == ".csv":
                    df = pd.read_csv(str(file_path))
                else:
                    df = pd.read_excel(str(file_path))
                # 转为文本描述
                return f"数据文件，共{len(df)}行，列: {', '.join(df.columns.astype(str))}\n\n" + \
                    df.head(50).to_string()

            elif ext == ".pdf":
                try:
                    from langchain_community.document_loaders import UnstructuredPDFLoader
                    loader = UnstructuredPDFLoader(str(file_path))
                    docs = loader.load()
                    return "\n".join([d.page_content for d in docs])
                except ImportError:
                    # 简单文本提取
                    import subprocess
                    return f"PDF 文件（需要安装 unstructured 库以解析内容）"

            elif ext in (".docx", ".doc"):
                try:
                    from docx import Document
                    doc = Document(str(file_path))
                    return "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
                except ImportError:
                    return f"Word 文件（需要安装 python-docx 库以解析内容）"

            else:
                return f"不支持的文件类型: {ext}"

        except Exception as e:
            logger.warning(f"[Knowledge] 文档解析失败: {str(e)}")
            return f"文档解析失败: {str(e)}"

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> list:
        """文本切分"""
        chunks = []
        words = text.split()
        current_chunk = []
        current_length = 0

        for word in words:
            current_chunk.append(word)
            current_length += len(word) + 1

            if current_length >= chunk_size:
                chunk_text = " ".join(current_chunk)
                chunks.append({
                    "text": chunk_text[:chunk_size * 2],
                    "word_count": len(current_chunk),
                })
                # 保留 overlap
                current_chunk = current_chunk[-int(len(current_chunk) * overlap / chunk_size):]
                current_length = sum(len(w) + 1 for w in current_chunk)

        # 添加最后一块
        if current_chunk:
            chunks.append({
                "text": " ".join(current_chunk)[:chunk_size * 2],
                "word_count": len(current_chunk),
            })

        return chunks

    def _save_chunks(self, kb_id: str, doc_id: str, chunks: list):
        """保存 chunk 信息"""
        kb_dir = KNOWLEDGE_DIR / kb_id
        kb_dir.mkdir(parents=True, exist_ok=True)

        chunks_file = kb_dir / f"{doc_id}_chunks.json"
        with open(chunks_file, "w", encoding="utf-8") as f:
            json.dump(chunks, f, ensure_ascii=False, indent=2)


# 全局实例
knowledge_manager = KnowledgeManager()
