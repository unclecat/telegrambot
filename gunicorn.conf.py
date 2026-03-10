# Gunicorn 配置文件
# 适用于宝塔 Python 项目管理器

import multiprocessing
import os

# 绑定地址
bind = "0.0.0.0:5000"

# 工作进程数
workers = multiprocessing.cpu_count() * 2 + 1
# 或者固定为2（对于小项目足够了）
# workers = 2

# 工作模式
worker_class = "sync"

# 超时时间（秒）
timeout = 120

# 保持连接时间（秒）
keepalive = 5

# 最大请求数（达到后重启worker，防止内存泄漏）
max_requests = 1000
max_requests_jitter = 50

# 日志配置
accesslog = "/www/wwwroot/tg-bot/logs/gunicorn-access.log"
errorlog = "/www/wwwroot/tg-bot/logs/gunicorn-error.log"
loglevel = "info"

# 进程名称
proc_name = "tg-bot-web"

# 守护进程（宝塔管理器会自己管理，这里设为False）
daemon = False

# 重载配置
reload = False

# 预加载应用
preload_app = True

# 用户和组（如果不是root运行需要修改）
# user = "www"
# group = "www"

# PID文件
pidfile = "/www/wwwroot/tg-bot/logs/gunicorn.pid"

# 工作目录
chdir = "/www/wwwroot/tg-bot"


def on_starting(server):
    """服务启动前执行"""
    # 创建日志目录
    log_dir = "/www/wwwroot/tg-bot/logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)


def on_reload(server):
    """配置重载时执行"""
    pass


def when_ready(server):
    """服务就绪时执行"""
    pass


def worker_int(worker):
    """Worker收到SIGINT或SIGQUIT时执行"""
    pass


def worker_abort(worker):
    """Worker收到SIGABRT时执行"""
    pass
