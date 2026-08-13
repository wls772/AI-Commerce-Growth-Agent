"""
Document Splitter - 文档切分器
将长文档按语义切分为适合Embedding的小块

切分策略：
1. 按段落切分（优先）
2. 按字符数切分（兜底）
3. 保留标题层级关系
"""

import re
from typing import Optional

from pydantic import BaseModel

from knowledge.config import SPLITTER_CONFIG
from app.logger import logger


class DocumentChunk(BaseModel):
    """文档切片"""
    chunk_id: str          # 切片ID
    content: str           # 切片内容
    chunk_index: int       # 切片序号
    char_count: int        # 字符数
    metadata: dict = {}    # 元数据（标题层级等）


class DocumentSplitter:
    """
    文档切分器
    
    策略：
    1. 先按段落切分
    2. 长段落按字符数二次切分
    3. 保留上下文重叠
    4. 记录标题层级信息
    """

    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None,
    ):
        """
        初始化切分器
        
        Args:
            chunk_size: 每个切片的目标字符数
            chunk_overlap: 相邻切片的重叠字符数
        """
        self.chunk_size = chunk_size or SPLITTER_CONFIG["chunk_size"]
        self.chunk_overlap = chunk_overlap or SPLITTER_CONFIG["chunk_overlap"]
        self.min_chunk_size = SPLITTER_CONFIG["min_chunk_size"]

    def split(
        self,
        text: str,
        source_file: str = "",
        metadata: Optional[dict] = None,
    ) -> list[DocumentChunk]:
        """
        切分文档
        
        Args:
            text: 待切分的文本
            source_file: 来源文件名
            metadata: 额外元数据
            
        Returns:
            切片列表
        """
        if not text or not text.strip():
            return []

        logger.info(
            f"[Splitter] 开始切分: {len(text)}字符, "
            f"chunk_size={self.chunk_size}, overlap={self.chunk_overlap}"
        )

        # 第一步：按段落切分
        paragraphs = self._split_paragraphs(text)

        # 第二步：合并段落为合适大小的切片
        chunks = self._merge_to_chunks(
            paragraphs, source_file, metadata
        )

        logger.info(f"[Splitter] 切分完成: {len(chunks)}个切片")
        return chunks

    def _split_paragraphs(self, text: str) -> list[dict]:
        """
        按段落切分，保留标题信息
        
        Returns:
            段落列表，每个段落包含 content 和 metadata
        """
        raw_paragraphs = re.split(r"\n\s*\n", text)
        paragraphs = []
        current_heading = ""
        current_heading_level = 0

        for para in raw_paragraphs:
            para = para.strip()
            if not para:
                continue

            # 检查是否为标题
            heading_match = re.match(r"^(#{1,3})\s+(.+)$", para)
            if heading_match:
                current_heading_level = len(heading_match.group(1))
                current_heading = heading_match.group(2).strip()
                # 标题本身作为独立段落
                paragraphs.append({
                    "content": f"[{current_heading}]\n",
                    "is_heading": True,
                    "heading": current_heading,
                    "heading_level": current_heading_level,
                })
                continue

            # 普通段落，关联最近的标题
            # 如果段落过长，进一步切分
            if len(para) > self.chunk_size * 2:
                sub_paras = self._split_long_paragraph(para)
                for sub_para in sub_paras:
                    paragraphs.append({
                        "content": sub_para,
                        "is_heading": False,
                        "heading": current_heading,
                        "heading_level": current_heading_level,
                    })
            else:
                paragraphs.append({
                    "content": para,
                    "is_heading": False,
                    "heading": current_heading,
                    "heading_level": current_heading_level,
                })

        return paragraphs

    def _split_long_paragraph(self, text: str) -> list[str]:
        """
        切分长段落
        
        按句子切分，保持语义完整
        """
        # 按句子分割
        sentences = re.split(r"(?<=[。！？.!?])\s*", text)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return [text]

        # 合并句子到合适大小
        chunks = []
        current_chunk = ""

        for sentence in sentences:
            if len(current_chunk) + len(sentence) > self.chunk_size * 2 and current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = sentence
            else:
                current_chunk = f"{current_chunk} {sentence}".strip()

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

    def _merge_to_chunks(
        self,
        paragraphs: list[dict],
        source_file: str,
        metadata: Optional[dict] = None,
    ) -> list[DocumentChunk]:
        """
        合并段落为固定大小的切片
        
        策略：
        1. 尽量将相关段落（同一标题下）合并
        2. 超过chunk_size时创建新切片
        3. 保留chunk_overlap的重叠内容
        """
        chunks = []
        current_content = ""
        current_metadata = {
            "source_file": source_file,
            "headings": [],
        }

        if metadata:
            current_metadata.update(metadata)

        chunk_index = 0

        for para in paragraphs:
            para_content = para["content"]
            para_heading = para.get("heading", "")

            # 更新标题信息
            if para_heading and para_heading not in current_metadata["headings"]:
                current_metadata["headings"].append(para_heading)

            # 检查是否需要创建新切片
            current_len = len(current_content)
            para_len = len(para_content)

            if current_len + para_len > self.chunk_size and current_content:
                # 创建当前切片
                chunk = self._create_chunk(
                    current_content, chunk_index, current_metadata
                )
                chunks.append(chunk)
                chunk_index += 1

                # 开始新切片，包含重叠内容
                overlap_start = max(0, len(current_content) - self.chunk_overlap)
                current_content = current_content[overlap_start:]
                current_metadata = {
                    "source_file": source_file,
                    "headings": list(current_metadata["headings"][-3:]),  # 保留最近3个标题
                }
                if metadata:
                    current_metadata.update(metadata)

            # 追加段落
            current_content = f"{current_content}\n{para_content}".strip()

        # 添加最后一个切片
        if current_content:
            chunk = self._create_chunk(
                current_content, chunk_index, current_metadata
            )
            chunks.append(chunk)

        return chunks

    def _create_chunk(
        self,
        content: str,
        index: int,
        metadata: dict,
    ) -> DocumentChunk:
        """创建切片对象"""
        # 生成唯一ID
        import hashlib
        content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
        chunk_id = f"chunk_{index}_{content_hash}"

        return DocumentChunk(
            chunk_id=chunk_id,
            content=content.strip(),
            chunk_index=index,
            char_count=len(content),
            metadata=metadata,
        )

    def merge_chunks(self, chunks: list[DocumentChunk]) -> str:
        """
        合并切片为完整文本（用于显示或调试）
        """
        return "\n\n".join(chunk.content for chunk in chunks)

    def get_stats(self, chunks: list[DocumentChunk]) -> dict:
        """
        获取切分统计信息
        """
        if not chunks:
            return {
                "total_chunks": 0,
                "avg_chunk_size": 0,
                "min_chunk_size": 0,
                "max_chunk_size": 0,
            }

        sizes = [chunk.char_count for chunk in chunks]

        return {
            "total_chunks": len(chunks),
            "avg_chunk_size": sum(sizes) / len(sizes),
            "min_chunk_size": min(sizes),
            "max_chunk_size": max(sizes),
        }


# 全局切分器实例
document_splitter = DocumentSplitter()
