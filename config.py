"""
Telegram群成员标签机器人 - 配置文件
"""
import os

# ==================== Bot配置 ====================
import os

# 加载.env文件
def load_env():
    """从.env文件加载环境变量"""
    env_paths = ['.env', '/www/wwwroot/tg-bot/.env']
    for env_path in env_paths:
        if os.path.exists(env_path):
            try:
                with open(env_path, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            os.environ.setdefault(key, value.strip('"\''))
                break
            except Exception as e:
                print(f"Warning: Failed to load {env_path}: {e}")

load_env()

# 从BotFather获取的Token
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Owner的Telegram用户ID（数字）
try:
    OWNER_ID = int(os.getenv("OWNER_ID", "0"))
except:
    OWNER_ID = 0

# Webhook配置（用于生产环境VPS部署）
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "https://your-vps-domain.com")
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8443"))

# 是否使用Webhook（True=生产环境，False=本地调试使用Polling）
USE_WEBHOOK = os.getenv("USE_WEBHOOK", "False").lower() == "true"

# ==================== Web管理后台配置 ====================
# Web服务端口
WEB_PORT = int(os.getenv("WEB_PORT", "5000"))

# Flask密钥（用于Session加密，请设置一个随机字符串）
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-this-in-production")

# 登录验证码有效期（秒）
LOGIN_CODE_EXPIRE = 300  # 5分钟

# Session有效期（秒）
SESSION_LIFETIME = 86400  # 24小时

# ==================== 机器人配置项（可通过Web修改） ====================
DEFAULT_CONFIG = {
    # 未授权群的提示消息
    "unauthorized_message": "⚠️ 本群未授权使用此机器人，请联系管理员授权。\n机器人将在5秒后退出本群。",
    
    # 成功入群后的欢迎消息
    "welcome_message": "✅ 机器人已激活！\n\n使用方法：\n• 转发成员消息 + 点击标签按钮 进行标记\n• /tag @用户名 - 给指定用户打标签\n• /taglist @用户名 - 查看某人的标签\n• /tagstats - 查看本群标签统计",
    
    # 自动退群延迟（秒）
    "auto_leave_delay": 5,
    
    # 打标签成功后的提示消息模板
    "tag_success_message": "✅ 已成功为 {user} 添加标签: {tag}",
    
    # 标签重复时的提示
    "tag_exists_message": "⚠️ {user} 已有标签: {tag}",
}

# ==================== 数据库配置 ====================
# 宝塔面板默认路径
DEFAULT_DB_PATH = "/www/wwwroot/tg-bot/data/bot.db"
if os.path.exists("/www/wwwroot/tg-bot"):
    DATABASE_PATH = os.getenv("DATABASE_PATH", DEFAULT_DB_PATH)
else:
    DATABASE_PATH = os.getenv("DATABASE_PATH", "data/bot.db")

# ==================== 日志配置 ====================
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# 宝塔面板默认日志路径
if os.path.exists("/www/wwwroot/tg-bot"):
    LOG_FILE = os.getenv("LOG_FILE", "/www/wwwroot/tg-bot/data/bot.log")
else:
    LOG_FILE = os.getenv("LOG_FILE", "data/bot.log")
