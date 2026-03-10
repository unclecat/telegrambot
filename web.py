"""
Telegram群成员标签机器人 - Web管理后台
"""
import os
import logging
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from config import (
    WEB_PORT, SECRET_KEY, LOGIN_CODE_EXPIRE, 
    SESSION_LIFETIME, OWNER_ID
)
from database import db

# 设置日志
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


app = Flask(__name__)
app.secret_key = SECRET_KEY


# ==================== 登录验证装饰器 ====================

def login_required(f):
    """登录验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录', 'error')
            return redirect(url_for('login_page'))
        
        # 检查Session是否过期
        login_time = session.get('login_time')
        if login_time:
            login_dt = datetime.fromisoformat(login_time)
            if (datetime.now() - login_dt).total_seconds() > SESSION_LIFETIME:
                session.clear()
                flash('登录已过期，请重新登录', 'error')
                return redirect(url_for('login_page'))
        
        return f(*args, **kwargs)
    return decorated_function


def owner_required(f):
    """Owner权限验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('user_id') != OWNER_ID:
            flash('只有Owner可以执行此操作', 'error')
            return redirect(url_for('admin'))
        return f(*args, **kwargs)
    return decorated_function


# ==================== 路由 ====================

@app.route('/')
def index():
    """首页 - 重定向到登录或管理页"""
    if 'user_id' in session:
        return redirect(url_for('admin'))
    return redirect(url_for('login_page'))


@app.route('/login', methods=['GET'])
def login_page():
    """登录页面"""
    token = request.args.get('token', '')
    return render_template('login.html', token=token)


@app.route('/login', methods=['POST'])
def login():
    """登录处理"""
    token = request.form.get('token', '')
    code = request.form.get('code', '').strip()
    
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent', '')
    
    # 验证Token和验证码
    user_info, error = db.verify_login_code(token, code)
    
    if error:
        # 记录失败日志
        db.add_login_log(None, None, ip_address, user_agent, False)
        flash(error, 'error')
        return redirect(url_for('login_page', token=token))
    
    # 登录成功
    session['user_id'] = user_info['user_id']
    session['username'] = user_info['username']
    session['login_time'] = datetime.now().isoformat()
    
    # 记录成功日志
    db.add_login_log(
        user_info['user_id'], 
        user_info['username'], 
        ip_address, 
        user_agent, 
        True
    )
    
    logger.info(f"User {user_info['user_id']} ({user_info['username']}) logged in from {ip_address}")
    
    flash('登录成功！', 'success')
    return redirect(url_for('admin'))


@app.route('/logout')
def logout():
    """退出登录"""
    session.clear()
    flash('已退出登录', 'info')
    return redirect(url_for('login_page'))


@app.route('/admin')
@login_required
def admin():
    """管理后台首页"""
    # 获取统计数据
    authorized_groups = db.get_authorized_groups()
    preset_tags = db.get_preset_tags()
    
    # 获取成员标签统计
    with db.get_conn() as conn:
        cursor = conn.execute('SELECT COUNT(DISTINCT user_id) as count FROM member_tags')
        total_tagged = cursor.fetchone()['count']
        
        cursor = conn.execute('SELECT COUNT(*) as count FROM member_tags')
        total_tags = cursor.fetchone()['count']
    
    stats = {
        'authorized_groups': len(authorized_groups),
        'preset_tags': len(preset_tags),
        'total_tagged': total_tagged,
        'total_tags': total_tags
    }
    
    return render_template('admin.html', 
                         stats=stats,
                         is_owner=(session.get('user_id') == OWNER_ID))


# ==================== 标签管理 API ====================

@app.route('/api/tags', methods=['GET'])
@login_required
def get_tags():
    """获取所有预设标签"""
    tags = db.get_preset_tags()
    return jsonify({'success': True, 'data': tags})


@app.route('/api/tags', methods=['POST'])
@login_required
@owner_required
def add_tag():
    """添加预设标签"""
    data = request.get_json()
    tag_name = data.get('tag_name', '').strip()
    
    if not tag_name:
        return jsonify({'success': False, 'error': '标签名不能为空'}), 400
    
    success = db.add_preset_tag(tag_name, session['user_id'])
    
    if success:
        return jsonify({'success': True, 'message': '标签添加成功'})
    else:
        return jsonify({'success': False, 'error': '标签已存在'}), 400


