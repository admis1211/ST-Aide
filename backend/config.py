import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """应用配置类"""
    
    # DeepSeek API配置
    DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', '')
    DEEPSEEK_API_URL = 'https://api.deepseek.com/v1/chat/completions'
    
    # 文件上传配置
    UPLOAD_FOLDER = 'uploads'
    ALLOWED_EXTENSIONS = {'docx'}
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB
    
    # 数据库配置
    DATABASE = 'chat.db'
    
    # API频率限制
    RATE_LIMIT = 20  # 每分钟最多20次请求
    
    # 应用配置
    DEBUG = True
    SECRET_KEY = os.urandom(24)
    
    @staticmethod
    def allowed_file(filename):
        """检查文件是否允许上传"""
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

# 创建上传目录
if not os.path.exists(Config.UPLOAD_FOLDER):
    os.makedirs(Config.UPLOAD_FOLDER)
