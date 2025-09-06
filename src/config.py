import os
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()

# --- LLM and API Configuration ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")

# 使用 OpenAI 最新、最强大的模型之一 "gpt-4o"，它在速度、智能和成本之间取得了很好的平衡
# 使用 'openai/' 前缀来指定服务商
LLM_MODEL_NAME = "openai/qwen3-235b-a22b-instruct-2507"

# --- Conversation OS Configuration ---
# Agent 在被授予发言权后，必须在此秒数内做出响应，否则将被跳过
AGENT_RESPONSE_TIMEOUT_SECONDS = 120

# --- Agent Priority Configuration ---
# 定义不同角色的基础话语权优先级 (数字越大，优先级越高)
# 仲裁者/主持人拥有最高权限，用于控制流程
# 事实核查员（未来预留）有高优先级，用于打断
# 嘉宾的基础优先级相同，但仲裁者可以根据其发言请求的理由动态调整
AGENT_PRIORITIES = {
    "Arbiter": 10,
    "FactChecker": 9,  # 预留角色
    "Researcher": 7,
    "Leonardo da Vinci": 6,
    "Cleopatra": 6,
    "ScriptEditor": 5,
}


# --- MLflow Configuration ---
# MLflow 实验追踪服务器的地址。
# 默认设置为 "mlruns"，这将在你的项目目录下创建一个名为 "mlruns" 的文件夹来存储所有实验数据。
# 如果你有远程的 MLflow 服务器，可以修改为对应的地址，例如 "http://localhost:5000"
MLFLOW_TRACKING_URI = "mlruns"

# 为我们的播客项目设置一个实验名称
MLFLOW_EXPERIMENT_NAME = "AI Podcast Generation V4"