@app.route('/api/tags/<tag_name>', methods=['DELETE'])
@login_required
@owner_required
def delete_tag(tag_name):
    """删除预设标签"""
    db.remove_preset_tag(tag_name)
    return jsonify({'success': True, 'message': '标签删除成功'})


# ==================== 群管理 API ====================

@app.route('/api/groups', methods=['GET'])
@login_required
def get_groups():
    """获取所有授权群"""
    groups = db.get_authorized_groups()
    return jsonify({'success': True, 'data': groups})


@app.route('/api/groups', methods=['POST'])
@login_required
@owner_required
def add_group():
    """添加授权群"""
    data = request.get_json()
    group_id = data.get('group_id')
    group_name = data.get('group_name', '').strip() or '未命名'
    
    try:
        group_id = int(group_id)
    except (ValueError, TypeError):
        return jsonify({'success': False, 'error': '群ID必须是数字'}), 400
    
    db.add_authorized_group(group_id, group_name, session['user_id'])
    return jsonify({'success': True, 'message': '群授权成功'})


@app.route('/api/groups/<int:group_id>', methods=['DELETE'])
@login_required
@owner_required
def delete_group(group_id):
    """取消群授权"""
    db.remove_authorized_group(group_id)
    return jsonify({'success': True, 'message': '群授权已取消'})


# ==================== 成员管理 API ====================

@app.route('/api/members', methods=['GET'])
@login_required
def get_members():
    """获取被标记的成员列表，支持搜索"""
    search = request.args.get('search', '').strip()
    tag_name = request.args.get('tag_name', '').strip()
    group_id = request.args.get('group_id', '').strip()
    
    # 转换group_id
    if group_id:
        try:
            group_id = int(group_id)
        except ValueError:
            group_id = None
    else:
        group_id = None
    
    members = db.get_all_tagged_members(
        search=search if search else None,
        tag_name=tag_name if tag_name else None,
        group_id=group_id
    )
    
    return jsonify({'success': True, 'data': members})


@app.route('/api/members/<int:group_id>/<int:user_id>/tags', methods=['GET'])
@login_required
def get_member_tags_api(group_id, user_id):
    """获取某成员的所有标签"""
    tags = db.get_member_tags(group_id, user_id)
    return jsonify({'success': True, 'data': tags})


@app.route('/api/members/<int:group_id>/<int:user_id>/tags/<tag_name>', methods=['DELETE'])
@login_required
@owner_required
def remove_member_tag_api(group_id, user_id, tag_name):
    """删除成员的标签"""
    db.remove_member_tag(group_id, user_id, tag_name)
    return jsonify({'success': True, 'message': '标签已删除'})


# ==================== 配置管理 API ====================

@app.route('/api/config', methods=['GET'])
@login_required
def get_config():
    """获取所有配置"""
    configs = db.get_all_configs()
    return jsonify({'success': True, 'data': configs})


@app.route('/api/config/<key>', methods=['PUT'])
@login_required
@owner_required
def update_config(key):
    """更新配置"""
    data = request.get_json()
    value = data.get('value')
    
    if value is None:
        return jsonify({'success': False, 'error': '配置值不能为空'}), 400
    
    db.set_config(key, value)
    return jsonify({'success': True, 'message': '配置更新成功'})


# ==================== 日志 API ====================

@app.route('/api/logs', methods=['GET'])
@login_required
def get_logs():
    """获取登录日志"""
    limit = request.args.get('limit', 100, type=int)
    logs = db.get_login_logs(limit=limit)
    return jsonify({'success': True, 'data': logs})


# ==================== 页面路由 ====================

@app.route('/members')
@login_required
def members_page():
    """成员管理页面"""
    return render_template('members.html', is_owner=(session.get('user_id') == OWNER_ID))


@app.route('/config')
@login_required
def config_page():
    """配置管理页面"""
    return render_template('config.html', is_owner=(session.get('user_id') == OWNER_ID))


@app.route('/logs')
@login_required
def logs_page():
    """日志查看页面"""
    return render_template('logs.html', is_owner=(session.get('user_id') == OWNER_ID))


# ==================== 主程序 ====================

def main():
    """启动Web服务"""
    logger.info(f"Starting web admin on port {WEB_PORT}")
    app.run(host='0.0.0.0', port=WEB_PORT, debug=False)


if __name__ == '__main__':
    main()
