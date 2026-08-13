"""
Embedding Service - 文本向量化服务
将文本转换为向量表示，用于语义搜索和相似度匹配

特性：
1. 懒加载单例 - 避免导入时加载模型
2. 多级降级 - sentence-transformers -> OpenAI API -> mock
3. 支持HuggingFace镜像 - 国内环境可用
4. 批量处理 - 支持文本列表批量向量化
"""

import os
from typing import Optional

import numpy as np
from app.logger import logger


class EmbeddingService:
    """
    文本向量化服务
    
    多级降级策略：
    1. sentence-transformers 本地模型（首选）
    2. OpenAI兼容API（deepseek等）
    3. Mock模式（最终降级）
    
    用法：
    ```python
    service = EmbeddingService()
    service.ensure_loaded()
    
    vector = service.embed_text("你好世界")
    vectors = service.embed_texts(["文本1", "文本2"])
    ```
    """

    def __init__(
        self,
        model_name: Optional[str] = None,
        hf_endpoint: Optional[str] = None,
    ):
        """
        初始化Embedding服务
        
        Args:
            model_name: 本地模型名称
            hf_endpoint: HuggingFace镜像地址
        """
        self._model_name = model_name or os.getenv(
            "EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5"
        )
        self._hf_endpoint = hf_endpoint or os.getenv(
            "HF_ENDPOINT", "https://hf-mirror.com"
        )
        self._model = None
        self._is_loaded = False
        self._is_mock = False
        self._vector_size = 384
        self._backend = None  # "sentence_transformers" | "openai" | "mock"

    def ensure_loaded(self):
        """
        确保模型已加载（懒加载）
        
        加载顺序：本地模型 -> API fallback -> mock
        """
        if self._is_loaded:
            return

        # 尝试1: sentence-transformers 本地模型
        if self._try_load_local():
            return

        # 尝试2: OpenAI兼容API
        if self._try_load_openai():
            return

        # 最终降级: mock模式
        self._init_mock()

    def _try_load_local(self) -> bool:
        """尝试加载本地sentence-transformers模型"""
        logger.info(f"[EmbeddingService] 尝试加载本地模型: {self._model_name}")

        try:
            if self._hf_endpoint:
                os.environ["HF_ENDPOINT"] = self._hf_endpoint

            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._model_name, device="cpu")
            test_embedding = self._model.encode(["测试"], show_progress_bar=False)
            self._vector_size = len(test_embedding[0])

            self._is_loaded = True
            self._is_mock = False
            self._backend = "sentence_transformers"

            logger.info(
                f"[EmbeddingService] 本地模型加载成功: "
                f"向量维度={self._vector_size}"
            )
            return True

        except Exception as e:
            logger.warning(f"[EmbeddingService] 本地模型加载失败: {str(e)}")
            self._model = None
            return False

    def _try_load_openai(self) -> bool:
        """尝试使用OpenAI兼容API作为fallback"""
        api_key = os.getenv("LLM_API_KEY")
        base_url = os.getenv("LLM_BASE_URL")

        if not api_key or not base_url:
            logger.info("[EmbeddingService] API配置不存在，跳过OpenAI fallback")
            return False

        logger.info("[EmbeddingService] 尝试OpenAI兼容API fallback")

        try:
            from app.config import settings
            import httpx

            # 测试连接
            test_text = "测试"
            async def test_embedding():
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.post(
                        f"{base_url}/embeddings",
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": "text-embedding-3-small",
                            "input": test_text,
                        },
                    )
                    return resp.json()

            import asyncio
            result = asyncio.run(test_embedding())

            if "data" in result and len(result["data"]) > 0:
                self._vector_size = len(result["data"][0]["embedding"])
                self._is_loaded = True
                self._is_mock = False
                self._backend = "openai"
                logger.info(
                    f"[EmbeddingService] OpenAI API加载成功: "
                    f"向量维度={self._vector_size}"
                )
                return True

        except Exception as e:
            logger.warning(f"[EmbeddingService] OpenAI API fallback失败: {str(e)}")

        return False

    def _init_mock(self):
        """初始化mock模式（模型加载失败时的降级方案）"""
        self._is_mock = True
        self._is_loaded = True
        self._vector_size = 384
        logger.warning("[EmbeddingService] 运行在mock模式，向量为随机生成")

    def embed_text(self, text: str) -> list[float]:
        """
        单文本向量化
        
        Args:
            text: 输入文本
            
        Returns:
            向量表示 (list[float])
        """
        self.ensure_loaded()

        if not text or not text.strip():
            return [0.0] * self._vector_size

        try:
            if self._is_mock:
                return self._mock_embed(text)
            elif self._backend == "openai":
                return self._embed_via_openai([text])[0]
            else:
                embedding = self._model.encode(
                    [text],
                    show_progress_bar=False,
                    normalize_embeddings=True,
                )
                return embedding[0].tolist()

        except Exception as e:
            logger.error(f"[EmbeddingService] 向量化失败: {str(e)}")
            return [0.0] * self._vector_size

    def embed_texts(
        self,
        texts: list[str],
        batch_size: int = 32,
    ) -> list[list[float]]:
        """
        批量文本向量化
        
        Args:
            texts: 文本列表
            batch_size: 批量大小
            
        Returns:
            向量列表 (list[list[float]])
        """
        self.ensure_loaded()

        if not texts:
            return []

        valid_texts = [t for t in texts if t and t.strip()]
        if not valid_texts:
            return [[0.0] * self._vector_size for _ in texts]

        try:
            if self._is_mock:
                return [self._mock_embed(text) for text in texts]
            elif self._backend == "openai":
                all_embeddings = self._embed_via_openai(valid_texts, batch_size)
            else:
                all_embeddings = []
                for i in range(0, len(valid_texts), batch_size):
                    batch = valid_texts[i:i + batch_size]
                    batch_embeddings = self._model.encode(
                        batch, show_progress_bar=False, normalize_embeddings=True
                    )
                    all_embeddings.extend(batch_embeddings.tolist())

            # 补齐空文本的向量
            result = []
            valid_idx = 0
            for text in texts:
                if text and text.strip():
                    result.append(all_embeddings[valid_idx])
                    valid_idx += 1
                else:
                    result.append([0.0] * self._vector_size)
            return result

        except Exception as e:
            logger.error(f"[EmbeddingService] 批量向量化失败: {str(e)}")
            return [[0.0] * self._vector_size for _ in texts]

    def _embed_via_openai(
        self,
        texts: list[str],
        batch_size: int = 32,
    ) -> list[list[float]]:
        """通过OpenAI兼容API进行向量化"""
        import httpx
        import asyncio

        api_key = os.getenv("LLM_API_KEY")
        base_url = os.getenv("LLM_BASE_URL")

        async def call_api_batch(batch: list[str]) -> list[list[float]]:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    f"{base_url}/embeddings",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={"model": "text-embedding-3-small", "input": batch},
                )
                result = resp.json()
                if "data" in result:
                    # 按index排序
                    data = sorted(result["data"], key=lambda x: x["index"])
                    return [d["embedding"] for d in data]
                return [[0.0] * self._vector_size for _ in batch]

        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = asyncio.run(call_api_batch(batch))
            all_embeddings.extend(batch_embeddings)

        return all_embeddings

    def compute_similarity(
        self,
        embedding1: list[float],
        embedding2: list[float],
    ) -> float:
        """
        计算两个向量的余弦相似度
        
        Args:
            embedding1: 向量1
            embedding2: 向量2
            
        Returns:
            相似度 (0-1之间)
        """
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)

        # 余弦相似度
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = np.dot(vec1, vec2) / (norm1 * norm2)
        return float(similarity)

    def compute_batch_similarity(
        self,
        query_embedding: list[float],
        candidate_embeddings: list[list[float]],
    ) -> list[float]:
        """
        计算查询向量与多个候选向量的相似度
        
        Args:
            query_embedding: 查询向量
            candidate_embeddings: 候选向量列表
            
        Returns:
            相似度列表
        """
        query = np.array(query_embedding)
        candidates = np.array(candidate_embeddings)

        # 归一化
        query_norm = np.linalg.norm(query)
        if query_norm > 0:
            query = query / query_norm

        similarities = []
        for i, candidate in enumerate(candidates):
            cand_norm = np.linalg.norm(candidate)
            if cand_norm > 0:
                cand = candidate / cand_norm
                sim = np.dot(query, cand)
            else:
                sim = 0.0
            similarities.append(float(sim))

        return similarities

    def _mock_embed(self, text: str) -> list[float]:
        """
        Mock向量化（用于模型加载失败时的降级）
        
        基于文本hash生成确定性向量
        """
        # 基于文本hash生成伪随机但确定的向量
        import hashlib
        hash_bytes = hashlib.md5(text.encode()).digest()

        # 扩展到目标维度
        vector = []
        for i in range(self._vector_size):
            idx = i % len(hash_bytes)
            val = (hash_bytes[idx] / 255.0) * 2 - 1  # 归一化到[-1, 1]
            vector.append(val)

        # 归一化
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = [v / norm for v in vector]

        return vector

    @property
    def is_loaded(self) -> bool:
        """模型是否已加载"""
        return self._is_loaded

    @property
    def is_mock(self) -> bool:
        """是否运行在mock模式"""
        return self._is_mock

    @property
    def vector_size(self) -> int:
        """向量维度"""
        return self._vector_size

    def get_stats(self) -> dict:
        """获取服务状态信息"""
        return {
            "model_name": self._model_name,
            "is_loaded": self._is_loaded,
            "is_mock": self._is_mock,
            "vector_size": self._vector_size,
        }


# 全局服务实例（懒加载）
embedding_service = EmbeddingService()
