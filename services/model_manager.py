"""
Model Manager Service - 模型配置管理服务
支持多模型配置、切换、测试连接
"""

import json
import time
import uuid
from typing import Optional

from database.copilot_models import copilot_db
from app.logger import logger


# 支持的模型提供商
PROVIDERS = {
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "models": ["deepseek-v4-pro", "deepseek-v4-flash"],
    },
    "qwen": {
        "name": "阿里云百炼",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "models": ["qwen-max", "qwen-plus", "qwen-turbo"],
    },
    "zhipu": {
        "name": "智谱AI",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "models": ["glm-4", "glm-4-flash", "glm-3-turbo"],
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "models": ["gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"],
    },
    "anthropic": {
        "name": "Anthropic",
        "base_url": "https://api.anthropic.com/v1",
        "models": ["claude-3.5-sonnet", "claude-3-opus", "claude-3-haiku"],
    },
    "custom": {
        "name": "自定义",
        "base_url": "",
        "models": [],
    },
}


class ModelManager:
    """模型配置管理器"""

    def __init__(self):
        self.db = copilot_db
        self._cache = {}

    def list_providers(self) -> dict:
        """获取支持的模型提供商列表"""
        return {
            "code": 0,
            "data": [
                {
                    "provider": key,
                    "name": value["name"],
                    "default_base_url": value["base_url"],
                    "supported_models": value["models"],
                }
                for key, value in PROVIDERS.items()
            ],
        }

    def list_models(self) -> dict:
        """获取所有模型配置"""
        configs = self.db.list_model_configs()
        # 脱敏 API Key
        for config in configs:
            if config.get("api_key"):
                config["api_key"] = self._mask_api_key(config["api_key"])
        return {
            "code": 0,
            "data": configs,
        }

    def get_model(self, config_id: str) -> dict:
        """获取单个模型配置"""
        config = self.db.get_model_config(config_id)
        if not config:
            return {"code": 404, "message": "模型配置不存在"}
        if config.get("api_key"):
            config["api_key"] = self._mask_api_key(config["api_key"])
        return {"code": 0, "data": config}

    def create_model(
        self,
        name: str,
        provider: str,
        model_name: str,
        api_key: str = "",
        base_url: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> dict:
        """创建模型配置"""
        config_id = str(uuid.uuid4())

        # 设置默认 base_url
        if not base_url and provider in PROVIDERS:
            base_url = PROVIDERS[provider]["base_url"]

        self.db.add_model_config(
            config_id=config_id,
            name=name,
            provider=provider,
            model_name=model_name,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        logger.info(f"[ModelMgr] 创建模型: {name} ({provider}/{model_name})")
        return {"code": 0, "data": {"id": config_id, "name": name}}

    def update_model(
        self,
        config_id: str,
        name: str = None,
        provider: str = None,
        model_name: str = None,
        api_key: str = None,
        base_url: str = None,
        temperature: float = None,
        max_tokens: int = None,
    ) -> dict:
        """更新模型配置"""
        # 检查是否存在
        config = self.db.get_model_config(config_id)
        if not config:
            return {"code": 404, "message": "模型配置不存在"}

        existing_key = config.get("api_key", "")
        key_is_corrupted = "*" in existing_key
        logger.info(f"[ModelMgr] 更新 {config_id}: incoming_key={'<set>' if api_key else '<none>'}, existing_key={'<empty>' if not existing_key else '<corrupted>' if key_is_corrupted else '<valid>'}")

        if api_key is not None and api_key != "" and "*" not in api_key:
            logger.info(f"[ModelMgr] 使用新 key (len={len(api_key)})")
        elif key_is_corrupted:
            logger.info(f"[ModelMgr] 清空损坏的旧 key")
            api_key = ""
        else:
            logger.info(f"[ModelMgr] 保持原 key")
            api_key = existing_key

        if provider is not None and provider in PROVIDERS:
            provider_base_url = PROVIDERS[provider]["base_url"]
            if not base_url and provider_base_url:
                base_url = provider_base_url

        self.db.update_model_config(
            config_id,
            name=name,
            provider=provider,
            model_name=model_name,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        logger.info(f"[ModelMgr] 更新模型: {config_id}")
        return {"code": 0, "message": "更新成功"}

    def delete_model(self, config_id: str) -> dict:
        """删除模型配置"""
        self.db.delete_model_config(config_id)
        logger.info(f"[ModelMgr] 删除模型: {config_id}")
        return {"code": 0, "message": "删除成功"}

    def set_default(self, config_id: str) -> dict:
        """设置默认模型"""
        self.db.set_default_model(config_id)
        logger.info(f"[ModelMgr] 设置默认模型: {config_id}")
        return {"code": 0, "message": "设置成功"}

    def get_default(self) -> dict:
        """获取默认模型"""
        config = self.db.get_default_model()
        if config:
            if config.get("api_key"):
                config["api_key"] = self._mask_api_key(config["api_key"])
            return {"code": 0, "data": config}
        return {"code": 404, "message": "未配置默认模型"}

    def test_connection(self, config_id: str) -> dict:
        """测试模型连接"""
        config = self.db.get_model_config(config_id)
        if not config:
            return {"code": 404, "message": "模型配置不存在"}

        start_time = time.time()
        try:
            # 尝试连接测试
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                base_url=config.get("base_url", ""),
                api_key=config.get("api_key", ""),
                model=config.get("model_name", ""),
                temperature=0,
                max_tokens=10,
            )
            response = llm.invoke("ping")
            latency_ms = int((time.time() - start_time) * 1000)

            return {
                "code": 0,
                "data": {
                    "connected": True,
                    "latency_ms": latency_ms,
                    "model": config.get("model_name"),
                    "message": response.content if hasattr(response, 'content') else "连接成功",
                },
            }

        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            return {
                "code": 500,
                "data": {
                    "connected": False,
                    "latency_ms": latency_ms,
                    "error": str(e),
                },
            }

    def _mask_api_key(self, api_key: str) -> str:
        """脱敏 API Key"""
        if not api_key or len(api_key) < 8:
            return "***"
        return api_key[:4] + "****" + api_key[-4:]


# 全局实例
model_manager = ModelManager()
