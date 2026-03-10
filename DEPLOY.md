# 🚀 部署指南

本文档介绍如何将 Telegram 群标签机器人部署到生产环境。

---

## 📋 部署要求

| 环境 | 推荐配置 |
|------|----------|
| 服务器 | 1核2G内存，任意Linux发行版 |
| Python | 3.9+ |
| 网络 | 需要能访问 Telegram API (api.telegram.org) |
| 域名 | 可选，但强烈建议配置 |

---

## 🔧 方式一：宝塔面板部署（推荐国内用户）

宝塔面板是国内最流行的服务器管理面板，部署简单，适合新手。

### 步骤1：安装宝塔面板

```bash
# CentOS
yum install -y wget && wget -O install.sh https://download.bt.cn/install/install_6.0.sh && sh install.sh ed8484bec

# Ubuntu/Debian
wget -O install.sh https://download.bt.cn/install/install-ubuntu_6.0.sh && sudo bash install.sh ed8484bec
```

安装完成后，按提示访问面板地址，完成初始化。

### 步骤2：安装必要软件

在宝塔面板「软件商店」安装：
1. ✅ **Python项目管理器**（选择 Python 3.11）
2. ✅ **Supervisor管理器**（用于守护进程）
3. ✅ **Nginx**（用于反向代理）

### 步骤3：上传代码

```bash
# SSH连接到服务器
mkdir -p /www/wwwroot/tg-bot
cd /www/wwwroot/tg-bot

# 方式1：使用git克隆
git clone https://github.com/你的用户名/telegram-group-tag-bot.git .

# 方式2：手动上传
# 使用宝塔面板文件管理器上传代码
```

### 步骤4：配置环境变量

创建 `.env` 文件：

```bash
cd /www/wwwroot/tg-bot
cat > .env << 'EOF'
BOT_TOKEN=你的BotToken
OWNER_ID=你的UserID
SECRET_KEY=随机生成的密钥
USE_WEBHOOK=false
WEBHOOK_URL=https://你的域名或IP
WEBHOOK_PORT=8443
WEB_PORT=5000
DATABASE_PATH=/www/wwwroot/tg-bot/data/bot.db
LOG_FILE=/www/wwwroot/tg-bot/data/bot.log
EOF
```

### 步骤5：运行安装脚本

```bash
cd /www/wwwroot/tg-bot
chmod +x install_bt.sh
./install_bt.sh
```

按提示输入 Bot Token 和 User ID。

### 步骤6：配置Python项目

打开宝塔「Python项目管理器」→ 添加项目：

| 配置项 | 值 |
|--------|-----|
| 项目路径 | `/www/wwwroot/tg-bot` |
| Python版本 | 3.11 |
| 启动方式 | gunicorn |
| 启动文件 | web.py |
| 启动参数 | `-b 0.0.0.0:5000 -w 2 --timeout 120` |
| 端口 | 5000 |

### 步骤7：配置Supervisor（机器人守护进程）

打开宝塔「Supervisor管理器」→ 添加守护进程：

| 配置项 | 值 |
|--------|-----|
| 名称 | tg-bot |
| 启动目录 | `/www/wwwroot/tg-bot` |
| 启动命令 | `/www/wwwroot/tg-bot/venv/bin/python bot.py` |
| 运行用户 | root |

### 步骤8：配置Nginx反向代理

1. 宝塔面板「网站」→ 添加站点
2. 域名填写你的域名（或IP）
3. 根目录选择 `/www/wwwroot/tg-bot`
4. PHP版本选择「纯静态」
5. 站点设置 → 反向代理 → 添加：
   - 代理名称：bot_web
   - 目标URL：`http://127.0.0.1:5000`
   - 发送域名：`$host`

### 步骤9：配置HTTPS（强烈推荐）

1. 站点设置 → SSL → Let's Encrypt
2. 申请证书
3. 开启「强制HTTPS」

---

## 🐳 方式二：Docker部署

适合熟悉Docker的用户，部署快速且环境隔离。

### 步骤1：安装Docker和Docker Compose

```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com | sh

# CentOS
curl -fsSL https://get.docker.com | sh
```

### 步骤2：克隆代码

```bash
git clone https://github.com/你的用户名/telegram-group-tag-bot.git
cd telegram-group-tag-bot
```

