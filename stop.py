#!/usr/bin/env python3
"""
AI Commerce Growth Agent - 一键停止脚本
=======================================
停止正在运行的服务栈（后端 + 前端）
- 优先通过 PID 文件停止
- 支持 --port 通过端口号查找并停止
- 支持 --all 停止所有相关进程
- 自动清理前端 Vite 进程
- 优雅的进程终止和状态反馈
"""
import os
import sys
import time
import signal
import subprocess
import argparse
from pathlib import Path

# ==================== 配置 ====================
PROJECT_ROOT = Path(__file__).parent.resolve()
DEFAULT_PORT = 8000
PID_FILE = PROJECT_ROOT / ".server.pid"
FRONTEND_PID_FILE = PROJECT_ROOT / ".frontend.pid"

# ==================== 彩色输出 ====================
class Colors:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'

def print_banner():
    """打印停止横幅"""
    print(f"""
{Colors.YELLOW}{Colors.BOLD}╔══════════════════════════════════════════════════════════╗
║                                                          ║
║          🛑 AI Commerce Growth Agent 停止器              ║
║                                                          ║
║               企业级电商增长智能体平台                    ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
{Colors.RESET}""")

def print_status(icon: str, message: str, color: str = Colors.WHITE):
    """打印状态信息"""
    print(f"  {color}{icon} {message}{Colors.RESET}")

def print_success(message: str):
    """打印成功信息"""
    print_status("✅", message, Colors.GREEN)

def print_warning(message: str):
    """打印警告信息"""
    print_status("⚠️", message, Colors.YELLOW)

def print_error(message: str):
    """打印错误信息"""
    print_status("❌", message, Colors.RED)

def print_info(message: str):
    """打印信息"""
    print_status("ℹ️", message, Colors.BLUE)

# ==================== 进程操作 ====================
def get_pid_from_file(pid_file: Path) -> int | None:
    """从PID文件读取进程ID"""
    if not pid_file.exists():
        return None
    try:
        return int(pid_file.read_text().strip())
    except (ValueError, OSError):
        return None

def is_process_running(pid: int) -> bool:
    """检查进程是否在运行"""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}"],
            capture_output=True, text=True, timeout=5
        )
        return str(pid) in result.stdout
    except Exception:
        return False

def get_pids_by_port(port: int) -> list[int]:
    """获取占用指定端口的所有进程ID"""
    pids = []
    try:
        result = subprocess.run(
            ["netstat", "-ano", "-p", "tcp"],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.splitlines():
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                if parts:
                    pid = int(parts[-1])
                    try:
                        proc_check = subprocess.run(
                            ["tasklist", "/FI", f"PID eq {pid}"],
                            capture_output=True, text=True, timeout=3
                        )
                        if str(pid) in proc_check.stdout:
                            if pid not in pids:
                                pids.append(pid)
                    except Exception:
                        pass
    except Exception:
        pass
    return pids

def get_all_uvicorn_pids() -> list[int]:
    """获取所有uvicorn相关的Python进程"""
    pids = []
    try:
        result = subprocess.run(
            ["wmic", "process", "where",
             "name='python.exe' and commandline like '%uvicorn%'",
             "get", "processid"],
            capture_output=True, text=True, timeout=5
        )
        for line in result.stdout.splitlines():
            line = line.strip()
            if line.isdigit():
                pids.append(int(line))
    except Exception:
        pass
    return pids

def get_all_node_dev_pids() -> list[int]:
    """获取所有 Vite/Node 开发服务器进程"""
    pids = []
    try:
        result = subprocess.run(
            ["wmic", "process", "where",
             "name='node.exe'",
             "get", "processid,commandline"],
            capture_output=True, text=True, timeout=5
        )
        lines = result.stdout.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line.isdigit():
                pid = int(line)
                if i + 1 < len(lines):
                    cmdline = lines[i + 1].strip().lower()
                    if "vite" in cmdline or "node_modules" in cmdline or "--port" in cmdline:
                        if pid not in pids:
                            pids.append(pid)
            i += 1
    except Exception:
        pass

    # 补充：通过 netstat 检查常见前端端口
    for port in [5173, 5174, 5175]:
        port_pids = get_pids_by_port(port)
        for pid in port_pids:
            if pid not in pids:
                pids.append(pid)

    return pids

def stop_process(pid: int, force: bool = False) -> bool:
    """停止指定进程（尝试多种方式）"""
    try:
        # 优先尝试优雅终止
        if not force:
            result = subprocess.run(
                ["taskkill", "/PID", str(pid)],
                capture_output=True, timeout=5
            )
            if result.returncode == 0:
                time.sleep(1)
                if not is_process_running(pid):
                    return True

        # 强制终止
        result = subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            capture_output=True, timeout=10
        )
        if result.returncode == 0:
            time.sleep(0.5)
            return not is_process_running(pid)

        # 备选方案
        result3 = subprocess.run(
            ["wmic", "process", "where", f"ProcessId={pid}", "call", "terminate"],
            capture_output=True, text=True, timeout=10
        )
        if str(pid) in result3.stdout:
            time.sleep(0.5)
            return not is_process_running(pid)

        return not is_process_running(pid)
    except Exception:
        return False

