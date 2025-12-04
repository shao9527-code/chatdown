import sqlite3
import datetime

class Database:
    def __init__(self, db_name='chatroom.db'):
        self.db_name = db_name
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.init_tables()

    def init_tables(self):
        # 创建用户表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 创建消息表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                content TEXT NOT NULL,
                message_type TEXT DEFAULT 'text',  -- text, emoji, command
                command_type TEXT DEFAULT NULL,     -- movie, weather, news, music, ai
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 创建服务器表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS servers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                url TEXT NOT NULL,
                is_default INTEGER DEFAULT 0
            )
        ''')

        # 插入默认服务器数据
        self.cursor.execute('SELECT COUNT(*) FROM servers')
        if self.cursor.fetchone()[0] == 0:
            self.cursor.execute('''
                INSERT INTO servers (name, url, is_default) VALUES
                ('本地服务器', 'ws://localhost:8888/ws', 1)
            ''')

        self.conn.commit()

    def add_user(self, username, password):
        try:
            self.cursor.execute(
                'INSERT INTO users (username, password) VALUES (?, ?)',
                (username, password)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_user(self, username):
        self.cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        return self.cursor.fetchone()

    def add_message(self, sender, content, message_type='text', command_type=None):
        self.cursor.execute(
            'INSERT INTO messages (sender, content, message_type, command_type) VALUES (?, ?, ?, ?)',
            (sender, content, message_type, command_type)
        )
        self.conn.commit()

    def get_messages(self, limit=100):
        self.cursor.execute(
            'SELECT * FROM messages ORDER BY created_at DESC LIMIT ?',
            (limit,)
        )
        return reversed(self.cursor.fetchall())  # 返回按时间正序的消息

    def get_servers(self):
        self.cursor.execute('SELECT * FROM servers ORDER BY is_default DESC, id ASC')
        return self.cursor.fetchall()

    def close(self):
        self.conn.close()
