"""
MCP 工具模块
提供异步执行的统一工具函数
"""

import asyncio
from concurrent.futures import ThreadPoolExecutor


def run_async(coro_func, *args, **kwargs):
    """
    在任意上下文中运行异步函数
    
    支持：
    1. 无事件循环（脚本/测试）- 直接运行
    2. 有事件循环（FastAPI等）- 在线程中运行
    
    Args:
        coro_func: 异步函数
        *args, **kwargs: 传递给异步函数的参数
        
    Returns:
        异步函数的返回值
    """
    def run_in_thread():
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(coro_func(*args, **kwargs))
        finally:
            loop.close()
    
    try:
        asyncio.get_running_loop()
        # 已有事件循环（如 FastAPI），需要在线程中执行
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(run_in_thread)
            return future.result()
    except RuntimeError:
        # 没有事件循环，直接运行
        return run_in_thread()
