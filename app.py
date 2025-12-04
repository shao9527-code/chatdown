from flask import Flask, render_template, request, redirect, url_for, session
from flask_socketio import SocketIO, emit, join_room, leave_room
import json
import requests
from database import Database

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
socketio = SocketIO(app, cors_allowed_origins="*")

# 数据库实例
db = Database()

# 在线用户列表
online_users = set()

# AI配置
AI_API_KEY = "sk-pjhwrkykrdzimpyjhxsiajngseiuexvvwswhfsqbttuzmbwq"
AI_MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"
AI_API_URL = "https://api.siliconflow.cn/v1/chat/completions"

@app.route('/')
def login():
    servers = db.get_servers()
    return render_template('login.html', servers=servers)

@app.route('/login', methods=['POST'])
def do_login():
    username = request.form['username']
    server = request.form['server']
    
    # 检查用户名是否已存在
    if username in online_users:
        servers = db.get_servers()
        return render_template('login.html', servers=servers, error='用户名已存在')
    
    session['username'] = username
    session['server'] = server
    # 登录成功后立即添加到在线用户列表
    online_users.add(username)
    return redirect(url_for('chat'))

@app.route('/chat')
def chat():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    username = session['username']
    messages = db.get_messages()
    return render_template('chat.html', username=username, online_users=list(online_users), messages=messages)

@app.route('/logout')
def logout():
    if 'username' in session:
        username = session['username']
        if username in online_users:
            online_users.remove(username)
            socketio.emit('user_leave', {'username': username}, broadcast=True)
        session.pop('username')
    return redirect(url_for('login'))

@socketio.on('connect')
def handle_connect():
    if 'username' in session:
        username = session['username']
        # 确保用户已添加到在线列表
        if username not in online_users:
            online_users.add(username)
        emit('user_join', {'username': username}, broadcast=True)
        # 向所有客户端广播在线用户列表
        emit('online_users', list(online_users), broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    if 'username' in session:
        username = session['username']
        if username in online_users:
            online_users.remove(username)
            emit('user_leave', {'username': username}, broadcast=True)
            emit('online_users', list(online_users), broadcast=True)

@socketio.on('message')
def handle_message(data):
    if 'username' not in session:
        return
    
    username = session['username']
    content = data['content']
    print(f"收到来自 {username} 的消息: {content}")
    
    # 处理不同类型的消息
    if content.startswith('@电影'):
        # 处理电影命令
        parts = content.split(' ', 1)
        if len(parts) > 1:
            movie_url = parts[1].strip()
            if movie_url:
                # 生成解析后的电影播放地址
                parsed_url = f"https://jx.m3u8.tv/jiexi/?url={movie_url}"
                message = {
                    'type': 'command',
                    'command_type': 'movie',
                    'sender': username,
                    'content': parsed_url,
                    'original_url': movie_url
                }
                # 保存消息到数据库
                db.add_message(username, parsed_url, 'command', 'movie')
                emit('message', message, broadcast=True)
    elif content.startswith('@川小农'):
        # 处理AI命令
        parts = content.split(' ', 1)
        user_query = parts[1].strip() if len(parts) > 1 else ''
        
        # 生成AI回复
        ai_response = get_ai_response(user_query)
        
        message = {
            'type': 'command',
            'command_type': 'ai',
            'sender': '川小农',
            'content': ai_response
        }
        # 保存消息到数据库
        db.add_message('川小农', ai_response, 'command', 'ai')
        emit('message', message, broadcast=True)
    else:
        # 普通文本消息
        message = {
            'type': 'text',
            'sender': username,
            'content': content
        }
        # 保存消息到数据库
        db.add_message(username, content, 'text')
        emit('message', message, broadcast=True)

def get_ai_response(user_query):
    """调用AI大模型获取回复"""
    try:
        # 构建系统提示词
        system_prompt = {
            "role": "system",
            "content": """
            角色：四川农业大学的AI小助手，小名叫小花
            姓名：川小农
            性别：女
            功能：
            --接收用户提问，回答与四川农业大学有关的问题
            --接收用户指令，生成七言风格的古诗
            --接收用户要求，生成学校的通知，参考格式如下：
            关于xxxx的通知
            全校师生：
                通知主要内容。。。。。。
                落款。。。。。。
            限定：
            --每次在回答问题之前，都先回复一个可爱的表情包，并输出"小花知道了"
            --如果用户没有提问或者要求，只介绍自己的名字和角色，不介绍自己的功能
            --如果用户发送的内容超过了功能范围，则回复：滚一边去
            --如果用户在发送的内容中问了其他学校的信息，必须鄙视他并发送一个垃圾的表情包
            """
        }
        
        # 构建用户消息
        user_message = {
            "role": "user",
            "content": user_query
        }
        
        # 发送请求到AI API
        headers = {
            "Authorization": f"Bearer {AI_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": AI_MODEL_NAME,
            "messages": [system_prompt, user_message]
        }
        
        response = requests.post(AI_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        
        # 解析AI回复
        ai_response = response.json()['choices'][0]['message']['content']
        return ai_response
        
    except Exception as e:
        return f"小花暂时无法回答你的问题，请稍后再试。错误：{str(e)}"

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=8000, debug=True)
