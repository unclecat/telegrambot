#!/bin/bash

# ========================================
# 宝塔面板一键安装脚本
# ========================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 项目配置
PROJECT_NAME="tg-bot"
PROJECT_DIR="/www/wwwroot/${PROJECT_NAME}"
PYTHON_VERSION="3.11"

# 打印信息
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否在宝塔环境
check_bt() {
    if [ ! -f "/etc/init.d/bt" ] && [ ! -f "/www/server/panel/BT-Panel" ]; then
        print_error "未检测到宝塔面板，此脚本仅适用于宝塔面板环境"
        exit 1
    fi
    print_info "检测到宝塔面板"
}

# 检查Python版本
check_python() {
    if command -v python3 &> /dev/null; then
        PY_VER=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
        print_info "检测到Python版本: $PY_VER"
        
        # 检查是否安装了Python项目管理器
        if [ ! -f "/www/server/panel/plugin/pythonmamager_main/pythonmamager_main.so" ] && \
           [ ! -d "/www/server/panel/plugin/pythonmamager" ]; then
            print_warn "未检测到Python项目管理器，请在宝塔软件商店安装"
            print_warn "安装地址: https://www.bt.cn/bbs/thread-45883-1-1.html"
        fi
    else
        print_error "未检测到Python3，请先安装"
        exit 1
    fi
}

# 创建项目目录
create_project_dir() {
    print_info "创建项目目录: $PROJECT_DIR"
    mkdir -p "$PROJECT_DIR"
    mkdir -p "$PROJECT_DIR/logs"
    mkdir -p "$PROJECT_DIR/data"
}

# 创建虚拟环境
create_venv() {
    print_info "创建Python虚拟环境"
    cd "$PROJECT_DIR"
    
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    
    source venv/bin/activate
    pip install --upgrade pip
}

# 安装依赖
install_deps() {
    print_info "安装Python依赖"
    cd "$PROJECT_DIR"
    
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
    else
        print_warn "未找到requirements.txt，跳过依赖安装"
    fi
}

# 配置文件引导
setup_config() {
    print_info "配置检查"
    
    ENV_FILE="$PROJECT_DIR/.env"
    
    if [ ! -f "$ENV_FILE" ] || [ ! -s "$ENV_FILE" ]; then
        print_warn "未找到.env配置文件，请进行配置"
        echo ""
        
        # 提示用户输入
        echo -n "请输入Bot Token (从@BotFather获取): "
        read BOT_TOKEN
        
        echo -n "请输入你的Telegram User ID (从@userinfobot获取): "
        read OWNER_ID
        
        # 生成随机密钥
        SECRET_KEY=$(openssl rand -hex 32)
        
        # 写入配置文件
        cat > "$ENV_FILE" << EOF
BOT_TOKEN=$BOT_TOKEN
OWNER_ID=$OWNER_ID
SECRET_KEY=$SECRET_KEY
USE_WEBHOOK=false
WEBHOOK_URL=http://localhost
WEBHOOK_PORT=8443
WEB_PORT=5000
DATABASE_PATH=$PROJECT_DIR/data/bot.db
LOG_FILE=$PROJECT_DIR/data/bot.log
EOF
        
        print_info "配置文件已创建: $ENV_FILE"
    else
        print_info "配置文件已存在"
    fi
}

# 设置权限
set_permissions() {
    print_info "设置文件权限"
    chmod -R 755 "$PROJECT_DIR"
    chmod -R 777 "$PROJECT_DIR/data"
    chmod -R 777 "$PROJECT_DIR/logs"
}

# 创建宝塔网站配置
create_bt_site() {
    print_info "宝塔面板配置引导"
    echo ""
    echo "请按以下步骤在宝塔面板中完成配置:"
    echo ""
    echo "1. 创建Python项目:"
    echo "   - 打开宝塔面板 → Python项目管理器"
    echo "   - 添加项目"
    echo "   - 项目路径: $PROJECT_DIR"
    echo "   - Python版本: $PYTHON_VERSION"
    echo "   - 启动方式: gunicorn"
    echo "   - 启动文件: web.py"
    echo "   - 启动参数: -b 0.0.0.0:5000 -w 2 --timeout 120"
    echo "   - 端口: 5000"
    echo ""
    echo "2. 添加Supervisor守护进程（用于机器人）:"
    echo "   - 安装Supervisor管理器（软件商店）"
    echo "   - 添加守护进程"
    echo "   - 名称: tg-bot"
    echo "   - 启动目录: $PROJECT_DIR"
    echo "   - 启动命令: $PROJECT_DIR/venv/bin/python $PROJECT_DIR/bot.py"
    echo ""
    echo "3. 配置Nginx反向代理（可选）:"
    echo "   - 添加站点（纯静态）"
    echo "   - 设置反向代理到 http://127.0.0.1:5000"
    echo ""
    echo "配置文件已准备:"
    echo "   - Nginx配置: $PROJECT_DIR/nginx.conf"
    echo "   - Supervisor配置: $PROJECT_DIR/supervisor.conf"
    echo ""
}

# 显示完成信息
show_finish() {
    print_info "安装完成！"
    echo ""
    echo "========================================"
    echo "  项目路径: $PROJECT_DIR"
    echo "  数据目录: $PROJECT_DIR/data"
    echo "  日志目录: $PROJECT_DIR/logs"
    echo "========================================"
    echo ""
    echo "常用命令:"
    echo "  启动服务:  bash start_for_bt.sh"
    echo "  停止服务:  bash stop_for_bt.sh"
    echo "  查看状态:  bash status.sh"
    echo ""
    echo "访问地址:"
    echo "  Web管理后台: http://服务器IP:5000"
    echo ""
    echo "首次使用:"
    echo "  1. 在Telegram中私聊你的机器人"
    echo "  2. 发送 /admin 获取登录链接"
    echo "  3. 进入管理后台添加预设标签和授权群"
    echo ""
}

# 主函数
main() {
    echo "========================================"
    echo "  Telegram群标签机器人 - 宝塔安装脚本"
    echo "========================================"
    echo ""
    
    # 检查
    check_bt
    check_python
    
    # 安装步骤
    create_project_dir
    
    # 提示用户上传代码
    if [ ! -f "$PROJECT_DIR/bot.py" ]; then
        print_warn "请将项目代码上传到: $PROJECT_DIR"
        print_warn "上传完成后再次运行此脚本"
        exit 0
    fi
    
    create_venv
    install_deps
    setup_config
    set_permissions
    create_bt_site
    show_finish
}

# 运行
main