# ==================== 停止服务 ====================
def stop_backend(force: bool = False) -> bool:
    """停止后端服务"""
    stopped_any = False
    
    pid = get_pid_from_file(PID_FILE)
    if pid is None:
        pids = get_pids_by_port(DEFAULT_PORT)
        if not pids:
            print_info("后端未在运行")
            return False
        print_info(f"端口 {DEFAULT_PORT} 被占用: {pids}")
    else:
        if not is_process_running(pid):
            print_info(f"后端进程 {pid} 已不在运行")
            PID_FILE.unlink(missing_ok=True)
            return False
        pids = [pid]
        print_info(f"从PID文件读取后端: {pid}")

    for p in pids:
        print(f"  正在停止进程 {p}...")
        if stop_process(p, force):
            print_success(f"已停止进程 {p}")
            stopped_any = True
        else:
            print_error(f"停止进程 {p} 失败")
            if force:
                PID_FILE.unlink(missing_ok=True)

    if stopped_any:
        PID_FILE.unlink(missing_ok=True)
        print_success("后端服务已停止")
    
    return stopped_any

def stop_frontend(force: bool = False) -> bool:
    """停止前端开发服务器"""
    stopped_any = False
    
    pid = get_pid_from_file(FRONTEND_PID_FILE)

    if pid is None:
        pids = get_all_node_dev_pids()
        if not pids:
            print_info("前端开发服务器未在运行")
            return False
        print_info(f"找到前端开发进程: {pids}")
    else:
        if not is_process_running(pid):
            print_info(f"前端进程 {pid} 已不在运行")
            FRONTEND_PID_FILE.unlink(missing_ok=True)
            return False
        pids = [pid]
        print_info(f"从PID文件读取前端: {pid}")

    for p in pids:
        print(f"  正在停止进程 {p}...")
        if stop_process(p, force):
            print_success(f"已停止进程 {p}")
            stopped_any = True
        else:
            print_error(f"停止进程 {p} 失败")
            if force:
                FRONTEND_PID_FILE.unlink(missing_ok=True)

    if stopped_any:
        FRONTEND_PID_FILE.unlink(missing_ok=True)
        print_success("前端服务已停止")
    
    return stopped_any

