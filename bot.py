"""
Telegram群成员标签机器人 - 主程序
"""
import asyncio
import logging
import secrets
import string
from datetime import datetime, timedelta
from urllib.parse import urljoin

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ChatMemberHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
from telegram.constants import ChatType

from config import (
    BOT_TOKEN, OWNER_ID, USE_WEBHOOK, 
    WEBHOOK_URL, WEBHOOK_PORT, LOGIN_CODE_EXPIRE, WEB_PORT
)
from database import db

# 设置日志
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


# ==================== 辅助函数 ====================

def generate_token():
    """生成随机Token"""
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))


def generate_code():
    """生成6位数字验证码"""
    return ''.join(secrets.choice(string.digits) for _ in range(6))


def get_display_name(user):
    """获取用户显示名称"""
    if user.first_name and user.last_name:
        return f"{user.first_name} {user.last_name}"
    return user.first_name or user.username or f"用户{user.id}"


# ==================== 处理器 ====================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/start 命令 - 私聊欢迎"""
    if update.effective_chat.type != ChatType.PRIVATE:
        return
    
    await update.message.reply_text(
        "👋 欢迎使用群成员标签机器人！\n\n"
        "我是群管理助手，可以帮助你标记群成员。\n\n"
        "📌 使用说明：\n"
        "1. 将我添加到群中\n"
        "2. 群主需要先授权该群才能使用\n"
        "3. 群内成员可以转发消息来标记他人\n\n"
        "🔐 管理员命令（私聊）：\n"
        "/admin - 获取管理后台登录链接"
    )


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/admin 命令 - 生成管理后台登录链接"""
    if update.effective_chat.type != ChatType.PRIVATE:
        await update.message.reply_text("⚠️ 请私聊机器人使用此命令。")
        return
    
    user = update.effective_user
    
    # 检查权限（只有Owner可以登录管理后台）
    if user.id != OWNER_ID:
        await update.message.reply_text("⛔ 你没有权限访问管理后台。")
        return
    
    # 生成登录Token和验证码
    token = generate_token()
    code = generate_code()
    expires_at = datetime.now() + timedelta(seconds=LOGIN_CODE_EXPIRE)
    
    # 保存到数据库
    db.create_login_token(
        token=token,
        code=code,
        user_id=user.id,
        username=user.username,
        expires_at=expires_at.isoformat()
    )
    
    # 构建登录链接（本地部署使用127.0.0.1）
    login_url = f"http://127.0.0.1:{WEB_PORT}/login?token={token}"
    
    # 检测是否是本地部署
    is_local = WEB_PORT == 5000 or WEB_PORT == 8080
    
    if is_local:
        # 本地部署：发送纯文本（Telegram不允许localhost作为按钮URL）
        await update.message.reply_text(
            f"🔐 管理后台登录（本地测试）\n\n"
            f"验证码: <code>{code}</code>\n"
            f"⏰ 有效期: 5分钟\n\n"
            f"请复制以下链接到浏览器打开:\n"
            f"<code>{login_url}</code>\n\n"
            f"或手动访问: http://127.0.0.1:{WEB_PORT}/login\n"
            f"然后输入上述验证码。\n\n"
            f"<i>提示：本地测试时，按钮功能不可用。部署到服务器后可使用按钮登录。</i>",
            parse_mode='HTML'
        )
    else:
        # 服务器部署：使用按钮
        await update.message.reply_text(
            f"🔐 管理后台登录\n\n"
            f"验证码: <code>{code}</code>\n"
            f"⏰ 有效期: 5分钟\n\n"
            f"点击下方按钮进入管理页面:",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🚀 立即登录", url=login_url)],
                [InlineKeyboardButton("🔄 刷新验证码", callback_data="refresh_admin")]
            ])
        )


async def auth_group_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/auth 命令 - 授权群（仅Owner）"""
    if update.effective_chat.type != ChatType.PRIVATE:
        return
    
    user = update.effective_user
    if user.id != OWNER_ID:
        await update.message.reply_text("⛔ 只有Owner可以授权群。")
        return
    
    if not context.args:
        await update.message.reply_text(
            "用法: /auth <群ID> [群名称]\n\n"
            "示例: /auth -100123456789 我的群\n\n"
            "提示: 群ID可以通过转发群消息到 @userinfobot 获取"
        )
        return
    
    try:
        group_id = int(context.args[0])
        group_name = ' '.join(context.args[1:]) if len(context.args) > 1 else "未命名"
        
        db.add_authorized_group(group_id, group_name, user.id)
        
        await update.message.reply_text(
            f"✅ 群授权成功！\n\n"
            f"群ID: <code>{group_id}</code>\n"
            f"群名称: {group_name}",
            parse_mode='HTML'
        )
    except ValueError:
        await update.message.reply_text("❌ 群ID必须是数字。")


