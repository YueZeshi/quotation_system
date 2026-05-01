"""
config.py - 配置管理
加载 .env 文件，提供统一配置入口
"""
import os
from dotenv import load_dotenv

# 自动加载项目根目录 .env
load_dotenv()

# LLM 配置 (通用变量名，兼容 DeepSeek/OpenAI/本地模型等)
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
# 向下兼容旧的 DEEPSEEK_* 变量名
if not LLM_API_KEY:
    LLM_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
if not LLM_BASE_URL or LLM_BASE_URL == "https://api.deepseek.com":
    LLM_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
if not LLM_MODEL or LLM_MODEL == "deepseek-chat":
    LLM_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# 数据库
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{os.path.dirname(__file__)}/data/quotations.db")
DB_PATH = DATABASE_URL.replace("sqlite:///", "")  # 便捷别名

# Nominatim 地理编码 (需自定义 User-Agent，否则 403)
NOMINATIM_USER_AGENT = "QuotationSystem/1.0 (logistics-tool@example.com)"

# 距离估算系数 (直线距离 × 系数 ≈ 公路距离)
ROAD_DISTANCE_FACTOR = float(os.getenv("ROAD_DISTANCE_FACTOR", "1.35"))

# 地理编码缓存 (避免重复请求 Nominatim)
GEOCODE_CACHE_SIZE = 500