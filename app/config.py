"""
应用配置模块 - config.py
统一管理所有配置项，支持从 .env 文件加载
支持通过环境变量覆盖默认值（包括运行时设置）
"""

import os
from pathlib import Path
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# 加载.env文件
load_dotenv()


class Settings(BaseModel):
    """应用配置类 - 企业级配置"""

    # ==================== 服务配置 ====================
    app_name: str = os.getenv("APP_NAME", "AI Commerce Growth Agent")
    app_version: str = "1.0.0"
    debug: bool = os.getenv("DEBUG", "true").lower() in ("true", "1", "yes")
    host: str = "0.0.0.0"
    port: int = 8000
    app_env: str = os.getenv("APP_ENV", "development")

    # ==================== JWT 配置 ====================
    jwt_secret: str = os.getenv("JWT_SECRET", "ai-commerce-agent-secret-key-2026")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_hours: int = 24
    jwt_refresh_token_expire_days: int = 7

    # ==================== LLM配置 ====================
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
    llm_api_key: str = os.getenv("LLM_API_KEY", "your-api-key-here")
    llm_model: str = os.getenv("LLM_MODEL", "deepseek-chat")
    llm_temperature: float = 0.3
    llm_max_tokens: int = 4096

    # ==================== 数据库配置 ====================
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./database/app.db")

    # ==================== Redis配置 ====================
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # ==================== 向量数据库配置 ====================
    vector_db_url: str = os.getenv("VECTOR_DB_URL", "http://localhost:6333")

    # ==================== 文件上传配置 ====================
    upload_dir: str = "./data"
    max_upload_size: int = 10485760  # 10MB
    allowed_extensions: str = ".xlsx,.xls"

    # ==================== 日志配置 ====================
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_file: str = "./logs/app.log"

    # ==================== 限流配置 ====================
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    rate_limit_per_hour: int = 1000
    enable_rate_limit: bool = os.getenv("ENABLE_RATE_LIMIT", "true").lower() in ("true", "1", "yes")

    # ==================== 企业级特性开关 ====================
    enable_llm_tracing: bool = True
    enable_audit_log: bool = True
    enable_cors: bool = True

    # ==================== CORS配置 ====================
    cors_origins: str = "*"


# 全局配置实例（会读取当前环境变量值）
settings = Settings()
