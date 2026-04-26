"""
AI 对话网站 - 可嵌入版本
支持 MiniMax-M2.7 模型、知识库问答和数据库查询
"""
import os
import re
import json
from flask import Flask, request, jsonify, render_template_string
from datetime import datetime

from minimax_client import MiniMaxClient, get_client
from knowledge_base import get_knowledge_base
from db_manager import get_database
from config import MINIMAX_MODEL, DEFAULT_TEMPERATURE, DEFAULT_MAX_TOKENS

app = Flask(__name__)

# ========== 配置 ==========
from config import MINIMAX_API_KEY
API_KEY = MINIMAX_API_KEY
MODEL = MINIMAX_MODEL
USE_KNOWLEDGE_BASE = True  # 是否启用知识库
USE_DATABASE = True  # 是否启用数据库查询

# ========== 数据库Schema缓存 ==========
_db_schema_sql = None


def get_db_schema():
    """获取数据库Schema描述（只获取一次）"""
    global _db_schema_sql
    if _db_schema_sql is None:
        db = get_database()
        _db_schema_sql = db.get_schema_sql()
    return _db_schema_sql


def extract_sql_from_response(text: str) -> str:
    """从AI回复中提取SQL语句"""
    # 尝试提取 ```sql ... ``` 或 ``` ... ``` 中的SQL
    patterns = [
        r'```sql\s*(.*?)\s*```',
        r'```\s*(SELECT.*?)\s*```',
        r'(SELECT\s+\*?\s*FROM\s+\w+.*?;?)',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if match:
            sql = match.group(1).strip()
            # 去掉末尾的分号如果有
            sql = sql.rstrip(';')
            # 简单验证是否是SELECT语句
            if sql.upper().startswith('SELECT'):
                return sql
    return ""


def query_database(user_message: str) -> tuple:
    """
    根据用户问题查询数据库

    Returns:
        (sql_query, results, error_message)
    """
    db = get_database()
    schema = get_db_schema()

    # 构造SQL生成提示
    sql_gen_prompt = f"""{schema}

用户问题: {user_message}

请分析用户问题，判断需要查询哪些表和字段来回答。

要求：
1. 只生成一条SELECT查询语句，不要多条
2. 使用标准的SQLite语法
3. 确保SQL语法正确
4. 列名使用实际数据库列名

请生成SQL语句（只输出SQL，不要其他解释）："""

    client = MiniMaxClient(api_key=API_KEY, model=MODEL)
    result = client.chat(
        messages=[{"role": "user", "content": sql_gen_prompt}],
        temperature=0.1,  # 低温度以获得稳定的SQL
        max_tokens=500
    )

    sql_query = extract_sql_from_response(result.get("content", ""))

    if not sql_query:
        return "", [], "无法生成有效的SQL查询"

    try:
        results = db.execute_query(sql_query)
        return sql_query, results, ""
    except Exception as e:
        return sql_query, [], f"SQL执行错误: {str(e)}"

# ========== 对话历史（内存存储，生产环境建议用 Redis） ==========
conversation_histories = {}

# ========== 允许 iframe 嵌入 ==========
@app.after_request
def allow_iframe(response):
    response.headers.pop('X-Frame-Options', None)
    response.headers.pop('Content-Security-Policy', None)
    return response

# ========== HTML 模板 ==========
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>无人机管理智能助手</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            min-height: 100vh;
            width: 100%;
            display: flex;
        }
        .main-container {
            display: flex;
            width: 100%;
            height: 100vh;
        }
        .chat-container {
            flex: 1;
            background: #fff;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        .chat-header {
            background: linear-gradient(135deg, #00c6fb 0%, #005bea 100%);
            color: white;
            padding: 20px;
            text-align: center;
        }
        .chat-header h1 { font-size: 1.5rem; margin-bottom: 5px; }
        .chat-header p { font-size: 0.85rem; opacity: 0.9; }
        .chat-messages {
            flex: 1;
            overflow-y: auto;
            padding: 20px;
            background: #f5f7fa;
        }
        .message {
            margin-bottom: 15px;
            display: flex;
            align-items: flex-start;
        }
        .message.user { justify-content: flex-end; }
        .message.assistant { justify-content: flex-start; }
        .message-content {
            max-width: 75%;
            padding: 12px 16px;
            border-radius: 15px;
            line-height: 1.5;
            word-wrap: break-word;
        }
        .message.user .message-content {
            background: linear-gradient(135deg, #00c6fb 0%, #005bea 100%);
            color: white;
            border-bottom-right-radius: 3px;
        }
        .message.assistant .message-content {
            background: white;
            color: #333;
            border-bottom-left-radius: 3px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .message-time {
            font-size: 0.7rem;
            color: #999;
            margin-top: 5px;
            text-align: right;
        }
        .message.user .message-time { text-align: right; }
        .message.assistant .message-time { text-align: left; }
        .chat-input-area {
            padding: 15px 20px;
            background: white;
            border-top: 1px solid #eee;
            display: flex;
            gap: 10px;
        }
        .chat-input {
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #e0e0e0;
            border-radius: 25px;
            font-size: 1rem;
            outline: none;
            transition: border-color 0.3s;
        }
        .chat-input:focus { border-color: #00c6fb; }
        .send-btn {
            padding: 12px 24px;
            background: linear-gradient(135deg, #00c6fb 0%, #005bea 100%);
            color: white;
            border: none;
            border-radius: 25px;
            font-size: 1rem;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .send-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 86, 234, 0.4);
        }
        .send-btn:active { transform: translateY(0); }
        .send-btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }
        .loading {
            display: inline-block;
            width: 20px;
            height: 20px;
            border: 2px solid #fff;
            border-radius: 50%;
            border-top-color: transparent;
            animation: spin 1s linear infinite;
        }
        @keyframes spin { to { transform: rotate(360deg); } }
        .knowledge-tag {
            display: inline-block;
            background: #e8f4ff;
            color: #005bea;
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 0.75rem;
            margin-bottom: 8px;
        }
        .clear-btn {
            padding: 8px 16px;
            background: #f5f5f5;
            color: #666;
            border: none;
            border-radius: 20px;
            font-size: 0.85rem;
            cursor: pointer;
            margin-left: 10px;
        }
        .clear-btn:hover { background: #e0e0e0; }
        .status-bar {
            font-size: 0.75rem;
            color: #999;
            text-align: center;
            padding: 5px;
        }
        .knowledge-enabled { color: #52c41a; }
        .think-block {
            background: linear-gradient(135deg, #fff3e0 0%, #ffe0b2 100%);
            color: #e65100;
            font-size: 0.8rem;
            padding: 10px 14px;
            border-radius: 8px;
            margin-bottom: 12px;
            border-left: 4px solid #ff9800;
            font-family: "Georgia", serif;
            line-height: 1.6;
        }
        .think-block::before {
            content: "🧠 思考过程 ";
            font-weight: bold;
            font-style: normal;
            display: block;
            margin-bottom: 4px;
            font-size: 0.75rem;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .message-content .response-text {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            line-height: 1.7;
        }
        .intro-text {
            background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
            padding: 12px 16px;
            border-radius: 12px;
            color: #1565c0;
            font-weight: 500;
            border: 1px solid #90caf9;
        }
        /* 右侧常见问题栏 */
        .sidebar {
            width: 320px;
            background: white;
            border-left: 1px solid #e0e0e0;
            display: flex;
            flex-direction: column;
            transition: width 0.3s, opacity 0.3s;
            overflow: hidden;
        }
        .sidebar.collapsed {
            width: 0;
            opacity: 0;
            border: none;
        }
        .sidebar-header {
            background: linear-gradient(135deg, #00c6fb 0%, #005bea 100%);
            color: white;
            padding: 15px;
            font-weight: bold;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .sidebar-toggle {
            background: rgba(255,255,255,0.2);
            border: none;
            color: white;
            width: 28px;
            height: 28px;
            border-radius: 50%;
            cursor: pointer;
            font-size: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .sidebar-toggle:hover { background: rgba(255,255,255,0.3); }
        .sidebar-content {
            flex: 1;
            overflow-y: auto;
            padding: 15px;
        }
        .faq-title {
            font-size: 0.9rem;
            color: #005bea;
            margin-bottom: 12px;
            padding-bottom: 8px;
            border-bottom: 2px solid #e8f4ff;
            font-weight: bold;
        }
        .faq-item {
            background: #f8fbff;
            border: 1px solid #e0e7ff;
            border-radius: 10px;
            padding: 12px;
            margin-bottom: 10px;
            cursor: pointer;
            transition: all 0.2s;
        }
        .faq-item:hover {
            background: linear-gradient(135deg, #e8f4ff 0%, #d4ecff 100%);
            border-color: #00c6fb;
            transform: translateX(3px);
        }
        .faq-question {
            font-size: 0.85rem;
            color: #333;
            font-weight: 500;
            margin-bottom: 6px;
        }
        .faq-hint {
            font-size: 0.75rem;
            color: #888;
        }
        .sidebar.collapsed + .toggle-btn {
            left: 10px;
        }
        .toggle-btn {
            position: fixed;
            top: 80px;
            right: 10px;
            width: 36px;
            height: 36px;
            background: linear-gradient(135deg, #00c6fb 0%, #005bea 100%);
            color: white;
            border: none;
            border-radius: 50%;
            cursor: pointer;
            font-size: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 2px 10px rgba(0, 86, 234, 0.3);
            z-index: 100;
            transition: right 0.3s;
        }
        .toggle-btn:hover {
            transform: scale(1.1);
        }
    </style>
</head>
<body>
    <div class="main-container">
        <div class="chat-container">
            <div class="chat-header">
                <h1>🚁 无人机管理智能助手</h1>
                <p>基于 MiniMax-M2.7 模型 | <span id="kbStatus" class="knowledge-enabled">无人机知识库已启用</span></p>
            </div>
            <div class="chat-messages" id="messages">
                <div class="message assistant">
                    <div class="message-content">
                        <div class="knowledge-tag">🤖 AI 助手</div>
                        <div class="intro-text">您好！我是无人机管理智能助手，可以帮您查询无人机档案、飞手资质、飞行任务、维修保养等相关问题。系统当前管理7架无人机、6名飞手、8个飞行任务。请问有什么可以帮助您的？</div>
                    </div>
                </div>
            </div>
            <div class="status-bar">MiniMax-M2.7 | 知识库: {{ '开启' if use_kb else '关闭' }} | 数据库: {{ '开启' if use_db else '关闭' }}</div>
            <div class="chat-input-area">
                <input type="text" class="chat-input" id="userInput" placeholder="输入您的问题..." onkeypress="handleKeyPress(event)">
                <button class="send-btn" id="sendBtn" onclick="sendMessage()">发送</button>
                <button class="clear-btn" onclick="clearHistory()">清空</button>
            </div>
        </div>
        <div class="sidebar" id="sidebar">
            <div class="sidebar-header">
                <span>📋 常见问题</span>
                <button class="sidebar-toggle" onclick="toggleSidebar()">×</button>
            </div>
            <div class="sidebar-content">
                <div class="faq-title">无人机档案</div>
                <div class="faq-item" onclick="askQuestion('无人机有哪些品牌型号')">
                    <div class="faq-question">无人机有哪些品牌型号</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('无人机档案信息有哪些')">
                    <div class="faq-question">无人机档案信息有哪些</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('无人机状态有哪些')">
                    <div class="faq-question">无人机状态有哪些</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('植保一号的作业记录')">
                    <div class="faq-question">植保一号的作业记录</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>

                <div class="faq-title">飞手管理</div>
                <div class="faq-item" onclick="askQuestion('飞手有哪些，各自的资质是什么')">
                    <div class="faq-question">飞手有哪些，资质如何</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('哪些飞手证书即将过期')">
                    <div class="faq-question">哪些飞手证书即将过期</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('张宇飞的飞行时长和架次')">
                    <div class="faq-question">张宇飞的飞行时长</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('赵大鹏的飞行时长是多少')">
                    <div class="faq-question">赵大鹏的飞行时长</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>

                <div class="faq-title">飞行任务</div>
                <div class="faq-item" onclick="askQuestion('有哪些飞行任务，任务类型是什么')">
                    <div class="faq-question">有哪些飞行任务</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('任务审批状态有哪些')">
                    <div class="faq-question">任务审批状态有哪些</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('飞行区域和空域有什么规定')">
                    <div class="faq-question">飞行区域有什么规定</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>

                <div class="faq-title">维修保养</div>
                <div class="faq-item" onclick="askQuestion('维修保养记录有哪些')">
                    <div class="faq-question">维修保养记录有哪些</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('测绘专机的维修情况')">
                    <div class="faq-question">测绘专机的维修情况</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
                <div class="faq-item" onclick="askQuestion('哪些无人机需要近期保养')">
                    <div class="faq-question">哪些无人机需要保养</div>
                    <div class="faq-hint">点击发送 →</div>
                </div>
            </div>
        </div>
    </div>
    <button class="toggle-btn" id="toggleBtn" onclick="toggleSidebar()">☰</button>

    <script>
        let conversationId = '{{ session_id }}';
        let isLoading = false;
        let sidebarOpen = true;

        function toggleSidebar() {
            const sidebar = document.getElementById('sidebar');
            const toggleBtn = document.getElementById('toggleBtn');
            sidebarOpen = !sidebarOpen;
            if (sidebarOpen) {
                sidebar.classList.remove('collapsed');
                toggleBtn.style.right = '330px';
            } else {
                sidebar.classList.add('collapsed');
                toggleBtn.style.right = '10px';
            }
        }

        function askQuestion(question) {
            document.getElementById('userInput').value = question;
            sendMessage();
        }

        function handleKeyPress(event) {
            if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                sendMessage();
            }
        }

        async function sendMessage() {
            if (isLoading) return;

            const input = document.getElementById('userInput');
            const message = input.value.trim();

            if (!message) return;

            appendMessage('user', message);
            input.value = '';
            setLoading(true);

            try {
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        message: message,
                        session_id: conversationId
                    })
                });

                const data = await response.json();

                if (data.success) {
                    appendMessage('assistant', data.response, data.think, data.used_knowledge);
                } else {
                    appendMessage('assistant', '抱歉，发生了错误：' + data.error);
                }
            } catch (error) {
                appendMessage('assistant', '网络错误，请稍后重试');
            } finally {
                setLoading(false);
            }
        }

        function appendMessage(role, content, think = '', usedKnowledge = false) {
            const messagesDiv = document.getElementById('messages');
            const time = new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });

            let tag = '';
            if (role === 'assistant' && usedKnowledge) {
                tag = '<div class="knowledge-tag">📚 知识库检索</div>';
            } else if (role === 'assistant') {
                tag = '<div class="knowledge-tag">🤖 AI 助手</div>';
            }

            const thinkHtml = think ? `<div class="think-block">${escapeHtml(think)}</div>` : '';

            const html = `
                <div class="message ${role}">
                    <div class="message-content">
                        ${tag}
                        ${thinkHtml}
                        <div class="response-text">${escapeHtml(content)}</div>
                    </div>
                </div>
                <div class="message-time">${time}</div>
            `;

            messagesDiv.insertAdjacentHTML('beforeend', html);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML.replace(/\\n/g, '<br>');
        }

        function setLoading(loading) {
            isLoading = loading;
            const btn = document.getElementById('sendBtn');
            if (loading) {
                btn.innerHTML = '<span class="loading"></span>';
                btn.disabled = true;
            } else {
                btn.innerHTML = '发送';
                btn.disabled = false;
            }
        }

        function clearHistory() {
            if (!confirm('确定要清空所有对话记录吗？')) return;

            fetch('/api/clear', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ session_id: conversationId })
            });

            document.getElementById('messages').innerHTML = `
                <div class="message assistant">
                    <div class="message-content">
                        <div class="knowledge-tag">🤖 AI 助手</div>
                        <div>对话已清空，请问有什么可以帮助您的？</div>
                    </div>
                </div>
            `;
        }
    </script>
</body>
</html>
'''

# ========== API 路由 ==========

@app.route('/')
def index():
    """主页"""
    import uuid
    session_id = str(uuid.uuid4())
    return render_template_string(
        HTML_TEMPLATE,
        session_id=session_id,
        use_kb=USE_KNOWLEDGE_BASE,
        use_db=USE_DATABASE
    )

@app.route('/api/chat', methods=['POST'])
def chat():
    """处理对话请求"""
    data = request.get_json()
    user_message = data.get('message', '').strip()
    session_id = data.get('session_id', 'default')

    if not user_message:
        return jsonify({'success': False, 'error': '消息不能为空'})

    # 初始化对话历史
    if session_id not in conversation_histories:
        conversation_histories[session_id] = []

    # 构建消息列表
    messages = []

    # 系统提示词
    system_prompt = "你是一个专业的无人机管理智能助手，专注于回答无人机档案、飞手管理、飞行记录、维修保养等相关问题。请用简洁、专业的方式回答。"

    # 知识库上下文
    used_knowledge = False
    if USE_KNOWLEDGE_BASE:
        kb = get_knowledge_base()
        knowledge_context = kb.get_relevant_context(user_message)
        if knowledge_context:
            system_prompt += f"\n\n{knowledge_context}"
            used_knowledge = True

    # 数据库查询
    db_results = []
    db_query_info = ""
    if USE_DATABASE:
        sql_query, results, error = query_database(user_message)
        if results:
            db_results = results
            db_query_info = f"\n\n【数据库查询结果】\nSQL: {sql_query}\n结果: {json.dumps(results, ensure_ascii=False, indent=2)}"
            system_prompt += db_query_info
            used_knowledge = True
        elif error:
            db_query_info = f"\n\n【数据库查询】{error}"

    messages.append({"role": "system", "content": system_prompt})

    # 添加历史对话
    for msg in conversation_histories[session_id][-10:]:  # 保留最近10条
        messages.append({"role": msg["role"], "content": msg["content"]})

    # 添加当前用户消息
    messages.append({"role": "user", "content": user_message})

    # 调用 API
    client = MiniMaxClient(api_key=API_KEY, model=MODEL)
    result = client.chat(
        messages=messages,
        temperature=DEFAULT_TEMPERATURE,
        max_tokens=DEFAULT_MAX_TOKENS
    )

    # 提取 think 和 content
    think = result.get("think", "")
    content = result.get("content", "")

    # 如果有数据库查询但在最终回复中没用到，在think中显示
    if db_query_info and "数据库" not in content[:50]:
        if think:
            think += db_query_info
        else:
            think = "【自动数据库查询】" + db_query_info

    # 保存对话历史
    conversation_histories[session_id].append(
        {"role": "user", "content": user_message}
    )
    conversation_histories[session_id].append(
        {"role": "assistant", "content": content}
    )

    return jsonify({
        'success': True,
        'response': content,
        'think': think,
        'used_knowledge': used_knowledge
    })

@app.route('/api/clear', methods=['POST'])
def clear_history():
    """清空对话历史"""
    data = request.get_json()
    session_id = data.get('session_id', 'default')

    if session_id in conversation_histories:
        conversation_histories[session_id] = []

    return jsonify({'success': True})

@app.route('/api/health', methods=['GET'])
def health():
    """健康检查"""
    return jsonify({'status': 'ok', 'model': MODEL})

# ========== 启动 ==========
if __name__ == '__main__':
    print(f"启动 AI 对话服务...")
    print(f"模型: {MODEL}")
    print(f"知识库: {'启用' if USE_KNOWLEDGE_BASE else '禁用'}")
    print(f"访问地址: http://127.0.0.1:6789")
    app.run(host='127.0.0.1', port=6789, debug=True)
