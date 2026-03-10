#!/bin/bash

echo "========================================"
echo "  服务状态检查"
echo "========================================"
echo ""

# 检查Web服务
WEB_PID=$(pgrep -f "gunicorn.*web:app")
if [ -n "$WEB_PID" ]; then
    echo "✅ Web管理后台: 运行中 (PID: $WEB_PID)"
else
    echo "❌ Web管理后台: 未运行"
fi

# 检查机器人
BOT_PID=$(pgrep -f "python.*bot.py")
if [ -n "$BOT_PID" ]; then
    echo "✅ Telegram机器人: 运行中 (PID: $BOT_PID)"
else
    echo "❌ Telegram机器人: 未运行"
fi

echo ""
echo "端口占用情况:"
ss -tlnp | grep -E ":5000|:8443" || echo "  无相关端口监听"

echo ""
echo "磁盘使用情况:"
df -h /www/wwwroot/tg-bot 2>/dev/null || df -h .

echo ""
echo "最近日志:"
if [ -f "/www/wwwroot/tg-bot/logs/gunicorn-error.log" ]; then
    echo "--- Web错误日志 ---"
    tail -n 5 /www/wwwroot/tg-bot/logs/gunicorn-error.log
fi

if [ -f "/www/wwwroot/tg-bot/data/bot.log" ]; then
    echo "--- 机器人日志 ---"
    tail -n 5 /www/wwwroot/tg-bot/data/bot.log
fi
