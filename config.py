# MiniMax API 配置
# 请在 .env 文件中设置 MINIMAX_API_KEY，或直接设置环境变量
import os

def _get_env(key: str, default: str = "") -> str:
    """从环境变量获取配置"""
    value = os.environ.get(key)
    if value:
        return value
    # 尝试从 .env 文件加载（如果存在）
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    if k.strip() == key:
                        return v.strip()
    return default

MINIMAX_API_KEY = _get_env("MINIMAX_API_KEY", "")

# 模型配置
MINIMAX_MODEL = "MiniMax-M2.7"

# 对话配置
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 1024

# 知识库配置
KNOWLEDGE_BASE_FILE = "knowledge_data.json"
KNOWLEDGE_TOP_K = 3
KNOWLEDGE_THRESHOLD = 0.1
