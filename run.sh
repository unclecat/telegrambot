#!/bin/bash

# Telegram群标签机器人启动脚本

echo "========================================"
echo "  Telegram群标签机器人"
echo "========================================"

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装，请先安装Python3"
    exit 1
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo "📦 安装依赖..."
pip install -q -r requirements.txt

# 创建数据目录
mkdir -p data

echo ""
echo "🚀 启动服务..."
echo ""

# 启动Web后台（后台运行）
echo "启动Web管理后台..."
python web.py &
WEB_PID=$!

# 等待Web服务启动
sleep 2

# 启动机器人
echo "启动Telegram机器人..."
echo ""
python bot.py &
BOT_PID=$!

echo ""
echo "========================================"
echo "✅ 服务已启动！"
echo "========================================"
echo ""
echo "📱 机器人: 在Telegram中与你的机器人对话"
echo "🌐 管理后台: http://localhost:5000"
echo ""
echo "使用说明:"
echo "  1. 在Telegram中发送 /admin 获取登录链接"
echo "  2. 点击链接并输入验证码登录管理后台"
echo "  3. 在管理后台添加预设标签和授权群"
echo ""
echo "按 Ctrl+C 停止服务"
echo ""

# 等待中断信号
trap "echo ''; echo '🛑 正在停止服务...'; kill $WEB_PID $BOT_PID 2>/dev/null; exit 0" INT
wait
