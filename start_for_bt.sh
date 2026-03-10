#!/bin/bash

# ========================================
# 宝塔面板专用启动脚本
# ========================================

# 设置工作目录
WORK_DIR="/www/wwwroot/tg-bot"
LOG_DIR="$WORK_DIR/logs"
DATA_DIR="$WORK_DIR/data"

# 创建必要的目录
mkdir -p "$LOG_DIR" "$DATA_DIR"

# 检查是否在虚拟环境中
if [ -z "$VIRTUAL_ENV" ]; then
    # 尝试激活虚拟环境
    if [ -f "$WORK_DIR/venv/bin/activate" ]; then
        source "$WORK_DIR/venv/bin/activate"
        echo "✅ 已激活虚拟环境"
    else
        echo "⚠️ 虚拟环境不存在，尝试使用系统Python"
    fi
fi

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到Python3"
    exit 1
fi

echo "========================================"
echo "  Telegram群标签机器人 - 宝塔版"
echo "========================================"
echo ""
echo "工作目录: $WORK_DIR"
echo "Python版本: $(python3 --version)"
echo ""

# 启动模式
MODE=${1:-all}

case $MODE in
    web)
        echo "🚀 仅启动Web管理后台..."
        echo "访问地址: http://$(hostname -I | awk '{print $1}'):5000"
        echo ""
        exec gunicorn -c "$WORK_DIR/gunicorn.conf.py" web:app
        ;;
    
    bot)
        echo "🤖 仅启动Telegram机器人..."
        echo ""
        exec python3 "$WORK_DIR/bot.py"
        ;;
    
    all|*)
        echo "🚀 启动Web管理后台（后台运行）..."
        nohup gunicorn -c "$WORK_DIR/gunicorn.conf.py" web:app > "$LOG_DIR/web.log" 2>&1 &
        WEB_PID=$!
        echo "Web PID: $WEB_PID"
        
        # 等待Web启动
        sleep 3
        
        echo "🤖 启动Telegram机器人..."
        echo ""
        echo "✅ 服务启动完成！"
        echo ""
        echo "📱 Web管理后台: http://$(hostname -I | awk '{print $1}'):5000"
        echo "📝 日志文件: $LOG_DIR"
        echo ""
        
        # 启动机器人（前台运行，方便查看日志）
        exec python3 "$WORK_DIR/bot.py"
        ;;
esac
