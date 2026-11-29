# -*- coding: utf-8 -*-
"""
全局配置：API Key、路径、temperature、允许的站点、允许的图片格式
"""
import os

# ============ 路径 ============
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MEMORIES_DIR = os.path.join(DATA_DIR, "memories")
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
DB_PATH = os.path.join(DATA_DIR, "users.db")

for d in (DATA_DIR, MEMORIES_DIR, UPLOADS_DIR):
    os.makedirs(d, exist_ok=True)

# ============ 大模型 ============
# 根据你用的模型修改（这里以兼容 OpenAI 格式的接口为例）
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1")
# deepseek-v4-pro 是 deepseek 官方最新支持多模态（图片识别）的模型
# 如果报 400 说不支持此模型，说明你的 API key 是第三方中转而非官方
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

# ============ 各智能体 temperature ============
# 思政智能体要求准确、保守 → 低 temperature
TEMPERATURE_IDEOLOGY = 0.2   # 思政：党史/宪法/党章 要严谨
TEMPERATURE_TOOL     = 0.3   # 工具：输出结构稳定
TEMPERATURE_PSYCH    = 0.7   # 心理：温暖、有温度
TEMPERATURE_CHAT     = 0.6   # 普通聊天

# ============ 允许调用的站点 ============
ALLOWED_SITES = {
    "知网":         ["https://www.cnki.net"],
    "新闻":         ["https://news.sina.com.cn", "https://news.qq.com", "https://www.thepaper.cn"],
    "知乎":         ["https://www.zhihu.com"],
    "人民网":       ["http://www.people.com.cn", "http://politics.people.com.cn"],
    "人民数据":     ["http://data.people.com.cn"],
    "人民政府":     ["http://www.gov.cn"],
    "广东环境保护工程职业学院": ["https://www.gdepc.edu.cn"],
}

# ============ 图片 ============
# 图片上传设置
ALLOW_ANY_IMAGE_FORMAT = True  # True=允许所有图片格式，False=按下面的列表限制
ALLOWED_IMAGE_EXT = {  # 仅当ALLOW_ANY_IMAGE_FORMAT=False时生效
    ".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp",
    ".tiff", ".tif", ".heic", ".heif", ".svg", ".ico",
    ".avif", ".raw", ".psd",
}
ALLOWED_IMAGE_MIME = {  # 仅当ALLOW_ANY_IMAGE_FORMAT=False时生效
    "image/jpeg", "image/jpg", "image/png",
    "image/bmp", "image/gif", "image/webp",
    "image/tiff", "image/x-tiff",
    "image/heic", "image/heif",
    "image/svg+xml", "image/x-icon",
    "image/avif", "image/raw", "image/vnd.adobe.photoshop",
}
MAX_IMAGE_SIZE_MB = 50  # 最大50MB

# ============ 默认管理员 ============
DEFAULT_ADMIN = {
    "username": "admin",
    "password": "admin123",   # 首次登录请强制修改
    "role": "admin",
}

# ============ Streamlit 会话 Key ============
SESSION_KEY_USER = "current_user"