def stop_all(force: bool = False) -> bool:
    """停止所有服务（后端+前端）"""
    print_info("正在停止所有服务...")
    
    stopped_any = False

    # 停止后端
    print(f"\n{Colors.BOLD}后端服务:{Colors.RESET}")
    backend_ok = stop_backend(force)
    if backend_ok:
        stopped_any = True

    # 停止前端
    print(f"\n{Colors.BOLD}前端服务:{Colors.RESET}")
    frontend_ok = stop_frontend(force)
    if frontend_ok:
        stopped_any = True

    # 兜底：查找所有残留的 uvicorn 和 node 进程
    time.sleep(1)
    remaining_uvicorn = get_all_uvicorn_pids()
    if remaining_uvicorn:
        print(f"\n{Colors.BOLD}清理残留进程:{Colors.RESET}")
        print_warning(f"发现残留 uvicorn 进程: {remaining_uvicorn}")
        for pid in remaining_uvicorn:
            print(f"  正在清理进程 {pid}...")
            if stop_process(pid, force):
                print_success(f"已清理进程 {pid}")
            stopped_any = True

    remaining_node = get_all_node_dev_pids()
    if remaining_node and pid is None:  # 只在没有PID文件时清理
        print_warning(f"发现残留 node 进程: {remaining_node}")
        for pid in remaining_node:
            print(f"  正在清理进程 {pid}...")
            if stop_process(pid, force):
                print_success(f"已清理进程 {pid}")
            stopped_any = True

    if not stopped_any:
        print_info("没有找到正在运行的服务")

    # 清理所有 PID 文件
    PID_FILE.unlink(missing_ok=True)
    FRONTEND_PID_FILE.unlink(missing_ok=True)

    return True

def stop_by_port(port: int, force: bool = False) -> bool:
    """通过端口停止"""
    pids = get_pids_by_port(port)
    if not pids:
        print_info(f"端口 {port} 没有被占用")
        PID_FILE.unlink(missing_ok=True)
        FRONTEND_PID_FILE.unlink(missing_ok=True)
        return False

    print_info(f"端口 {port} 被以下进程占用: {pids}")
    success = True
    for pid in pids:
        print(f"  正在停止进程 {pid}...")
        if stop_process(pid, force):
            print_success(f"已停止进程 {pid}")
        else:
            print_error(f"停止进程 {pid} 失败")
            success = False

    PID_FILE.unlink(missing_ok=True)
    FRONTEND_PID_FILE.unlink(missing_ok=True)
    return success

# ==================== 命令行入口 ====================
def main():
    parser = argparse.ArgumentParser(
        description="停止 AI Commerce Growth Agent 服务栈（后端+前端）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python stop.py                          # 停止后端 + 前端
  python stop.py --all                    # 停止所有服务（后端+前端+残留进程）
  python stop.py --port 8000              # 通过端口停止
  python stop.py --backend-only           # 仅停止后端
  python stop.py --frontend-only          # 仅停止前端
  python stop.py --force                  # 强制终止进程
        """
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--port", "-p", type=int, default=None,
        help="通过端口号停止 (默认: 读取PID文件)"
    )
    group.add_argument(
        "--all", "-a", action="store_true",
        help="停止所有服务（后端+前端+残留进程）"
    )
    parser.add_argument(
        "--backend-only", action="store_true",
        help="仅停止后端"
    )
    parser.add_argument(
        "--frontend-only", action="store_true",
        help="仅停止前端"
    )
    parser.add_argument(
        "--force", "-f", action="store_true",
        help="强制终止进程"
    )
    args = parser.parse_args()

    print_banner()

    if args.backend_only:
        stop_backend(force=args.force)
    elif args.frontend_only:
        stop_frontend(force=args.force)
    elif args.all:
        stop_all(force=args.force)
    elif args.port:
        stop_by_port(args.port, force=args.force)
    else:
        # 默认：停止后端 + 前端
        print(f"{Colors.BOLD}停止后端服务:{Colors.RESET}")
        stop_backend(force=args.force)
        print()
        print(f"{Colors.BOLD}停止前端服务:{Colors.RESET}")
        stop_frontend(force=args.force)
    
    print(f"\n{Colors.GREEN}{Colors.BOLD}═══════════════════════════════════════{Colors.RESET}")
    print(f"{Colors.GREEN}{Colors.BOLD}  所有操作已完成{Colors.RESET}")
    print(f"{Colors.GREEN}{Colors.BOLD}═══════════════════════════════════════{Colors.RESET}\n")


if __name__ == "__main__":
    main()
