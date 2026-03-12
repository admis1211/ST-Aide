import os
import sys
import threading
import webview

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入Flask应用
from backend.app import app

# 启动Flask服务器
def start_server():
    """启动Flask服务器"""
    app.run(host='127.0.0.1', port=5000, debug=False)

# 主函数
if __name__ == '__main__':
    # 启动Flask服务器线程
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    # 创建WebView窗口
    webview.create_window(
        title='ST Aide',
        url='http://127.0.0.1:5000',
        width=1200,
        height=800,
        resizable=True,
        fullscreen=False,
        min_size=(800, 600)
    )
    
    # 启动WebView应用
    webview.start()