async def add_tag_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/addtag 命令 - 添加预设标签（仅Owner）"""
    if update.effective_chat.type != ChatType.PRIVATE:
        return
    
    user = update.effective_user
    if user.id != OWNER_ID:
        await update.message.reply_text("⛔ 只有Owner可以添加预设标签。")
        return
    
    if not context.args:
        await update.message.reply_text("用法: /addtag <标签名>\n\n示例: /addtag VIP")
        return
    
    tag_name = ' '.join(context.args)
    
    if db.add_preset_tag(tag_name, user.id):
        await update.message.reply_text(f"✅ 预设标签 '{tag_name}' 添加成功！")
    else:
        await update.message.reply_text(f"⚠️ 标签 '{tag_name}' 已存在。")


async def on_chat_member_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理群成员变更事件（机器人入群/退群）"""
    if not update.my_chat_member:
        return
    
    old_status = update.my_chat_member.old_chat_member.status
    new_status = update.my_chat_member.new_chat_member.status
    chat = update.my_chat_member.chat
    
    # 机器人被添加到群
    if old_status in ['left', 'kicked'] and new_status in ['member', 'administrator']:
        logger.info(f"Bot was added to group: {chat.id} ({chat.title})")
        
        # 检查是否已授权
        if not db.is_group_authorized(chat.id):
            config = db.get_config()
            
            # 发送未授权提示
            try:
                await context.bot.send_message(
                    chat_id=chat.id,
                    text=config.get('unauthorized_message', DEFAULT_CONFIG['unauthorized_message'])
                )
            except Exception as e:
                logger.error(f"Failed to send unauthorized message: {e}")
            
            # 延迟后退群
            await asyncio.sleep(config.get('auto_leave_delay', 5))
            
            try:
                await context.bot.leave_chat(chat.id)
                logger.info(f"Left unauthorized group: {chat.id}")
            except Exception as e:
                logger.error(f"Failed to leave chat: {e}")
        else:
            # 已授权群，发送欢迎消息
            config = db.get_config()
            try:
                await context.bot.send_message(
                    chat_id=chat.id,
                    text=config.get('welcome_message', DEFAULT_CONFIG['welcome_message'])
                )
            except Exception as e:
                logger.error(f"Failed to send welcome message: {e}")


