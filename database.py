"""
Telegram群成员标签机器人 - 数据库模型
"""
import sqlite3
import json
from datetime import datetime
from contextlib import contextmanager
from config import DATABASE_PATH, DEFAULT_CONFIG


class Database:
    def __init__(self, db_path=DATABASE_PATH):
        self.db_path = db_path
        self.init_db()
    
    @contextmanager
    def get_conn(self):
        """获取数据库连接上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def init_db(self):
        """初始化数据库表结构"""
        with self.get_conn() as conn:
            cursor = conn.cursor()
            
            # 授权群表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS authorized_groups (
                    group_id INTEGER PRIMARY KEY,
                    group_name TEXT,
                    authorized_by INTEGER,
                    authorized_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 预设标签表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS preset_tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tag_name TEXT UNIQUE NOT NULL,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 成员标签表（仅本群有效）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS member_tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    group_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    tag_name TEXT NOT NULL,
                    tagged_by INTEGER,
                    tagged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(group_id, user_id, tag_name)
                )
            ''')
            
            # 登录Token表（用于Web后台登录验证）
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS login_tokens (
                    token TEXT PRIMARY KEY,
                    code TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    used BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL
                )
            ''')
            
            # 登录日志表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS login_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    username TEXT,
                    ip_address TEXT,
                    user_agent TEXT,
                    login_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    success BOOLEAN
                )
            ''')
            
            # 机器人配置表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS bot_config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 初始化默认配置
            for key, value in DEFAULT_CONFIG.items():
                cursor.execute('''
                    INSERT OR IGNORE INTO bot_config (key, value) VALUES (?, ?)
                ''', (key, json.dumps(value)))
            
            conn.commit()
    
    # ==================== 群管理 ====================
    
    def add_authorized_group(self, group_id, group_name, authorized_by):
        """添加授权群"""
        with self.get_conn() as conn:
            conn.execute('''
                INSERT OR REPLACE INTO authorized_groups (group_id, group_name, authorized_by)
                VALUES (?, ?, ?)
            ''', (group_id, group_name, authorized_by))
    
    def remove_authorized_group(self, group_id):
        """移除授权群"""
        with self.get_conn() as conn:
            conn.execute('DELETE FROM authorized_groups WHERE group_id = ?', (group_id,))
    
    def is_group_authorized(self, group_id):
        """检查群是否已授权"""
        with self.get_conn() as conn:
            cursor = conn.execute(
                'SELECT 1 FROM authorized_groups WHERE group_id = ?', (group_id,)
            )
            return cursor.fetchone() is not None
    
    def get_authorized_groups(self):
        """获取所有授权群列表"""
        with self.get_conn() as conn:
            cursor = conn.execute('''
                SELECT group_id, group_name, authorized_by, authorized_at 
                FROM authorized_groups 
                ORDER BY authorized_at DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 预设标签管理 ====================
    
    def add_preset_tag(self, tag_name, created_by):
        """添加预设标签"""
        with self.get_conn() as conn:
            try:
                conn.execute('''
                    INSERT INTO preset_tags (tag_name, created_by)
                    VALUES (?, ?)
                ''', (tag_name, created_by))
                return True
            except sqlite3.IntegrityError:
                return False
    
    def remove_preset_tag(self, tag_name):
        """删除预设标签（同时删除所有相关标记）"""
        with self.get_conn() as conn:
            # 删除相关成员标记
            conn.execute('DELETE FROM member_tags WHERE tag_name = ?', (tag_name,))
            # 删除预设标签
            conn.execute('DELETE FROM preset_tags WHERE tag_name = ?', (tag_name,))
    
    def get_preset_tags(self):
        """获取所有预设标签"""
        with self.get_conn() as conn:
            cursor = conn.execute('''
                SELECT tag_name, created_by, created_at 
                FROM preset_tags 
                ORDER BY created_at DESC
            ''')
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 成员标签管理 ====================
    
    def add_member_tag(self, group_id, user_id, username, first_name, last_name, 
                       tag_name, tagged_by):
        """给成员打标签"""
        with self.get_conn() as conn:
            try:
                conn.execute('''
                    INSERT INTO member_tags 
                    (group_id, user_id, username, first_name, last_name, tag_name, tagged_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (group_id, user_id, username, first_name, last_name, tag_name, tagged_by))
                return True
            except sqlite3.IntegrityError:
                return False
    
    def remove_member_tag(self, group_id, user_id, tag_name):
        """移除成员的标签"""
        with self.get_conn() as conn:
            conn.execute('''
                DELETE FROM member_tags 
                WHERE group_id = ? AND user_id = ? AND tag_name = ?
            ''', (group_id, user_id, tag_name))
    
    def get_member_tags(self, group_id, user_id):
        """获取某成员的所有标签"""
        with self.get_conn() as conn:
            cursor = conn.execute('''
                SELECT tag_name, tagged_by, tagged_at 
                FROM member_tags 
                WHERE group_id = ? AND user_id = ?
                ORDER BY tagged_at DESC
            ''', (group_id, user_id))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_group_tagged_members(self, group_id, tag_name=None, search=None):
        """获取群内所有被标记的成员，支持按标签和用户名搜索"""
        with self.get_conn() as conn:
            query = '''
                SELECT DISTINCT user_id, username, first_name, last_name,
                       GROUP_CONCAT(tag_name) as tags,
                       MAX(tagged_at) as last_tagged
                FROM member_tags 
                WHERE group_id = ?
            '''
            params = [group_id]
            
            if tag_name:
                query += ' AND tag_name = ?'
                params.append(tag_name)
            
            if search:
                query += ''' AND (username LIKE ? OR first_name LIKE ? OR last_name LIKE ?)'''
                search_pattern = f'%{search}%'
                params.extend([search_pattern, search_pattern, search_pattern])
            
            query += ' GROUP BY user_id ORDER BY last_tagged DESC'
            
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_group_tag_stats(self, group_id):
        """获取群内标签统计"""
        with self.get_conn() as conn:
            cursor = conn.execute('''
                SELECT tag_name, COUNT(DISTINCT user_id) as count
                FROM member_tags 
                WHERE group_id = ?
                GROUP BY tag_name
                ORDER BY count DESC
            ''', (group_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_all_tagged_members(self, search=None, tag_name=None, group_id=None):
        """获取所有被标记的成员（用于Web后台），支持搜索"""
        with self.get_conn() as conn:
            query = '''
                SELECT mt.group_id, ag.group_name, mt.user_id, mt.username, 
                       mt.first_name, mt.last_name, mt.tag_name, mt.tagged_at
                FROM member_tags mt
                LEFT JOIN authorized_groups ag ON mt.group_id = ag.group_id
                WHERE 1=1
            '''
            params = []
            
            if search:
                query += ''' AND (mt.username LIKE ? OR mt.first_name LIKE ? OR mt.last_name LIKE ?)'''
                search_pattern = f'%{search}%'
                params.extend([search_pattern, search_pattern, search_pattern])
            
            if tag_name:
                query += ' AND mt.tag_name = ?'
                params.append(tag_name)
            
            if group_id:
                query += ' AND mt.group_id = ?'
                params.append(group_id)
            
            query += ' ORDER BY mt.tagged_at DESC LIMIT 1000'
            
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 登录Token管理 ====================
    
    def create_login_token(self, token, code, user_id, username, expires_at):
        """创建登录Token"""
        with self.get_conn() as conn:
            conn.execute('''
                INSERT INTO login_tokens (token, code, user_id, username, expires_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (token, code, user_id, username, expires_at))
    
    def verify_login_code(self, token, code):
        """验证登录Token和验证码"""
        with self.get_conn() as conn:
            # 先检查Token是否存在且未使用且未过期
            cursor = conn.execute('''
                SELECT user_id, username, code, used, expires_at 
                FROM login_tokens 
                WHERE token = ?
            ''', (token,))
            row = cursor.fetchone()
            
            if not row:
                return None, "无效的登录链接"
            
            if row['used']:
                return None, "该登录链接已使用"
            
            if datetime.now() > datetime.fromisoformat(row['expires_at']):
                return None, "登录链接已过期"
            
            if row['code'] != code:
                return None, "验证码错误"
            
            # 验证成功，标记为已使用
            conn.execute('UPDATE login_tokens SET used = 1 WHERE token = ?', (token,))
            
            return {
                'user_id': row['user_id'],
                'username': row['username']
            }, None
    
    # ==================== 登录日志 ====================
    
    def add_login_log(self, user_id, username, ip_address, user_agent, success):
        """添加登录日志"""
        with self.get_conn() as conn:
            conn.execute('''
                INSERT INTO login_logs (user_id, username, ip_address, user_agent, success)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, username, ip_address, user_agent, success))
    
    def get_login_logs(self, limit=100):
        """获取登录日志"""
        with self.get_conn() as conn:
            cursor = conn.execute('''
                SELECT user_id, username, ip_address, login_at, success
                FROM login_logs
                ORDER BY login_at DESC
                LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    # ==================== 机器人配置 ====================
    
    def get_config(self, key=None):
        """获取配置项"""
        with self.get_conn() as conn:
            if key:
                cursor = conn.execute('SELECT value FROM bot_config WHERE key = ?', (key,))
                row = cursor.fetchone()
                return json.loads(row['value']) if row else DEFAULT_CONFIG.get(key)
            else:
                cursor = conn.execute('SELECT key, value FROM bot_config')
                return {row['key']: json.loads(row['value']) for row in cursor.fetchall()}
    
    def set_config(self, key, value):
        """设置配置项"""
        with self.get_conn() as conn:
            conn.execute('''
                INSERT OR REPLACE INTO bot_config (key, value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            ''', (key, json.dumps(value)))
    
    def get_all_configs(self):
        """获取所有配置（用于Web后台显示）"""
        with self.get_conn() as conn:
            cursor = conn.execute('SELECT key, value, updated_at FROM bot_config')
            result = []
            for row in cursor.fetchall():
                result.append({
                    'key': row['key'],
                    'value': json.loads(row['value']),
                    'updated_at': row['updated_at']
                })
            return result


# 全局数据库实例
db = Database()
