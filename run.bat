@echo off
chcp 65001 >nul

:: Telegram群标签机器人启动脚本 (Windows)

echo ========================================
echo   Telegram群标签机器人
echo ========================================

:: 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python 未安装，请先安装Python3
    pause
    exit /b 1
)

:: 检查虚拟环境
if not exist "venv" (
    echo 📦 创建虚拟环境...
    python -m venv venv
)

:: 激活虚拟环境
call venv\Scripts\activate

:: 安装依赖
echo 📦 安装依赖...
pip install -q -r requirements.txt

:: 创建数据目录
if not exist "data" mkdir data

echo.
echo 🚀 启动服务...
echo.

:: 启动Web后台（新窗口）
echo 启动Web管理后台...
start "Web管理后台" python web.py

:: 等待Web服务启动
timeout /t 2 /nobreak >nul

:: 启动机器人
echo 启动Telegram机器人...
echo.
python bot.py
