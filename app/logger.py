"""
结构化日志模块 - logger.py

企业级日志特性：
1. JSON 格式结构化输出
2. 支持 request_id, user_id, tenant_id, agent_id 上下文
3. 支持 ELK/Loki 扩展
4. 日志分级：DEBUG/INFO/WARNING/ERROR/CRITICAL
"""

import logging
import sys
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.config import settings


class StructuredFormatter(logging.Formatter):
    """结构化日志格式化器 - JSON 输出"""

    def __init__(self, service_name: str = "ai-growth-agent"):
        self.service_name = service_name
        super().__init__()

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.utcfromtimestamp(record.created).isoformat() + "Z",
            "level": record.levelname,
            "service": self.service_name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
        }

        # 添加上下文信息
        extra_fields = {}
        if hasattr(record, "extra_fields"):
            extra_fields = record.extra_fields

        # 合并额外字段
        for key, value in extra_fields.items():
            if key not in log_entry:
                log_entry[key] = value

        # 处理异常
        if record.exc_info and record.exc_info[0] is not None:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry, ensure_ascii=False)


class ContextLogger:
    """带上下文的日志记录器 - 包装标准 Logger"""

    def __init__(self, logger: logging.Logger, **base_context):
        self._logger = logger
        self._context: dict = base_context

    def with_context(self, **kwargs) -> "ContextLogger":
        """创建带附加上下文的日志记录器"""
        new_logger = ContextLogger(self._logger, **self._context)
        new_logger._context.update(kwargs)
        return new_logger

    def _log(self, level: str, message: str, **kwargs):
        extra_fields = {**self._context, **kwargs}
        getattr(self._logger, level)(
            message,
            extra={"extra_fields": extra_fields} if extra_fields else {},
            stacklevel=2,
        )

    def info(self, message: str, **kwargs):
        self._log("info", message, **kwargs)

    def debug(self, message: str, **kwargs):
        self._log("debug", message, **kwargs)

    def warning(self, message: str, **kwargs):
        self._log("warning", message, **kwargs)

    def error(self, message: str, **kwargs):
        self._log("error", message, **kwargs)

    def critical(self, message: str, **kwargs):
        self._log("critical", message, **kwargs)


def setup_logger(name: str = "app") -> ContextLogger:
    """
    创建并配置日志记录器

    Args:
        name: 日志记录器名称

    Returns:
        配置好的 ContextLogger 实例
    """
    base_logger = logging.getLogger(name)
    base_logger.setLevel(getattr(logging, settings.log_level, logging.INFO))

    # 避免重复添加handler
    if not base_logger.handlers:
        # JSON 结构化输出（生产环境）
        if settings.app_env == "production":
            formatter = StructuredFormatter(service_name="ai-growth-agent")
        else:
            # 开发环境使用可读格式
            formatter = logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )

        # 控制台输出
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        console_handler.setLevel(logging.DEBUG)
        base_logger.addHandler(console_handler)

        # 文件输出
        try:
            log_dir = Path(settings.log_file).parent
            log_dir.mkdir(parents=True, exist_ok=True)

            file_handler = logging.FileHandler(
                settings.log_file, encoding="utf-8"
            )
            file_handler.setFormatter(formatter)
            file_handler.setLevel(getattr(logging, settings.log_level, logging.INFO))
            base_logger.addHandler(file_handler)
        except Exception as e:
            print(f"[Logger] 无法创建日志文件: {e}")

        # 防止日志向上传播
        base_logger.propagate = False

    return ContextLogger(base_logger)


def get_context_logger(request_id: str = "", user_id: str = "",
                       tenant_id: str = "", agent_id: str = "") -> ContextLogger:
    """
    获取带上下文的日志记录器

    Args:
        request_id: 请求ID
        user_id: 用户ID
        tenant_id: 租户ID
        agent_id: Agent ID

    Returns:
        ContextLogger 实例
    """
    ctx = {}
    if request_id:
        ctx["request_id"] = request_id
    if user_id:
        ctx["user_id"] = user_id
    if tenant_id:
        ctx["tenant_id"] = tenant_id
    if agent_id:
        ctx["agent_id"] = agent_id

    return logger.with_context(**ctx)


# 全局日志实例（ContextLogger）
logger = setup_logger()
