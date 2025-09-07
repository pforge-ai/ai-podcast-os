# AI Podcast OS - 事件驱动的多智能体播客生成系统
多智能体（Multi-Agent）协作框架，旨在模拟一个完整的播客节目录制流程。它不仅仅是一个简单的脚本，而是一个微型的、事件驱动的“会话操作系统”，由一个中央“仲裁者”智能体负责调度，并集成了 MLflow 进行专业的实验追踪。

## ✨ 核心特性
+ 事件驱动架构 (Event-Driven): 告别僵化的顺序流程，系统通过一个中央消息总线进行通信，更灵活、更接近真实的团队协作。
+ 动态话语权管理 (Dynamic Turn-Taking): 嘉宾智能体可以“请求发言”，由中央仲裁者根据对话上下文和优先级智能地决定下一位发言者。
+ 专业的实验追踪 (MLflow Integration): 每一次播客生成都是一次可追踪、可复现的实验。系统会自动记录所有参数、指标、过程日志和最终产出物。
+ 可定制的角色 (Customizable Personas): 所有智能体的角色、个性和行为模式都在结构化的 Prompt 中定义，易于扩展和修改（当前嘉宾：埃隆·马斯克 & 李彦宏）。
+ 健壮的容错机制 (Robust Fault Tolerance): 包含了对智能体响应的超时处理，确保单个 Agent 的故障不会导致整个系统崩溃。
+ 结构化通信 (Structured Communication): Agent 之间的交互遵循严格的 JSON 格式，确保了系统的稳定性和可预测性。

## 📂 项目结构
```
/podcast_os/
|-- .env                   # 环境变量文件 (API密钥等)
|-- requirements.txt       # 项目依赖
|-- run_podcast.py         # 集成MLflow的主运行入口
|
|-- src/
|   |-- config.py            # 全局配置 (模型, 超时, 优先级)
|   |-- event_bus.py         # 定义事件和消息总线
|   |-- main_orchestrator.py # 核心编排器 (主事件循环)
|   |
|   |-- agents/
|   |   |-- arbiter.py         # 仲裁者/主持人的决策逻辑
|   |   |-- participant.py     # 嘉宾/研究员等参与者的定义
|   |   |-- prompts.py         # 集中管理所有Prompt
```

## 🚀 安装与设置
克隆仓库
```
git clone https://github.com/pforge-ai/ai-podcast-os.git
cd ai-podcast-os
```
创建并激活虚拟环境 (推荐)
```
# For macOS / Linux
python3 -m venv .venv
source .venv/bin/activate

# For Windows
python -m venv .venv
.\.venv\Scripts\activate
```
安装依赖
```
pip install -r requirements.txt
```
配置环境变量
```
OPENAI_API_KEY="sk-..."
# 如果你使用代理或自定义服务，请取消注释并设置此项
# OPENAI_BASE_URL="http://..."
# Serper.dev 的 API Key, 用于 Researcher 的网络搜索
# SERPER_API_KEY="..."
```

## 🏃 如何运行
本项目主要通过命令行启动，并通过 MLflow UI 查看结果。

1. 启动播客生成任务
在你的终端中，确保处于 podcast_os 根目录并已激活虚拟环境，然后执行：
```
python run_podcast.py --topic "自动驾驶的未来：技术、伦理与商业化路径"
```
将 --topic 后面的内容替换为你感兴趣的任何播客主题。程序将开始运行，并在终端实时打印事件日志。

2. 查看实验结果
当程序运行结束后，在同一个目录下打开一个新的终端，启动 MLflow UI：
```
mlflow ui
```
在浏览器中打开提示的 URL (通常是 http://127.0.0.1:5000)。
在左侧的实验列表中，找到 AI Podcast Generation V4。
点击最新的一次运行（Run），你将看到：

+ Parameters: 本次运行的所有输入参数。
+ Metrics: 耗时、对话回合数等量化指标。
+ Artifacts:
    + transcript.md: 最终生成的精美播客文字稿。
    + event_log.txt: 包含所有细节的原始事件日志，用于调试和分析。
    + live_trace.txt: 一个实时更新的过程追踪文件。

## 🔬 核心设计理念
+ 仲裁者 (Arbiter): 系统的“大脑”，负责观察全局状态并做出下一步行动的决策。
+ 消息总线 (Message Bus): 系统的“共享内存”，所有事件都在此记录和广播，为所有 Agent 提供统一的上下文。
+ 参与者 (Participant): 系统的“工作人员”，负责执行具体任务（研究、对话、编辑），并以结构化方式报告结果。
+ 结构化 Prompt: 每个 Agent 的行为都由一份详细的“标准作业流程 (SOP)” Prompt 来定义，确保其行为的专业性和可预测性。