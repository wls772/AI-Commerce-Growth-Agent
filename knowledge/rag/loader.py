"""
Document Loader - 文档加载器
支持多种格式文档的解析和加载

功能：
1. 支持格式：txt, md, pdf, docx
2. 自动检测文件类型
3. 统一输出格式
4. 错误处理和降级
"""

import os
import re
from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from knowledge.config import SUPPORTED_FORMATS
from app.logger import logger


class LoadedDocument(BaseModel):
    """加载后的文档结构"""
    file_name: str
    file_path: str
    file_type: str          # text/markdown/pdf/docx
    content: str           # 提取的文本内容
    char_count: int        # 字符数
    line_count: int        # 行数
    metadata: dict = {}    # 元数据


class DocumentLoader:
    """
    文档加载器
    
    支持：
    - .txt 纯文本
    - .md Markdown文档
    - .pdf PDF文档
    - .docx Word文档
    
    用法：
    ```python
    loader = DocumentLoader()
    doc = loader.load("path/to/document.pdf")
    ```
    """

    def __init__(self):
        """初始化加载器"""
        self._register_parsers()

    def _register_parsers(self):
        """注册各格式的解析器"""
        self._parsers = {
            ".txt": self._parse_txt,
            ".md": self._parse_markdown,
            ".pdf": self._parse_pdf,
            ".docx": self._parse_docx,
        }

    def load(
        self,
        file_path: str | Path,
        file_name: Optional[str] = None,
    ) -> LoadedDocument:
        """
        加载文档
        
        Args:
            file_path: 文件路径
            file_name: 文件名（可选，用于显示）
            
        Returns:
            LoadedDocument 对象
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 不支持的文件格式
        """
        file_path = Path(file_path)

        # 检查文件存在
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        # 获取文件扩展名
        file_ext = file_path.suffix.lower()

        # 检查是否支持
        if file_ext not in self._parsers:
            raise ValueError(
                f"不支持的文件格式: {file_ext}，支持: {list(self._parsers.keys())}"
            )

        # 获取显示名称
        display_name = file_name or file_path.name

        logger.info(f"[DocumentLoader] 加载文档: {display_name} ({file_ext})")

        # 调用对应解析器
        try:
            parser = self._parsers[file_ext]
            content = parser(file_path)

            if not content or not content.strip():
                logger.warning(f"[DocumentLoader] 文档内容为空: {display_name}")
                content = ""

            # 构建结果
            doc = LoadedDocument(
                file_name=display_name,
                file_path=str(file_path),
                file_type=SUPPORTED_FORMATS.get(file_ext, "unknown"),
                content=content,
                char_count=len(content),
                line_count=len(content.splitlines()) if content else 0,
                metadata={
                    "file_size": file_path.stat().st_size,
                    "extension": file_ext,
                },
            )

            logger.info(
                f"[DocumentLoader] 文档加载成功: {doc.char_count}字符, {doc.line_count}行"
            )

            return doc

        except Exception as e:
            logger.error(f"[DocumentLoader] 文档加载失败: {str(e)}")
            raise

    def load_from_bytes(
        self,
        file_content: bytes,
        file_name: str,
    ) -> LoadedDocument:
        """
        从字节内容加载文档（用于上传场景）
        
        Args:
            file_content: 文件字节内容
            file_name: 文件名（用于判断格式）
            
        Returns:
            LoadedDocument 对象
        """
        file_ext = Path(file_name).suffix.lower()

        if file_ext not in self._parsers:
            raise ValueError(f"不支持的文件格式: {file_ext}")

        logger.info(f"[DocumentLoader] 从字节加载: {file_name}")

        try:
            # 保存到临时文件
            import tempfile
            with tempfile.NamedTemporaryFile(
                suffix=file_ext, delete=False
            ) as tmp_file:
                tmp_file.write(file_content)
                tmp_path = Path(tmp_file.name)

            # 解析
            content = self._parsers[file_ext](tmp_path)

            # 清理临时文件
            tmp_path.unlink()

            doc = LoadedDocument(
                file_name=file_name,
                file_path="",
                file_type=SUPPORTED_FORMATS.get(file_ext, "unknown"),
                content=content,
                char_count=len(content),
                line_count=len(content.splitlines()) if content else 0,
                metadata={
                    "file_size": len(file_content),
                    "extension": file_ext,
                },
            )

            return doc

        except Exception as e:
            logger.error(f"[DocumentLoader] 字节加载失败: {str(e)}")
            raise

    def batch_load(
        self,
        directory: str | Path,
        recursive: bool = False,
    ) -> list[LoadedDocument]:
        """
        批量加载目录中的文档
        
        Args:
            directory: 目录路径
            recursive: 是否递归子目录
            
        Returns:
            文档列表
        """
        directory = Path(directory)
        docs = []

        if not directory.is_dir():
            raise NotADirectoryError(f"不是目录: {directory}")

        # 收集文件
        pattern = "**/*" if recursive else "*"
        files = [
            f for f in directory.glob(pattern)
            if f.suffix.lower() in self._parsers
        ]

        logger.info(f"[DocumentLoader] 批量加载: 发现 {len(files)} 个文件")

        for file_path in files:
            try:
                doc = self.load(file_path)
                docs.append(doc)
            except Exception as e:
                logger.warning(f"[DocumentLoader] 跳过文件 {file_path}: {str(e)}")

        logger.info(f"[DocumentLoader] 批量加载完成: 成功 {len(docs)} 个")
        return docs

    # ==================== 解析器实现 ====================

    def _parse_txt(self, file_path: Path) -> str:
        """
        解析TXT文件
        
        特点：
        - 保留原始换行
        - 支持多种编码（UTF-8, GBK等）
        """
        logger.info("[DocumentLoader] 解析TXT文件")

        # 尝试多种编码
        encodings = ["utf-8", "gbk", "gb2312", "latin-1"]

        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    content = f.read()
                logger.info(f"[DocumentLoader] TXT解析成功 (编码: {encoding})")
                return content
            except UnicodeDecodeError:
                continue

        # 最后尝试二进制读取
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    def _parse_markdown(self, file_path: Path) -> str:
        """
        解析Markdown文件
        
        特点：
        - 保留标题层级（用#标记）
        - 转换列表为纯文本
        - 去除格式符号
        """
        logger.info("[DocumentLoader] 解析Markdown文件")

        with open(file_path, "r", encoding="utf-8") as f:
            raw_content = f.read()

        # 转换Markdown为纯文本
        content = self._markdown_to_text(raw_content)

        logger.info(f"[DocumentLoader] Markdown解析完成: {len(content)}字符")
        return content

    def _parse_pdf(self, file_path: Path) -> str:
        """
        解析PDF文件
        
        特点：
        - 逐页提取文本
        - 合并所有页面内容
        - 保留段落结构
        """
        logger.info("[DocumentLoader] 解析PDF文件")

        try:
            from pypdf import PdfReader

            reader = PdfReader(str(file_path))
            pages_content = []

            for page_num, page in enumerate(reader.pages):
                text = page.extract_text()
                if text:
                    # 清理多余空白
                    text = self._clean_text(text)
                    pages_content.append(f"[第{page_num + 1}页]\n{text}")

            content = "\n\n".join(pages_content)

            logger.info(
                f"[DocumentLoader] PDF解析完成: {len(reader.pages)}页, {len(content)}字符"
            )
            return content

        except ImportError:
            logger.error("[DocumentLoader] pypdf 未安装")
            raise ImportError("请安装 pypdf: pip install pypdf")

    def _parse_docx(self, file_path: Path) -> str:
        """
        解析Word文档
        
        特点：
        - 段落级提取
        - 保留标题结构
        - 支持表格
        """
        logger.info("[DocumentLoader] 解析DOCX文件")

        try:
            from docx import Document

            doc = Document(str(file_path))
            paragraphs = []

            # 提取段落
            for para in doc.paragraphs:
                text = para.text.strip()
                if text:
                    # 检查是否为标题
                    if para.style.name.startswith("Heading"):
                        paragraphs.append(f"## {text}")
                    else:
                        paragraphs.append(text)

            # 提取表格
            for table in doc.tables:
                table_rows = []
                for row in table.rows:
                    row_cells = [cell.text.strip() for cell in row.cells]
                    table_rows.append(" | ".join(row_cells))
                if table_rows:
                    paragraphs.append("\n".join(table_rows))

            content = "\n\n".join(paragraphs)

            logger.info(
                f"[DocumentLoader] DOCX解析完成: {len(doc.paragraphs)}段落, {len(content)}字符"
            )
            return content

        except ImportError:
            logger.error("[DocumentLoader] python-docx 未安装")
            raise ImportError("请安装 python-docx: pip install python-docx")

    # ==================== 文本处理工具 ====================

    def _markdown_to_text(self, markdown_content: str) -> str:
        """
        Markdown转纯文本
        
        转换规则：
        - 标题: # -> [标题]
        - 列表: -/* -> 保留文本
        - 链接: [text](url) -> text
        - 图片: ![alt](url) -> 忽略
        - 代码: ```code``` -> 保留代码
        """
        lines = markdown_content.split("\n")
        result_lines = []

        for line in lines:
            # 跳过空行
            if not line.strip():
                result_lines.append("")
                continue

            # 处理标题
            if line.startswith("#"):
                # 提取标题级别和文本
                match = re.match(r"^(#{1,6})\s+(.+)$", line)
                if match:
                    level = len(match.group(1))
                    title_text = match.group(2).strip()
                    prefix = "#" * min(level, 3)
                    result_lines.append(f"{prefix} {title_text}")
                    continue

            # 处理代码块（保持原样）
            if line.startswith("```"):
                result_lines.append(line)
                continue

            # 处理链接 [text](url) -> text
            line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)

            # 处理图片 ![alt](url) -> 空
            line = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", line)

            # 处理加粗/斜体 **text** -> text
            line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
            line = re.sub(r"\*([^*]+)\*", r"\1", line)

            # 处理列表项
            line = re.sub(r"^[\-\*]\s+", "• ", line)
            line = re.sub(r"^\d+\.\s+", "", line)

            # 处理行内代码 `code` -> code
            line = re.sub(r"`([^`]+)`", r"\1", line)

            result_lines.append(line)

        # 合并并清理
        content = "\n".join(result_lines)
        content = self._clean_text(content)

        return content

    def _clean_text(self, text: str) -> str:
        """清理文本格式"""
        # 合并多个空行为一个
        text = re.sub(r"\n{3,}", "\n\n", text)
        # 去除行首行尾空白
        lines = [line.strip() for line in text.splitlines()]
        # 重新合并
        text = "\n".join(lines)
        # 去除首尾空白
        text = text.strip()

        return text


# 全局加载器实例
document_loader = DocumentLoader()
