#!/bin/bash

# 停止脚本

echo "正在停止服务..."

# 停止Python进程
pkill -f "python.*bot.py" 2>/dev/null
pkill -f "gunicorn.*web:app" 2>/dev/null

# 停止supervisor管理的进程（如果使用）
if command -v supervisorctl &> /dev/null; then
    supervisorctl stop tg-bot 2>/dev/null
    supervisorctl stop tg-bot-web 2>/dev/null
fi

echo "✅ 服务已停止"