### 步骤3：配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填入你的配置
nano .env
```

### 步骤4：启动服务

```bash
docker-compose up -d
```

### 步骤5：查看日志

```bash
# 机器人日志
docker-compose logs -f bot

# Web日志
docker-compose logs -f web
```

---

## ☁️ 方式三：手动部署到VPS

适合有Linux基础的用户。

### 步骤1：准备服务器

购买一台VPS（推荐：阿里云、腾讯云、Vultr、DigitalOcean等）

开放端口：
- 22 (SSH)
- 80 (HTTP)
- 443 (HTTPS)
- 5000 (Web管理后台)

### 步骤2：安装依赖

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git nginx

# CentOS
sudo yum update
sudo yum install -y python3 python3-pip git nginx
```

### 步骤3：克隆代码

```bash
cd /opt
git clone https://github.com/你的用户名/telegram-group-tag-bot.git
cd telegram-group-tag-bot
```

### 步骤4：配置虚拟环境

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 步骤5：配置环境变量

```bash
cp .env.example .env
nano .env
# 填入你的配置
```

### 步骤6：使用Systemd管理服务

创建Web服务：

```bash
sudo tee /etc/systemd/system/tg-bot-web.service << 'EOF'
[Unit]
Description=Telegram Bot Web Admin
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/telegram-group-tag-bot
Environment="WEB_PORT=5000"
ExecStart=/opt/telegram-group-tag-bot/venv/bin/gunicorn -b 0.0.0.0:5000 -w 2 --timeout 120 web:app
Restart=always

[Install]
WantedBy=multi-user.target
EOF
```

创建机器人服务：

```bash
sudo tee /etc/systemd/system/tg-bot.service << 'EOF'
[Unit]
Description=Telegram Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/telegram-group-tag-bot
ExecStart=/opt/telegram-group-tag-bot/venv/bin/python bot.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF
```

启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable tg-bot-web tg-bot
sudo systemctl start tg-bot-web tg-bot
```

查看状态：

```bash
sudo systemctl status tg-bot-web
sudo systemctl status tg-bot
```

### 步骤7：配置Nginx

```bash
sudo tee /etc/nginx/sites-available/tg-bot << 'EOF'
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/tg-bot /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 步骤8：配置HTTPS（使用Certbot）

```bash
# Ubuntu/Debian
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo systemctl enable certbot.timer
```

---

## 🔒 安全配置

### 1. 修改默认密钥

```bash
# 生成随机密钥
openssl rand -hex 32

# 将生成的密钥填入 .env 文件的 SECRET_KEY
```

### 2. 设置防火墙

```bash
# Ubuntu/Debian (UFW)
sudo ufw allow 22
sudo ufw allow 80
sudo ufw allow 443
sudo ufw enable

# CentOS (FirewallD)
sudo firewall-cmd --permanent --add-service=ssh
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

### 3. 定期备份数据库

```bash
# 创建备份脚本
cat > /opt/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/backups"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR
cp /opt/telegram-group-tag-bot/data/bot.db $BACKUP_DIR/bot_$DATE.db
# 保留最近30个备份
ls -t $BACKUP_DIR/bot_*.db | tail -n +31 | xargs rm -f
EOF

chmod +x /opt/backup.sh

# 添加到定时任务（每天凌晨3点备份）
echo "0 3 * * * /opt/backup.sh" | sudo crontab -
```

---

## 🐛 常见问题

### Q1: 机器人不响应消息

**检查：**
1. 服务是否运行：`systemctl status tg-bot`
2. 日志：`tail -f /opt/telegram-group-tag-bot/data/bot.log`
3. Bot Token是否正确
4. 服务器能否访问 api.telegram.org

### Q2: Web页面无法访问

**检查：**
1. 端口是否开放：`sudo ufw allow 5000`
2. Nginx配置是否正确
3. 防火墙设置

### Q3: 登录失败/验证码错误

**检查：**
1. 系统时间是否正确：`date`
2. .env 配置是否正确
3. 数据库权限：`chmod 755 data/`

### Q4: 标记功能不工作

**检查：**
1. 群是否已授权
2. 是否有预设标签
3. 机器人是否是群管理员

---

## 📞 获取帮助

- GitHub Issues: https://github.com/你的用户名/telegram-group-tag-bot/issues
- Telegram: @你的用户名
