from flask import Flask, request, jsonify, send_from_directory, Response, stream_with_context
from flask_cors import CORS
import sqlite3
import os
import time
import json
from werkzeug.utils import secure_filename
from datetime import datetime

from .config import Config
from .utils.deepseek_api import DeepSeekAPI
from .utils.doc_parser import DocParser

# 初始化Flask应用
app = Flask(__name__)
app.config.from_object(Config)

# 配置CORS
CORS(app, resources={r"/api/*": {"origins": "*"}})

# 初始化数据库
def init_db():
    """初始化数据库表"""
    conn = sqlite3.connect(Config.DATABASE)
    cursor = conn.cursor()
    
    # 创建对话历史表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        doc_id INTEGER,
        FOREIGN KEY (doc_id) REFERENCES uploaded_docs(id)
    )
    ''')
    
    # 创建文档表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS uploaded_docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        file_path TEXT NOT NULL,
        parse_content TEXT NOT NULL,
        upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 新增CSV转Excel日志表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS csv_excel_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        csv_path TEXT NOT NULL,
        excel_path TEXT NOT NULL,
        convert_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    conn.commit()
    conn.close()

# 延迟初始化工具类
deepseek_api = None
doc_parser = None

# 初始化数据库（异步执行）
def init_db_async():
    """异步初始化数据库表"""
    import threading
    def init():
        init_db()
    thread = threading.Thread(target=init, daemon=True)
    thread.start()

# 延迟初始化工具函数
def get_deepseek_api():
    """获取DeepSeekAPI实例，延迟初始化"""
    global deepseek_api
    if deepseek_api is None:
        deepseek_api = DeepSeekAPI(Config.DEEPSEEK_API_KEY)
    return deepseek_api

def get_doc_parser():
    """获取DocParser实例，延迟初始化"""
    global doc_parser
    if doc_parser is None:
        doc_parser = DocParser()
    return doc_parser

# 异步初始化数据库
init_db_async()

# API频率限制
request_counts = {}

# 检查API频率限制
def check_rate_limit(ip):
    """检查API调用频率限制
    
    Args:
        ip: 请求IP地址
        
    Returns:
        bool: True表示允许调用，False表示超过限制
    """
    current_time = time.time()
    
    if ip not in request_counts:
        request_counts[ip] = []
    
    # 清除1分钟前的请求记录
    request_counts[ip] = [t for t in request_counts[ip] if current_time - t < 60]
    
    if len(request_counts[ip]) >= Config.RATE_LIMIT:
        return False
    
    # 记录当前请求时间
    request_counts[ip].append(current_time)
    return True

# 数据库连接装饰器
from functools import wraps

def with_db(func):
    """数据库连接装饰器"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(Config.DATABASE)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            result = func(cursor, conn, *args, **kwargs)
            conn.commit()
            return result
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    return wrapper

# 静态文件服务
@app.route('/')
def index():
    """返回主页面"""
    return send_from_directory('../frontend', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    """返回静态文件"""
    return send_from_directory('../frontend', path)

# API路由

@app.route('/api/chat', methods=['POST'])
@with_db
def chat(cursor, conn):
    """处理对话请求
    
    请求体：
    {
        "conversation_id": "会话ID",
        "message": "用户消息",
        "doc_id": 文档ID（可选）
    }
    
    返回：
    {
        "success": true/false,
        "response": "AI回复",
        "error": "错误信息（可选）"
    }
    """
    # 检查API频率限制
    if not check_rate_limit(request.remote_addr):
        return jsonify({"success": False, "error": "API调用频率过高，请稍后重试"}), 429
    
    try:
        data = request.get_json()
        conversation_id = data.get('conversation_id', '')
        message = data.get('message', '').strip()
        doc_id = data.get('doc_id')
        
        if not conversation_id:
            return jsonify({"success": False, "error": "缺少会话ID"}), 400
        if not message:
            return jsonify({"success": False, "error": "请输入有效消息"}), 400
        
        # 获取文档内容（如果有）
        doc_content = None
        if doc_id:
            cursor.execute("SELECT parse_content FROM uploaded_docs WHERE id = ?", (doc_id,))
            doc = cursor.fetchone()
            if doc:
                doc_content = doc['parse_content']
        
        # 获取对话历史
        cursor.execute("SELECT role, content FROM chat_history WHERE conversation_id = ? ORDER BY create_time", (conversation_id,))
        history = cursor.fetchall()
        
        # 构建对话历史消息
        messages = []
        for msg in history:
            messages.append({
                "role": msg['role'],
                "content": msg['content']
            })
        
        # 添加当前用户消息
        messages.append({
            "role": "user",
            "content": message
        })
        
        # 保存用户消息到数据库
        cursor.execute(
            "INSERT INTO chat_history (conversation_id, role, content, doc_id) VALUES (?, ?, ?, ?)",
            (conversation_id, "user", message, doc_id)
        )
        
        # 调用DeepSeek API生成回复
        ai_response = get_deepseek_api().generate_response(messages, doc_content)
        
        # 保存AI回复到数据库
        cursor.execute(
            "INSERT INTO chat_history (conversation_id, role, content, doc_id) VALUES (?, ?, ?, ?)",
            (conversation_id, "assistant", ai_response, doc_id)
        )
        
        return jsonify({"success": True, "response": ai_response})
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/chat/stream', methods=['POST'])
def chat_stream():
    """处理流式对话请求
    
    请求体：
    {
        "conversation_id": "会话ID",
        "message": "用户消息",
        "doc_id": 文档ID（可选）
    }
    
    返回：
    流式响应，每次返回一个JSON片段
    """
    # 检查API频率限制
    if not check_rate_limit(request.remote_addr):
        return jsonify({"success": False, "error": "API调用频率过高，请稍后重试"}), 429
    
    try:
        data = request.get_json()
        conversation_id = data.get('conversation_id', '')
        message = data.get('message', '').strip()
        doc_id = data.get('doc_id')
        
        if not conversation_id:
            return jsonify({"success": False, "error": "缺少会话ID"}), 400
        if not message:
            return jsonify({"success": False, "error": "请输入有效消息"}), 400
        
        # 获取文档内容（如果有）
        doc_content = None
        if doc_id:
            conn = sqlite3.connect(Config.DATABASE)
            conn.row_factory = sqlite3.Row  # 设置为字典形式返回
            cursor = conn.cursor()
            cursor.execute("SELECT parse_content FROM uploaded_docs WHERE id = ?", (doc_id,))
            doc = cursor.fetchone()
            if doc:
                doc_content = doc['parse_content']
            conn.close()
        
        # 获取对话历史
        conn = sqlite3.connect(Config.DATABASE)
        conn.row_factory = sqlite3.Row  # 设置为字典形式返回
        cursor = conn.cursor()
        cursor.execute("SELECT role, content FROM chat_history WHERE conversation_id = ? ORDER BY create_time", (conversation_id,))
        history = cursor.fetchall()
        conn.close()
        
        # 构建对话历史消息
        messages = []
        for msg in history:
            messages.append({
                "role": msg['role'],
                "content": msg['content']
            })
        
        # 添加当前用户消息
        messages.append({
            "role": "user",
            "content": message
        })
        
        # 保存用户消息到数据库
        conn = sqlite3.connect(Config.DATABASE)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_history (conversation_id, role, content, doc_id) VALUES (?, ?, ?, ?)",
            (conversation_id, "user", message, doc_id)
        )
        conn.commit()
        conn.close()
        
        # 生成AI回复（流式）
        @stream_with_context
        def generate():
            full_response = ""
            try:
                # 调用流式API
                for chunk in get_deepseek_api().generate_stream_response(messages, doc_content):
                    full_response += chunk
                    # 发送JSON格式的片段
                    yield f"data: {json.dumps({'chunk': chunk, 'done': False})}\n\n"
                
                # 保存完整回复到数据库
                conn = sqlite3.connect(Config.DATABASE)
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO chat_history (conversation_id, role, content, doc_id) VALUES (?, ?, ?, ?)",
                    (conversation_id, "assistant", full_response, doc_id)
                )
                conn.commit()
                conn.close()
                
                # 发送结束信号
                yield f"data: {json.dumps({'chunk': '', 'done': True})}\n\n"
            except Exception as e:
                # 发送错误信息
                yield f"data: {json.dumps({'chunk': '', 'done': True, 'error': str(e)})}\n\n"
        
        # 返回流式响应
        return Response(generate(), mimetype='text/event-stream')
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/upload', methods=['POST'])
@with_db
def upload_file(cursor, conn):
    """处理文件上传
    
    返回：
    {
        "success": true/false,
        "file_id": 文件ID,
        "filename": 文件名,
        "error": "错误信息（可选）"
    }
    """
    try:
        # 检查是否有文件上传
        if 'file' not in request.files:
            return jsonify({"success": False, "error": "未选择文件"}), 400
        
        file = request.files['file']
        
        # 检查文件名
        if file.filename == '':
            return jsonify({"success": False, "error": "未选择文件"}), 400
        
        # 检查文件类型
        if not Config.allowed_file(file.filename):
            return jsonify({"success": False, "error": "仅支持.docx格式文件"}), 400
        
        # 保存文件 - 不使用secure_filename，保留原始文件名
        filename = file.filename
        file_path = os.path.join(Config.UPLOAD_FOLDER, filename)
        file.save(file_path)
        
        # 解析文件
        parse_content = get_doc_parser().parse_doc(file_path)
        
        # 保存到数据库
        cursor.execute(
            "INSERT INTO uploaded_docs (filename, file_path, parse_content) VALUES (?, ?, ?)",
            (filename, file_path, parse_content)
        )
        
        file_id = cursor.lastrowid
        
        return jsonify({
            "success": True,
            "file_id": file_id,
            "filename": filename
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/parse-doc', methods=['POST'])
@with_db
def parse_doc(cursor, conn):
    """解析文档
    
    请求体：
    {
        "file_id": 文件ID,
        "extract_type": "full"/"paragraphs",
        "paragraphs": [段落索引列表]（可选）
    }
    
    返回：
    {
        "success": true/false,
        "content": "解析后的内容",
        "error": "错误信息（可选）"
    }
    """
    try:
        data = request.get_json()
        file_id = data.get('file_id')
        extract_type = data.get('extract_type', 'full')
        paragraphs = data.get('paragraphs', [])
        
        if not file_id:
            return jsonify({"success": False, "error": "缺少文件ID"}), 400
        
        # 获取文件信息
        cursor.execute("SELECT file_path FROM uploaded_docs WHERE id = ?", (file_id,))
        doc = cursor.fetchone()
        
        if not doc:
            return jsonify({"success": False, "error": "文件不存在"}), 404
        
        # 解析文档
        content = get_doc_parser().parse_doc(doc['file_path'], extract_type, paragraphs)
        
        return jsonify({"success": True, "content": content})
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/history', methods=['GET', 'DELETE'])
@with_db
def history(cursor, conn):
    """获取或清空对话历史
    
    GET请求：
    参数：conversation_id=会话ID
    返回：{
        "success": true/false,
        "history": [对话历史列表],
        "error": "错误信息（可选）"
    }
    
    DELETE请求：
    参数：conversation_id=会话ID（可选，不提供则清空所有）
    返回：{
        "success": true/false,
        "error": "错误信息（可选）"
    }
    """
    try:
        if request.method == 'GET':
            # 获取对话历史
            conversation_id = request.args.get('conversation_id')
            
            if not conversation_id:
                return jsonify({"success": False, "error": "缺少会话ID"}), 400
            
            cursor.execute(
                "SELECT id, role, content, create_time FROM chat_history WHERE conversation_id = ? ORDER BY create_time",
                (conversation_id,)
            )
            
            history = []
            for msg in cursor.fetchall():
                history.append({
                    "id": msg['id'],
                    "role": msg['role'],
                    "content": msg['content'],
                    "create_time": msg['create_time']
                })
            
            return jsonify({"success": True, "history": history})
        
        elif request.method == 'DELETE':
            # 清空对话历史
            conversation_id = request.args.get('conversation_id')
            
            if conversation_id:
                cursor.execute("DELETE FROM chat_history WHERE conversation_id = ?", (conversation_id,))
            else:
                cursor.execute("DELETE FROM chat_history")
            
            return jsonify({"success": True})
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# CSV转Excel相关API
@app.route('/api/csv-to-excel/select-file', methods=['POST'])
def select_csv_file_api():
    """选择CSV文件API"""
    try:
        from .utils.file_dialog import select_csv_file
        success, result = select_csv_file()  # 接收工具类返回的元组
        if success:
            return jsonify({"success": True, "file_path": result})
        else:
            # 透传“用户取消”的错误信息，供前端判断
            return jsonify({"success": False, "error": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"接口异常：{str(e)}"}), 500

@app.route('/api/csv-to-excel/save-file', methods=['POST'])
def save_excel_file_api():
    """选择Excel保存路径API"""
    try:
        data = request.get_json()
        default_name = data.get('default_name', 'converted')
        from .utils.file_dialog import save_excel_file
        success, result = save_excel_file(default_name)
        if success:
            return jsonify({"success": True, "save_path": result})
        else:
            return jsonify({"success": False, "error": result})
    except Exception as e:
        return jsonify({"success": False, "error": f"接口异常：{str(e)}"}), 500

@app.route('/api/csv-to-excel/convert', methods=['POST'])
def convert_csv_to_excel_api():
    """转换CSV到ExcelAPI"""
    try:
        data = request.get_json()
        csv_path = data.get('csv_path')
        save_path = data.get('save_path')
        
        if not csv_path or not save_path:
            return jsonify({"success": False, "error": "缺少必要参数"})
        
        # 检查CSV文件是否存在
        if not os.path.exists(csv_path):
            return jsonify({"success": False, "error": "CSV文件不存在"})
        
        # 转换文件：使用chardet自动检测编码
        import pandas as pd
        import chardet
        
        # 检测文件编码
        with open(csv_path, 'rb') as f:
            result = chardet.detect(f.read())
        
        # 读取CSV文件（使用检测到的编码）
        df = pd.read_csv(csv_path, encoding=result['encoding'])
        
        # 写入Excel文件
        df.to_excel(save_path, index=False)
        
        # 记录转换日志
        conn = sqlite3.connect(Config.DATABASE)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO csv_excel_log (csv_path, excel_path) VALUES (?, ?)",
            (csv_path, save_path)
        )
        conn.commit()
        conn.close()
        
        return jsonify({"success": True, "message": "转换成功"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    # 初始化数据库
    init_db()
    
    # 启动应用
    app.run(debug=Config.DEBUG, host='0.0.0.0', port=5000)
