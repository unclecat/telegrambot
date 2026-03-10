# 宝塔面板部署指南

本文档介绍如何在宝塔面板中部署 Telegram 群标签机器人。

## 📋 环境要求

- 服务器：Linux（CentOS/Ubuntu/Debian）
- 宝塔面板：8.0+ 版本
- Python：3.9 或更高版本
- 域名：已解析到服务器（可选，用于HTTPS）

## 🚀 部署步骤

### 第一步：安装Python项目管理器

1. 登录宝塔面板
2. 点击左侧菜单「软件商店」
3. 搜索并安装「Python项目管理器」
4. 在Python项目管理器中安装 Python 3.11

### 第二步：创建项目目录

```bash
# SSH连接到服务器，执行
mkdir -p /www/wwwroot/tg-bot
cd /www/wwwroot/tg-bot
```

### 第三步：上传代码

1. 将项目代码上传到 `/www/wwwroot/tg-bot` 目录
2. 确保包含以下文件：
   - bot.py
   - web.py
   - database.py
   - config.py
   - requirements.txt
   - templates/ 目录

### 第四步：配置环境变量

创建 `.env` 文件：

```bash
cd /www/wwwroot/tg-bot
cat > .env << 'EOF'
BOT_TOKEN=你的BotToken
OWNER_ID=你的UserID
SECRET_KEY=你的随机密钥
USE_WEBHOOK=true
WEBHOOK_URL=https://你的域名或IP
WEBHOOK_PORT=8443
WEB_PORT=5000
DATABASE_PATH=/www/wwwroot/tg-bot/data/bot.db
LOG_FILE=/www/wwwroot/tg-bot/data/bot.log
EOF
```

### 第五步：安装依赖

```bash
cd /www/wwwroot/tg-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 第六步：创建数据目录

```bash
mkdir -p /www/wwwroot/tg-bot/data
chmod 755 /www/wwwroot/tg-bot/data
```

### 第七步：使用Python项目管理器启动项目

#### 7.1 启动Web管理后台

1. 打开宝塔面板「Python项目管理器」
2. 点击「添加项目」
3. 填写以下信息：
   - **项目名称**：tg-bot-web
   - **项目路径**：/www/wwwroot/tg-bot
   - **Python版本**：3.11
   - **框架**：Flask
   - **启动方式**：gunicorn
   - **启动文件**：web.py
   - **启动参数**：-b 0.0.0.0:5000 -w 2 --timeout 120
   - **端口**：5000
4. 点击确定

#### 7.2 启动Telegram机器人（使用Supervisor）

1. 宝塔面板点击「软件商店」→ 搜索安装「Supervisor管理器」
2. 打开 Supervisor管理器
3. 点击「添加守护进程」
4. 填写以下信息：
   - **名称**：tg-bot
   - **启动目录**：/www/wwwroot/tg-bot
   - **启动命令**：/www/wwwroot/tg-bot/venv/bin/python bot.py
   - **运行用户**：root（或其他有权限的用户）
5. 点击确定

### 第八步：配置Nginx反向代理（推荐）

如果不使用Nginx，直接访问 `http://IP:5000` 也可以。

#### 8.1 添加站点

1. 宝塔面板点击「网站」→「添加站点」
2. 填写域名（如果没有域名，可以用IP）
3. 根目录选择 `/www/wwwroot/tg-bot`
4. PHP版本选择「纯静态」
5. 点击提交

#### 8.2 配置反向代理

1. 点击刚创建的站点 →「设置」→「反向代理」
2. 点击「添加反向代理」
3. 填写：
   - **代理名称**：bot_web
   - **目标URL**：`http://127.0.0.1:5000`
   - **发送域名**：`$host`
4. 开启「缓存」和「WebSocket支持」（如果需要）
5. 点击保存

#### 8.3 配置文件示例

如果手动配置Nginx，配置如下：

```nginx
server {
    listen 80;
    server_name your-domain.com;  # 或你的IP
    
    # 防止爬虫
    if ($host !~* ^(your-domain.com|www.your-domain.com)$ ) {
        return 403;
    }
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # 超时设置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # 日志
    access_log /www/wwwlogs/tg-bot.access.log;
    error_log /www/wwwlogs/tg-bot.error.log;
}
```

### 第九步：配置HTTPS（可选但推荐）

1. 宝塔面板点击「SSL」→「Let's Encrypt」
2. 选择域名，点击申请
3. 开启「强制HTTPS」

### 第十步：配置Webhook

修改 `.env` 文件中的 `WEBHOOK_URL`：

```bash
# 如果使用域名+HTTPS
WEBHOOK_URL=https://your-domain.com

# 或者使用IP+端口
WEBHOOK_URL=http://your-ip:8443
```

如果使用HTTPS域名，需要修改 `bot.py` 中的webhook配置：

```python
# 在 config.py 中设置
USE_WEBHOOK = True
WEBHOOK_URL = "https://your-domain.com"
```

## 🔧 常用维护命令

### 重启服务

```bash
# 重启Web服务（通过宝塔Python项目管理器）
# 或者在终端执行：
cd /www/wwwroot/tg-bot
source venv/bin/activate
pkill -f "python web.py"
nohup python web.py > logs/web.log 2>&1 &

# 重启机器人（通过Supervisor管理器）
# 或者：
supervisorctl restart tg-bot
```

### 查看日志

```bash
# 机器人日志
tail -f /www/wwwroot/tg-bot/data/bot.log

# Web访问日志
tail -f /www/wwwlogs/tg-bot.access.log

# 错误日志
tail -f /www/wwwlogs/tg-bot.error.log
```

### 更新代码后重启

```bash
cd /www/wwwroot/tg-bot
source venv/bin/activate

# 如果更新了依赖
pip install -r requirements.txt

# 重启服务（在宝塔面板中操作，或使用supervisorctl）
supervisorctl restart tg-bot
```

## ⚠️ 注意事项

1. **端口放行**：确保宝塔面板和服务器防火墙放行以下端口：
   - 80/443（Web访问）
   - 5000（Web管理后台，如果使用IP访问）
   - 8443（Webhook端口，可选）

2. **文件权限**：确保 `data/` 目录有写入权限：
   ```bash
   chmod -R 755 /www/wwwroot/tg-bot/data
   chown -R www:www /www/wwwroot/tg-bot/data
   ```

3. **数据库备份**：定期备份 `/www/wwwroot/tg-bot/data/bot.db` 文件

4. **安全性**：
   - 生产环境务必使用HTTPS
   - 修改默认的 `SECRET_KEY`
   - 设置复杂的验证码机制已内置

## 🐛 常见问题

### Q1: 启动失败，提示端口被占用
A: 修改 `config.py` 中的 `WEB_PORT` 为其他端口，如 5001

### Q2: Web页面打不开
A: 
1. 检查Python项目管理器中的项目是否运行
2. 检查Nginx配置是否正确
3. 查看错误日志：`tail -f /tmp/python-project-*`

### Q3: 机器人不响应消息
A:
1. 检查Supervisor中进程是否运行
2. 查看机器人日志：`tail -f data/bot.log`
3. 确认Bot Token正确
4. 检查Webhook URL是否设置正确

### Q4: 数据库权限错误
A:
```bash
chmod -R 777 /www/wwwroot/tg-bot/data
```

### Q5: 如何迁移到另一台服务器
A:
1. 打包 `/www/wwwroot/tg-bot` 目录
2. 导出 `data/bot.db` 数据库
3. 在新服务器按本指南重新部署
4. 恢复数据库文件

## 📞 技术支持

如有问题，请提交 Issue 或联系开发者。
