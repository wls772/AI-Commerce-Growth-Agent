#!/usr/bin/env python3
"""
AI Commerce Growth Agent - 一键启动脚本
=======================================
启动后端 FastAPI 服务 + 前端
- 生产模式：后端直接托管前端 dist 静态文件（单进程）
- 开发模式：后端 + Vite Dev Server 热更新（双进程）
- 自动检查并释放端口占用
- 支持 --port 指定后端端口
- 支持 --frontend-dev 启用前端热更新
- 自动打开浏览器
- 彩色控制台输出
"""
import os
import sys
import time
import socket
import signal
import subprocess
import argparse
import webbrowser
from pathlib import Path

# ==================== 配置 ====================
PROJECT_ROOT = Path(__file__).parent.resolve()
FRONTEND_DIR = PROJECT_ROOT / "frontend"
FRONTEND_DIST = FRONTEND_DIR / "dist"
DEFAULT_PORT = 8000
FRONTEND_DEV_PORT = 5173
PID_FILE = PROJECT_ROOT / ".server.pid"
FRONTEND_PID_FILE = PROJECT_ROOT / ".frontend.pid"
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "server.log"
FRONTEND_LOG_FILE = LOG_DIR / "frontend.log"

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
    
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'

def print_banner():
    """打印启动横幅"""
    print(f"""
{Colors.CYAN}{Colors.BOLD}╔══════════════════════════════════════════════════════════╗
║                                                          ║
║          🚀 AI Commerce Growth Agent 启动器              ║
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

def print_step(step: int, total: int, message: str):
    """打印步骤信息"""
    print(f"\n{Colors.MAGENTA}{Colors.BOLD}📦 步骤 {step}/{total}: {message}{Colors.RESET}")

# ==================== 端口管理 ====================
def check_port_available(port: int) -> list[int]:
    """检查端口是否可用，返回占用的PID列表"""
    occupied_pids = []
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
                            occupied_pids.append(pid)
                    except Exception:
                        pass
    except Exception:
        pass
    return occupied_pids

def free_port(port: int) -> bool:
    """释放端口占用"""
    pids = check_port_available(port)
    if not pids:
        return True

    print_warning(f"端口 {port} 被占用: PID {pids}")
    for pid in pids:
        try:
            result = subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True, timeout=10
            )
            if result.returncode == 0:
                print(f"    已终止 PID {pid}")
            else:
                err = result.stderr.decode(errors="ignore").strip()
                print_error(f"    终止 PID {pid} 失败: {err or '未知错误'}")
        except Exception as e:
            print_error(f"    终止 PID {pid} 异常: {e}")

    time.sleep(2)
    remaining = check_port_available(port)
    if remaining:
        print_error(f"端口 {port} 仍被占用: PID {remaining}")
        print_info("可能需要以管理员权限运行，或手动结束这些进程")
        return False
    print_success(f"端口 {port} 已释放")
    return True

# ==================== 进程管理 ====================
def is_process_running(pid_file: Path) -> bool:
    """检查进程是否在运行"""
    if not pid_file.exists():
        return False
    try:
        pid = int(pid_file.read_text().strip())
        result = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}"],
            capture_output=True, text=True, timeout=5
        )
        return str(pid) in result.stdout
    except Exception:
        return False

# ==================== 前端构建 ====================
def ensure_frontend_built() -> bool:
    """确保前端已构建，如果未构建则自动构建"""
    if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
        print_success("前端已构建")
        return True

    if not FRONTEND_DIR.exists():
        print_error("前端目录不存在，无法自动构建")
        return False

    has_node_modules = (FRONTEND_DIR / "node_modules").exists()
    if not has_node_modules:
        print_info("首次运行，正在安装前端依赖...")
        result = subprocess.run(
            ["npm", "install"],
            cwd=FRONTEND_DIR,
            capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            print_error(f"npm install 失败: {result.stderr[-200:]}")
            return False
        print_success("前端依赖安装完成")

    print_info("正在构建前端...")
    result = subprocess.run(
        ["npm", "run", "build"],
        cwd=FRONTEND_DIR,
        capture_output=True, text=True, timeout=120
    )
    if result.returncode != 0:
        print_error(f"前端构建失败: {result.stderr[-300:]}")
        return False
    print_success("前端构建完成")
    return True

# ==================== 前端开发服务器 ====================
def start_frontend_dev() -> tuple:
    """启动前端 Vite 开发服务器，返回 (进程, 端口)"""
    if not FRONTEND_DIR.exists():
        print_error("前端目录不存在")
        return None, 0

    has_node_modules = (FRONTEND_DIR / "node_modules").exists()
    if not has_node_modules:
        print_info("首次运行，正在安装前端依赖...")
        result = subprocess.run(
            ["npm", "install"],
            cwd=FRONTEND_DIR,
            capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            print_error(f"npm install 失败: {result.stderr[-200:]}")
            return None, 0
        print_success("前端依赖安装完成")

    port = FRONTEND_DEV_PORT
    if not free_port(port):
        print_warning(f"前端端口 {port} 无法释放，尝试其他端口...")
        for alt_port in [5174, 5175, 5176]:
            if free_port(alt_port):
                port = alt_port
                break
        else:
            print_error("所有前端端口均不可用")
            return None, 0

    print_info(f"启动前端开发服务器 (Vite) - 端口: {port}")

    # 打开日志文件（注意：不能使用 with，因为 Popen 需要保持文件句柄）
    log_fh = open(FRONTEND_LOG_FILE, "a", encoding="utf-8")
    log_fh.write(f"\n{'='*50}\n")
    log_fh.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Starting frontend on port {port}\n")
    log_fh.write(f"{'='*50}\n")
    log_fh.flush()

    process = subprocess.Popen(
        ["npm", "run", "dev", "--", "--port", str(port), "--host"],
        cwd=FRONTEND_DIR,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
    )

    FRONTEND_PID_FILE.write_text(str(process.pid))

    # 等待 Vite 就绪
    print_info("等待前端就绪...")
    for i in range(30):
        time.sleep(1)

        if process.poll() is not None:
            print_error(f"前端启动失败 (退出码: {process.returncode})")
            FRONTEND_PID_FILE.unlink(missing_ok=True)
            return None, 0

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.5)
            result = sock.connect_ex(("127.0.0.1", port))
            sock.close()
            if result == 0:
                # 额外验证 HTTP
                import urllib.request
                try:
                    resp = urllib.request.urlopen(f"http://127.0.0.1:{port}", timeout=2)
                    if resp.status == 200:
                        print_success(f"前端已启动 (PID: {process.pid})")
                        print_info(f"前端地址: http://localhost:{port}")
                        return process, port
                except Exception:
                    pass
        except Exception:
            pass

        if i % 5 == 0:
            print(f"    等待中... ({i+1}s)")

    if process.poll() is None:
        print_warning(f"前端可能未就绪，但进程仍在运行 (PID: {process.pid})")
        return process, port

    FRONTEND_PID_FILE.unlink(missing_ok=True)
    return None, 0

# ==================== 后端服务 ====================
def start_backend(port: int = DEFAULT_PORT, dev: bool = False) -> tuple:
    """启动后端服务，返回 (进程, 实际端口)"""
    python_exe = sys.executable
    os.chdir(PROJECT_ROOT)

    attempted_port = port
    max_retries = 3

    for attempt in range(max_retries):
        if attempt > 0:
            attempted_port = port + attempt
            print_warning(f"端口 {port} 不可用，尝试端口 {attempted_port}...")

        if not free_port(attempted_port):
            if attempt < max_retries - 1:
                continue
            else:
                print_error(f"所有端口 ({port}-{attempted_port}) 均不可用")
                print_info("请重启系统或手动结束占用进程")
                return None, 0

        cmd = [
            python_exe, "-m", "uvicorn",
            "app.main:app",
            "--host", "0.0.0.0",
            "--port", str(attempted_port),
        ]
        if dev:
            cmd.append("--reload")

        mode_text = "开发模式（自动reload）" if dev else "生产模式"
        print_info(f"启动 AI Commerce Growth Agent 后端 [{mode_text}]")
        print_info(f"端口: {attempted_port}")
        print_info(f"命令: {' '.join(cmd)}")

        # 确保日志目录存在
        LOG_DIR.mkdir(parents=True, exist_ok=True)

        # 打开日志文件（注意：不能使用 with，因为 Popen 需要保持文件句柄）
        log_fh = open(LOG_FILE, "a", encoding="utf-8")
        log_fh.write(f"\n{'='*50}\n")
        log_fh.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Starting backend on port {attempted_port}\n")
        log_fh.write(f"{'='*50}\n")
        log_fh.flush()

        process = subprocess.Popen(
            cmd,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            cwd=PROJECT_ROOT,
        )

        PID_FILE.write_text(str(process.pid))

        # 等待后端就绪
        print_info("等待后端就绪...")
        for i in range(25):
            time.sleep(1)

            if process.poll() is not None:
                exit_code = process.returncode
                print_error(f"后端启动失败 (退出码: {exit_code})")

                # 读取错误日志
                time.sleep(0.5)
                try:
                    with open(LOG_FILE, "r", encoding="utf-8", errors="ignore") as log_fh:
                        lines = log_fh.readlines()
                    error_lines = [l.strip() for l in lines[-15:] if l.strip()]
                    if error_lines:
                        print_error(f"错误详情: {error_lines[-1][:200]}")
                except Exception:
                    pass

                PID_FILE.unlink(missing_ok=True)
                return None, 0

            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(0.5)
                sock.connect_ex(("127.0.0.1", attempted_port))
                sock.close()

                import urllib.request
                try:
                    resp = urllib.request.urlopen(
                        f"http://127.0.0.1:{attempted_port}/health",
                        timeout=2
                    )
                    if resp.status == 200:
                        print_success(f"后端已启动 (PID: {process.pid})")
                        return process, attempted_port
                except Exception:
                    pass
            except Exception:
                pass

            if i % 5 == 0:
                print(f"    等待中... ({i+1}s)")

        if process.poll() is None:
            print_warning(f"后端可能未就绪，但进程仍在运行 (PID: {process.pid})")
            print_info(f"请检查日志: {LOG_FILE}")
            return process, attempted_port

    return None, 0

# ==================== 主启动函数 ====================
def start_server(
    port: int = DEFAULT_PORT,
    dev: bool = False,
    no_browser: bool = False,
    frontend_dev: bool = False,
    force: bool = False,
):
    """启动完整服务栈"""
    print_banner()

    if force:
        print_step(0, 4, "强制停止现有进程")
        subprocess.run(
            [sys.executable, str(Path(__file__).parent / "stop.py"), "--all", "--force"],
            capture_output=True, timeout=15
        )
        time.sleep(2)

    # 检查后端是否已在运行
    backend_running = is_process_running(PID_FILE)
    if backend_running:
        print_warning("后端已在运行中")
        print_info(f"访问地址: http://localhost:{port}")
        if not no_browser:
            webbrowser.open(f"http://localhost:{port}")
        return True

    frontend_proc = None
    frontend_port = 0

    # 步骤 1: 确保前端已构建
    print_step(1, 4, "检查前端状态")
    if not frontend_dev:
        if not ensure_frontend_built():
            print_warning("前端未构建，后端将仅提供 API")
            print_info("可运行: cd frontend && npm run build")
            print_info("或使用 --frontend-dev 启用前端热更新")

    # 步骤 2: 启动后端
    print_step(2, 4, "启动后端服务")
    backend_proc, backend_port = start_backend(port=port, dev=dev)
    if backend_proc is None:
        print_error("后端启动失败！")
        return False

    # 步骤 3: 开发模式 - 启动前端 Vite dev server
    if frontend_dev:
        print_step(3, 4, "启动前端开发服务器")
        frontend_proc, frontend_port = start_frontend_dev()
    else:
        print_step(3, 4, "跳过前端开发服务器（生产模式使用构建产物）")

    # 步骤 4: 打印总结
    print_step(4, 4, "完成")
    print(f"""
{Colors.GREEN}{Colors.BOLD}╔══════════════════════════════════════════════════════════╗
║                                                          ║
║                  🎉 服务启动成功！                        ║
║                                                          ║
╠══════════════════════════════════════════════════════════╣
║  后端 API:   http://localhost:{backend_port:<5}                    ║
║  健康检查:  http://localhost:{backend_port}/health              ║
║  API 文档:  http://localhost:{backend_port}/docs               ║
║                                                          ║""")

    if frontend_dev and frontend_port:
        print(f"""║  前端页面:  http://localhost:{frontend_port:<5}  (Vite 热更新)    ║
║  API 代理:  Vite -> http://localhost:{backend_port}             ║
║                                                          ║""")
    else:
        print(f"""║  前端页面:  http://localhost:{backend_port}  (内嵌 dist)         ║
║                                                          ║""")

    print(f"""║  默认账号:                                              ║
║    admin / admin123        (管理员)                     ║
║    operator / operator123  (运营)                       ║
║    analyst / analyst123     (分析师)                     ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
{Colors.RESET}""")

    # 自动打开浏览器
    if not no_browser:
        print_info("正在打开浏览器...")
        open_port = frontend_port if (frontend_dev and frontend_port) else backend_port
        webbrowser.open(f"http://localhost:{open_port}")

    return True

# ==================== 命令行入口 ====================
def main():
    parser = argparse.ArgumentParser(
        description="启动 AI Commerce Growth Agent 服务栈（后端+前端）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python start.py                          # 启动服务（生产模式）
  python start.py --dev                    # 后端开发模式（自动reload）
  python start.py --frontend-dev           # 前端开发模式（Vite热更新）
  python start.py --port 9000              # 使用自定义端口
  python start.py --force                  # 强制释放端口后重启
  python start.py --no-browser             # 不自动打开浏览器
        """
    )
    parser.add_argument(
        "--port", "-p", type=int, default=DEFAULT_PORT,
        help=f"后端端口 (默认: {DEFAULT_PORT})"
    )
    parser.add_argument(
        "--dev", "-d", action="store_true",
        help="后端开发模式（启用自动reload）"
    )
    parser.add_argument(
        "--frontend-dev", "-fdev", action="store_true",
        help="前端开发模式（Vite热更新，需Node.js）"
    )
    parser.add_argument(
        "--no-browser", action="store_true",
        help="不自动打开浏览器"
    )
    parser.add_argument(
        "--force", "-f", action="store_true",
        help="强制释放所有端口后重启"
    )
    args = parser.parse_args()

    start_server(
        port=args.port,
        dev=args.dev,
        no_browser=args.no_browser,
        frontend_dev=args.frontend_dev,
        force=args.force,
    )


if __name__ == "__main__":
    main()