async def on_forwarded_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理被转发的消息（用于标记）"""
    logger.info(f"收到转发消息: chat_id={update.effective_chat.id}, "
                f"forward_from={update.message.forward_from}, "
                f"forward_sender_name={update.message.forward_sender_name}")
    
    if not update.message:
        return
    
    # 检查是否是转发的用户消息（频道消息没有forward_from）
    if not update.message.forward_from:
        # 用户可能设置了隐私保护，无法获取用户信息
        if update.message.forward_sender_name:
            await update.message.reply_text(
                "⚠️ 无法标记此用户：该用户设置了隐私保护，禁止通过转发链接到其账号。\n\n"
                "建议：让用户发送一条消息到群里，然后回复该消息使用 /tag 命令标记。"
            )
            return
        return
    
    chat = update.effective_chat
    if chat.type == ChatType.PRIVATE:
        return
    
    # 检查群是否已授权
    if not db.is_group_authorized(chat.id):
        logger.warning(f"群 {chat.id} 未授权")
        return
    
    target_user = update.message.forward_from
    logger.info(f"准备为 {target_user.id} 显示标签按钮")
    
    # 显示标签选择按钮
    await show_tag_buttons(update, context, target_user)


async def show_tag_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE, target_user):
    """显示标签选择按钮"""
    preset_tags = db.get_preset_tags()
    
    if not preset_tags:
        await update.message.reply_text(
            "⚠️ 还没有预设标签，请联系管理员在管理后台添加。"
        )
        return
    
    # 构建按钮
    keyboard = []
    row = []
    
    for i, tag in enumerate(preset_tags):
        callback_data = f"tag:{target_user.id}:{tag['tag_name']}"
        row.append(InlineKeyboardButton(f"🏷️ {tag['tag_name']}", callback_data=callback_data))
        
        # 每行2个按钮
        if (i + 1) % 2 == 0:
            keyboard.append(row)
            row = []
    
    if row:
        keyboard.append(row)
    
    # 添加取消按钮
    keyboard.append([InlineKeyboardButton("❌ 取消", callback_data="cancel")])
    
    target_name = get_display_name(target_user)
    
    await update.message.reply_text(
        f"要给 <b>{target_name}</b> (ID: <code>{target_user.id}</code>) 打什么标签？",
        parse_mode='HTML',
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def on_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理按钮点击"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "cancel":
        await query.edit_message_text("❌ 已取消")
        return
    
    if data == "refresh_admin":
        # 重新生成登录链接
        await admin_command(update, context)
        await query.edit_message_text("🔄 验证码已刷新，请查看新消息。")
        return
    
    if data.startswith("tag:"):
        parts = data.split(":")
        if len(parts) == 3:
            target_user_id = int(parts[1])
            tag_name = parts[2]
            
            # 获取目标用户信息（尝试从数据库获取）
            # 由于转发消息中可能无法获取完整信息，这里简化处理
            chat = update.effective_chat
            from_user = update.effective_user
            
            # 尝试获取用户信息
            try:
                target_member = await context.bot.get_chat_member(chat.id, target_user_id)
                target_user = target_member.user
                username = target_user.username
                first_name = target_user.first_name
                last_name = target_user.last_name
            except:
                # 如果获取不到，使用简单信息
                username = None
                first_name = f"用户{target_user_id}"
                last_name = None
            
            # 添加标签
            success = db.add_member_tag(
                group_id=chat.id,
                user_id=target_user_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                tag_name=tag_name,
                tagged_by=from_user.id
            )
            
            target_display = get_display_name(target_user) if 'target_user' in dir() else f"用户{target_user_id}"
            
            config = db.get_config()
            if success:
                message = config.get('tag_success_message', '✅ 已成功为 {user} 添加标签: {tag}').format(
                    user=target_display, tag=tag_name
                )
            else:
                message = config.get('tag_exists_message', '⚠️ {user} 已有标签: {tag}').format(
                    user=target_display, tag=tag_name
                )
            
            await query.edit_message_text(message, parse_mode='HTML')


async def tag_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/tag 命令 - 手动指定用户打标签"""
    chat = update.effective_chat
    if chat.type == ChatType.PRIVATE:
        return
    
    if not db.is_group_authorized(chat.id):
        return
    
    if not update.message.entities or len(update.message.entities) < 2:
        # 没有@用户，提示用法
        await update.message.reply_text(
            "用法: /tag @用户名\n\n"
            "或直接转发成员消息来打标签。"
        )
        return
    
    # 获取@的用户
    for entity in update.message.entities:
        if entity.type == 'mention':
            username = update.message.text[entity.offset:entity.offset + entity.length]
            # 这里简化处理，实际应该通过username获取user_id
            await update.message.reply_text(
                f"请直接转发 {username} 的消息来打标签，或回复该用户的消息使用 /tag"
            )
            return
        elif entity.type == 'text_mention':
            # 处理无username的用户
            target_user = entity.user
            await show_tag_buttons(update, context, target_user)
            return
    
    await update.message.reply_text("请@一个用户或转发其消息来打标签。")


