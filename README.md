# 🤖 Telegram群成员标签机器人

一个功能完善的Telegram群组管理机器人，支持给群成员打标签、管理群成员信息，并配有Web管理后台。

## ✨ 功能特性

- 🔐 **授权机制**：只有被授权的群才能使用机器人，未授权群机器人会自动退出
- 🏷️ **标签系统**：支持预设标签，群内成员可通过转发消息给任何人打标签
- 👥 **成员管理**：记录群成员信息，支持查看标签统计
- 🌐 **Web管理后台**：完整的可视化后台，支持标签管理、群管理、成员查询、配置修改
- 🔒 **安全登录**：通过Telegram机器人私聊验证登录，验证码5分钟有效期，登录后Token立即作废
- 📝 **操作日志**：记录所有登录操作，包含IP地址和时间

## 📋 技术栈

- **语言**: Python 3.9+
- **机器人库**: python-telegram-bot v20+
- **Web框架**: Flask
- **数据库**: SQLite
- **前端**: 原生HTML/CSS/JS

## 🚀 快速开始

### 1. 准备工作

1. 在 [@BotFather](https://t.me/BotFather) 创建一个新机器人，获取 **Bot Token**
2. 在 [@userinfobot](https://t.me/userinfobot) 获取你的 **Telegram User ID**

### 2. 安装部署

#### 方式一：宝塔面板（推荐国内服务器）

宝塔面板是国内最流行的服务器管理面板，部署简单。

**步骤：**

1. **安装宝塔面板**
   ```bash
   # CentOS
   yum install -y wget && wget -O install.sh https://download.bt.cn/install/install_6.0.sh && sh install.sh ed8484bec
   
   # Ubuntu/Debian
   wget -O install.sh https://download.bt.cn/install/install-ubuntu_6.0.sh && sudo bash install.sh ed8484bec
   ```

2. **安装必要软件**
   - 登录宝塔面板
   - 软件商店安装「Python项目管理器」（选择Python 3.11）
   - 软件商店安装「Supervisor管理器」（用于守护进程）

3. **上传代码**
   ```bash
   mkdir -p /www/wwwroot/tg-bot
   # 将代码上传到该目录
   ```

4. **运行安装脚本**
   ```bash
   cd /www/wwwroot/tg-bot
   chmod +x install_bt.sh
   ./install_bt.sh
   ```
   按提示输入Bot Token和User ID。

5. **配置Python项目**
   - 打开宝塔「Python项目管理器」
   - 添加项目：
     - 项目路径：`/www/wwwroot/tg-bot`
     - Python版本：3.11
     - 启动方式：gunicorn
     - 启动文件：web.py
     - 启动参数：`-b 0.0.0.0:5000 -w 2 --timeout 120`
     - 端口：5000

6. **配置Supervisor守护进程**
   - 打开宝塔「Supervisor管理器」
   - 添加守护进程：
     - 名称：tg-bot
     - 启动目录：`/www/wwwroot/tg-bot`
     - 启动命令：`/www/wwwroot/tg-bot/venv/bin/python bot.py`

7. **配置Nginx（可选）**
   - 添加站点（纯静态）
   - 设置反向代理到 `http://127.0.0.1:5000`
   - 或直接使用 `nginx.conf` 中的配置

**详细说明请查看**：[bt_deploy.md](bt_deploy.md)

#### 方式二：本地运行（适合测试）

```bash
# 克隆项目
git clone <项目地址>
cd TelegramBot

# Linux/Mac
chmod +x run.sh
./run.sh

# Windows
run.bat
```

#### 方式三：Docker部署（推荐用于生产环境）

```bash
# 创建环境变量文件
cat > .env << EOF
BOT_TOKEN=你的BotToken
OWNER_ID=你的UserID
SECRET_KEY=随机字符串密钥
USE_WEBHOOK=true
WEBHOOK_URL=https://your-domain.com
EOF

# 启动服务
docker-compose up -d
```

### 3. 配置

首次运行前，需要修改 `config.py` 中的配置：

```python
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # 你的机器人Token
OWNER_ID = 123456789                # 你的Telegram用户ID
```

或者在环境变量中设置：

```bash
export BOT_TOKEN="your-bot-token"
export OWNER_ID="123456789"
export SECRET_KEY="your-random-secret-key"
```

## 📱 使用指南

### 机器人命令

| 命令 | 说明 | 权限 |
|------|------|------|
| `/start` | 开始使用 | 所有人 |
| `/admin` | 获取管理后台登录链接 | 仅Owner |
| `/auth <群ID>` | 授权群使用机器人 | 仅Owner（私聊） |
| `/addtag <标签名>` | 添加预设标签 | 仅Owner（私聊） |
| `/tag @用户名` | 给指定用户打标签 | 群内所有人 |
| `/taglist @用户名` | 查看某人的标签 | 群内所有人 |
| `/tagstats` | 查看本群标签统计 | 群内所有人 |
| `/untag <用户ID> <标签名>` | 删除标签 | 仅Owner |

### 群内标记成员

1. **转发消息标记**：直接转发目标成员的消息到群里，机器人会弹出标签选择按钮
2. **命令标记**：使用 `/tag @用户名` 命令

### Web管理后台

1. 在Telegram中私聊机器人，发送 `/admin`
2. 机器人会发送登录链接和验证码
3. 点击链接进入登录页面，输入验证码
4. 登录成功后可以：
   - 管理预设标签
   - 授权/取消授权群
   - 查看所有被标记的成员
   - 修改机器人配置
   - 查看登录日志

## 🔒 安全说明

1. **登录验证**：必须通过Telegram机器人获取验证码才能登录管理后台
2. **Token机制**：登录链接包含随机Token，验证码5分钟有效，使用一次后立即作废
3. **Session管理**：登录Session 24小时后自动过期
4. **IP日志**：每次登录都会记录IP地址和用户代理

## 📁 项目结构

```
TelegramBot/
├── bot.py              # Telegram机器人主程序
├── web.py              # Flask Web管理后台
├── database.py         # 数据库模型和操作
├── config.py           # 配置文件
├── requirements.txt    # Python依赖
├── run.sh              # Linux/Mac启动脚本
├── run.bat             # Windows启动脚本
├── docker-compose.yml  # Docker部署配置
├── Dockerfile          # Docker镜像构建
├── templates/          # HTML模板
│   ├── base.html       # 基础模板
│   ├── login.html      # 登录页面
│   ├── admin.html      # 管理首页
│   ├── members.html    # 成员管理页面
│   ├── config.html     # 配置管理页面
│   └── logs.html       # 日志查看页面
└── data/               # 数据目录
    └── bot.db          # SQLite数据库
```

## ⚙️ 配置项说明

可以在Web后台修改的配置项：

| 配置项 | 说明 |
|--------|------|
| `unauthorized_message` | 未授权群的提示消息 |
| `welcome_message` | 成功入群后的欢迎消息 |
| `auto_leave_delay` | 自动退群延迟（秒） |
| `tag_success_message` | 打标签成功提示模板 |
| `tag_exists_message` | 标签重复提示模板 |

模板变量：
- `{user}` - 用户昵称
- `{tag}` - 标签名

## 🛠️ 开发计划

- [x] 基础标签功能
- [x] Web管理后台
- [x] 安全登录机制
- [x] 操作日志
- [ ] 数据导出功能
- [ ] 多语言支持
- [ ] 更丰富的统计报表

## 📝 License

MIT License

## 🤝 贡献

欢迎提交Issue和Pull Request！
