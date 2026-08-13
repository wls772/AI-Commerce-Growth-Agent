"""
知识库配置模块
定义文档类型、目录路径等常量
"""

from pathlib import Path


# 知识库根目录
KNOWLEDGE_ROOT = Path(__file__).parent

# 文档存储目录
DOCUMENTS_DIR = KNOWLEDGE_ROOT / "documents"

# 向量数据库存储目录
VECTOR_DB_DIR = KNOWLEDGE_ROOT / "vector_db"

# SQLite数据库路径
DB_PATH = KNOWLEDGE_ROOT / "knowledge.db"


# ==================== 文档类型定义 ====================

class DocumentType:
    """文档类型常量"""
    BRAND = "brand"
    PRODUCTS = "products"
    MARKETING = "marketing"
    OPERATION_CASES = "operation_cases"
    ADVERTISING = "advertising"


# 文档类型元数据
DOCUMENT_TYPES = {
    DocumentType.BRAND: {
        "name": "品牌知识",
        "description": "品牌定位、调性、目标用户等信息",
        "directory": "brand",
        "keywords": ["品牌", "定位", "调性", "目标用户", "价值观", "使命"],
    },
    DocumentType.PRODUCTS: {
        "name": "商品知识",
        "description": "商品卖点、价格、规格、适用人群",
        "directory": "products",
        "keywords": ["商品", "产品", "卖点", "规格", "价格", "功能", "特性"],
    },
    DocumentType.MARKETING: {
        "name": "营销知识",
        "description": "历史活动、优惠策略、渠道策略",
        "directory": "marketing",
        "keywords": ["营销", "活动", "促销", "优惠", "渠道", "达人", "推广"],
    },
    DocumentType.OPERATION_CASES: {
        "name": "运营案例",
        "description": "历史运营成功案例、经验总结",
        "directory": "operation_cases",
        "keywords": ["案例", "经验", "运营", "成功", "增长", "复盘", "方法论"],
    },
    DocumentType.ADVERTISING: {
        "name": "广告优化",
        "description": "广告投放策略、优化经验、行业基准、历史案例",
        "directory": "advertising",
        "keywords": ["广告", "投放", "ROI", "CTR", "CVR", "CPC", "CPA", "出价", "预算", "素材", "创意", "定向", "人群", "效果", "优化", "诊断"],
    },
}

# 支持的文件格式
SUPPORTED_FORMATS = {
    ".txt": "text",
    ".md": "markdown",
    ".pdf": "pdf",
    ".docx": "docx",
}

# Embedding配置
EMBEDDING_CONFIG = {
    "model_name": "BAAI/bge-small-zh-v1.5",
    "vector_size": 384,
    "normalize_embeddings": True,
}

# 文档切分配置
SPLITTER_CONFIG = {
    "chunk_size": 500,
    "chunk_overlap": 50,
    "min_chunk_size": 100,
}

# 检索配置
RETRIEVER_CONFIG = {
    "top_k": 5,
    "similarity_threshold": 0.3,
}


def get_document_dir(doc_type: str) -> Path:
    """获取文档类型对应的目录"""
    if doc_type in DOCUMENT_TYPES:
        return DOCUMENTS_DIR / DOCUMENT_TYPES[doc_type]["directory"]
    return DOCUMENTS_DIR


def get_document_type_by_keyword(query: str) -> str | None:
    """根据查询关键词推断文档类型"""
    for doc_type, config in DOCUMENT_TYPES.items():
        for keyword in config["keywords"]:
            if keyword in query:
                return doc_type
    return None