async def taglist_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/taglist 命令 - 查看某人的标签"""
    chat = update.effective_chat
    if chat.type == ChatType.PRIVATE:
        return
    
    if not db.is_group_authorized(chat.id):
        return
    
    target_user_id = None
    target_name = None
    
    # 检查是否是回复消息
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
        target_user_id = target_user.id
        target_name = get_display_name(target_user)
    elif context.args:
        # 尝试解析用户ID或@用户名
        try:
            target_user_id = int(context.args[0])
            target_name = f"用户{target_user_id}"
        except ValueError:
            await update.message.reply_text("请提供有效的用户ID或回复该用户的消息。")
            return
    else:
        await update.message.reply_text("用法: /taglist @用户名 或 回复某人的消息")
        return
    
    # 查询标签
    tags = db.get_member_tags(chat.id, target_user_id)
    
    if not tags:
        await update.message.reply_text(f"📭 {target_name} 还没有任何标签。")
        return
    
    # 格式化显示
    tag_list = '\n'.join([f"• {t['tag_name']} (by {t['tagged_by']} at {t['tagged_at'][:10]})" for t in tags])
    
    await update.message.reply_text(
        f"🏷️ <b>{target_name}</b> 的标签:\n\n{tag_list}",
        parse_mode='HTML'
    )


async def tagstats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/tagstats 命令 - 查看本群标签统计"""
    chat = update.effective_chat
    if chat.type == ChatType.PRIVATE:
        return
    
    if not db.is_group_authorized(chat.id):
        return
    
    stats = db.get_group_tag_stats(chat.id)
    
    if not stats:
        await update.message.reply_text("📊 本群还没有任何标签记录。")
        return
    
    # 格式化显示
    total_members = sum(s['count'] for s in stats)
    stats_text = '\n'.join([f"• {s['tag_name']}: {s['count']}人" for s in stats])
    
    await update.message.reply_text(
        f"📊 <b>{chat.title}</b> 标签统计\n\n"
        f"总标记人数: {total_members}人\n\n"
        f"{stats_text}",
        parse_mode='HTML'
    )


async def untag_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/untag 命令 - 删除标签（仅Owner）"""
    chat = update.effective_chat
    if chat.type == ChatType.PRIVATE:
        return
    
    if not db.is_group_authorized(chat.id):
        return
    
    user = update.effective_user
    if user.id != OWNER_ID:
        await update.message.reply_text("⛔ 只有Owner可以删除标签。")
        return
    
    # 解析参数
    if len(context.args) < 2:
        await update.message.reply_text("用法: /untag <用户ID> <标签名>")
        return
    
    try:
        target_user_id = int(context.args[0])
        tag_name = ' '.join(context.args[1:])
        
        db.remove_member_tag(chat.id, target_user_id, tag_name)
        
        await update.message.reply_text(
            f"✅ 已为用户 {target_user_id} 移除标签: {tag_name}"
        )
    except ValueError:
        await update.message.reply_text("❌ 用户ID必须是数字。")


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """错误处理器"""
    logger.error(f"Update {update} caused error: {context.error}")


# ==================== 主程序 ====================

def main():
    """启动机器人"""
    # 创建应用
    application = Application.builder().token(BOT_TOKEN).build()
    
    # 添加处理器
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("admin", admin_command))
    application.add_handler(CommandHandler("auth", auth_group_command))
    application.add_handler(CommandHandler("addtag", add_tag_command))
    application.add_handler(CommandHandler("tag", tag_command))
    application.add_handler(CommandHandler("taglist", taglist_command))
    application.add_handler(CommandHandler("tagstats", tagstats_command))
    application.add_handler(CommandHandler("untag", untag_command))
    
    # 群成员变更处理器（入群/退群）
    application.add_handler(ChatMemberHandler(on_chat_member_update, ChatMemberHandler.MY_CHAT_MEMBER))
    
    # 转发消息处理器
    application.add_handler(MessageHandler(filters.FORWARDED & filters.ChatType.GROUPS, on_forwarded_message))
    
    # 回调处理器
    application.add_handler(CallbackQueryHandler(on_callback_query))
    
    # 错误处理器
    application.add_error_handler(error_handler)
    
    # 启动
    if USE_WEBHOOK:
        logger.info(f"Starting bot with webhook on port {WEBHOOK_PORT}")
        application.run_webhook(
            listen="0.0.0.0",
            port=WEBHOOK_PORT,
            webhook_url=WEBHOOK_URL
        )
    else:
        logger.info("Starting bot with polling")
        application.run_polling()


if __name__ == "__main__":
    main()
