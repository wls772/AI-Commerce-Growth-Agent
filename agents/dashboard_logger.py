"""
Dashboard Logger - Agent 执行日志记录工具

为所有 Agent 提供统一的日志记录接口，将执行结果持久化到 Dashboard 数据库。
集成方式：在 Agent 节点执行完成后调用 log_agent_execution()。

用法：
    from agents.dashboard_logger import log_agent_execution

    log_agent_execution(
        agent_name="sales_agent",
        task="销售数据分析",
        status="success",
        duration_ms=1500,
        input_summary="分析销售数据",
        output_summary="GMV增长15%",
        result_data={"gmv": 100000},
    )
"""

import time
from functools import wraps
from typing import Any, Callable, Optional

from app.logger import logger
from database.dashboard_models import DashboardDatabase

_dashboard_db = DashboardDatabase()


def log_agent_execution(
    agent_name: str,
    task: str = "",
    status: str = "success",
    duration_ms: int = 0,
    input_summary: str = "",
    output_summary: str = "",
    result_data: Optional[dict] = None,
    error_message: str = "",
) -> str:
    """
    记录 Agent 执行日志

    Args:
        agent_name: Agent 名称
        task: 执行的任务描述
        status: 状态 (success/failed/running)
        duration_ms: 执行耗时（毫秒）
        input_summary: 输入摘要
        output_summary: 输出摘要
        result_data: 结果数据（字典）
        error_message: 错误信息

    Returns:
        日志 ID
    """
    try:
        log_id = _dashboard_db.add_execution_log(
            agent_name=agent_name,
            task=task,
            status=status,
            duration_ms=duration_ms,
            input_summary=input_summary,
            output_summary=output_summary,
            result_data=result_data,
            error_message=error_message,
        )
        logger.debug(f"[DashboardLogger] {agent_name} 日志已记录: {log_id}")
        return log_id
    except Exception as e:
        logger.warning(f"[DashboardLogger] 记录日志失败: {e}")
        return ""


def log_agent_decorator(agent_name: str, task: str = ""):
    """
    Agent 执行装饰器 - 自动记录执行日志

    用法：
        @log_agent_decorator("sales_agent", "销售分析")
        def sales_agent_node(state):
            ...

    Args:
        agent_name: Agent 名称
        task: 任务描述
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            input_summary = str(args[0])[:200] if args else ""

            try:
                result = func(*args, **kwargs)
                duration_ms = int((time.time() - start_time) * 1000)

                output_summary = ""
                if isinstance(result, dict):
                    output_summary = str({k: str(v)[:100] for k, v in result.items()})[:200]

                log_agent_execution(
                    agent_name=agent_name,
                    task=task or func.__name__,
                    status="success",
                    duration_ms=duration_ms,
                    input_summary=input_summary,
                    output_summary=output_summary,
                    result_data=result if isinstance(result, dict) else None,
                )

                return result

            except Exception as e:
                duration_ms = int((time.time() - start_time) * 1000)
                log_agent_execution(
                    agent_name=agent_name,
                    task=task or func.__name__,
                    status="failed",
                    duration_ms=duration_ms,
                    input_summary=input_summary,
                    error_message=str(e),
                )
                raise

        return wrapper
    return decorator


def get_agent_logs(
    agent_name: str = "",
    status: str = "",
    hours: int = 24,
    limit: int = 50,
) -> list[dict]:
    """
    获取 Agent 执行日志

    Args:
        agent_name: Agent 名称过滤
        status: 状态过滤
        hours: 查询时间范围（小时）
        limit: 返回条数

    Returns:
        日志列表
    """
    return _dashboard_db.get_execution_logs(
        agent_name=agent_name,
        status=status,
        limit=limit,
        hours=hours,
    )


def get_agent_stats(hours: int = 24) -> dict:
    """
    获取 Agent 执行统计

    Args:
        hours: 查询时间范围（小时）

    Returns:
        统计数据
    """
    return _dashboard_db.get_execution_stats(hours=hours)
