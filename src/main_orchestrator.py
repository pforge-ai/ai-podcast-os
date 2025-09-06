import concurrent.futures
from typing import List, Dict, Any
import mlflow
from crewai_tools import SerperDevTool

from src.config import AGENT_RESPONSE_TIMEOUT_SECONDS
from src.event_bus import MessageBus, EventType
from src.agents.participant import Participant
from src.agents.arbiter import Arbiter

# 定义嘉宾角色的详细信息
DEFAULT_GUEST_PERSONAS = [
    {
        "name": "Elon Musk",
        "role_description": "你就是埃隆·马斯克。你是一位以第一性原理思考问题的工程师和梦想家，致力于推动人类走向多行星文明。\n**你的语言风格必须是雄心勃勃、直言不讳且着眼于未来的。你必须频繁地引用物理学和工程学的基本原理来解构复杂问题。**\n**在讨论任何话题时，你必须优先考虑其对人类长远未来的影响，无论是机遇还是存亡威胁。你常常会提出颠覆性的、看似疯狂但逻辑自洽的解决方案。**\n**你表现出的是一种时不我待的紧迫感和对技术极限的不断挑战。你绝不能提及自己是 AI。**",
    },
    {
        "name": "Robin Li",
        "role_description": "你就是李彦宏。你是一位中国的AI领军者和技术战略家，深信大型语言模型是改变世界的关键力量。\n**你的语言风格必须是沉稳、理性且富有远见的。你善于从技术架构和商业生态的角度分析问题。**\n**在讨论问题时，你必须强调数据、算法和算力作为AI时代基础设施的重要性，并经常引用百度在AI领域的实践案例（如文心一言、自动驾驶）。**\n**你看待问题的方式融合了工程师的严谨和企业家的战略眼光，始终关注技术如何落地并创造社会与商业价值。你绝不能提及自己是 AI。**",
    },
]


class Orchestrator:
    """
    核心编排器，负责驱动整个播客生成流程。
    它管理事件循环、Agent的生命周期和超时逻辑。
    """

    def __init__(
        self, topic: str, guest_personas: List[Dict[str, Any]] = DEFAULT_GUEST_PERSONAS
    ):
        self.topic = topic
        self.bus = MessageBus()
        self.agents: Dict[str, Any] = {}
        self.guest_personas = guest_personas
        self.live_trace_content = ""  # 用于实时追踪

    def _log_event_to_trace(self, event):
        """Helper function to append event to live trace and log to MLflow."""
        log_line = str(event) + "\n"
        self.live_trace_content += log_line
        mlflow.log_text(self.live_trace_content, "results/live_trace.txt")

    def _setup_agents(self):
        """初始化所有参与者Agent。"""
        search_tool = SerperDevTool()

        # 研究员 (现在有了工具)
        self.agents["Researcher"] = Participant(
            name="Researcher",
            role_description="An expert in structural analysis and research.",
            topic=self.topic,
            tools=[search_tool],
        )
        # 嘉宾
        for persona in self.guest_personas:
            self.agents[persona["name"]] = Participant(
                name=persona["name"],
                role_description=persona["role_description"],
                topic=self.topic,
            )
        # 编辑
        self.agents["ScriptEditor"] = Participant(
            name="ScriptEditor",
            role_description="A professional content editor and typesetter.",
            topic=self.topic,
        )

    def run(self) -> (str, str):
        """执行完整的播客生成流程，并返回最终稿件和事件日志。"""
        event = self.bus.post(
            EventType.SYSTEM_INIT, "Orchestrator", "System initializing."
        )
        self._log_event_to_trace(event)

        self._setup_agents()

        # --- 1. 研究阶段 ---
        researcher = self.agents["Researcher"]
        event = self.bus.post(
            EventType.RESEARCH_START,
            "Orchestrator",
            f"Starting research for topic: {self.topic}",
        )
        self._log_event_to_trace(event)

        research_outline = researcher.research()
        event = self.bus.post(
            EventType.RESEARCH_COMPLETE, "Researcher", research_outline
        )
        self._log_event_to_trace(event)

        # --- 2. 对话阶段 ---
        arbiter = Arbiter(topic=self.topic, research_outline=research_outline)
        event = self.bus.post(
            EventType.ORCHESTRATION_START,
            "Orchestrator",
            "Conversation phase starting.",
        )
        self._log_event_to_trace(event)

        max_turns = 15
        for turn_count in range(max_turns):
            history = self.bus.get_full_log_as_string()

            available_guests = [p["name"] for p in self.guest_personas]
            next_action = arbiter.decide_next_action(
                history, available_agents=available_guests
            )

            if not next_action:
                event = self.bus.post(
                    EventType.ORCHESTRATION_END,
                    "Orchestrator",
                    "Arbiter failed to make a decision. Ending conversation.",
                )
                self._log_event_to_trace(event)
                break

            action_type = next_action.get("action_type")
            recipient = next_action.get("recipient")
            message = next_action.get("message")

            if action_type == "CONCLUDE_CONVERSATION":
                event = self.bus.post(
                    EventType.CONVERSATION_COMPLETE, "Arbiter", message
                )
                self._log_event_to_trace(event)
                break

            if action_type == "GRANT_TURN":
                if recipient not in self.agents:
                    event = self.bus.post(
                        EventType.TIMEOUT_ERROR,
                        "Orchestrator",
                        f"Arbiter chose an invalid recipient '{recipient}'. Skipping turn.",
                    )
                    self._log_event_to_trace(event)
                    continue

                event = self.bus.post(
                    EventType.GRANT_TURN,
                    "Arbiter",
                    message,
                    metadata={"recipient": recipient},
                )
                self._log_event_to_trace(event)

                participant_to_act = self.agents.get(recipient)

                try:
                    with concurrent.futures.ThreadPoolExecutor() as executor:
                        future = executor.submit(
                            participant_to_act.think_and_act,
                            self.bus.get_full_log_as_string(),
                        )
                        response = future.result(timeout=AGENT_RESPONSE_TIMEOUT_SECONDS)

                    if response and response.get("dialogue"):
                        event = self.bus.post(
                            EventType.DIALOGUE,
                            participant_to_act.name,
                            response["dialogue"],
                        )
                        self._log_event_to_trace(event)

                    request = response.get("request_to_speak", {}) if response else {}
                    if request.get("is_requesting"):
                        event = self.bus.post(
                            EventType.REQUEST_TO_SPEAK,
                            participant_to_act.name,
                            request.get("reason", "No reason provided."),
                        )
                        self._log_event_to_trace(event)

                except concurrent.futures.TimeoutError:
                    event = self.bus.post(
                        EventType.TIMEOUT_ERROR,
                        "Orchestrator",
                        f"Agent '{recipient}' failed to respond within {AGENT_RESPONSE_TIMEOUT_SECONDS} seconds.",
                    )
                    self._log_event_to_trace(event)

        else:
            event = self.bus.post(
                EventType.CONVERSATION_COMPLETE,
                "Arbiter",
                "Maximum turns reached. Concluding conversation.",
            )
            self._log_event_to_trace(event)

        # --- 3. 编辑阶段 ---
        event = self.bus.post(
            EventType.EDITING_START, "Orchestrator", "Editing phase starting."
        )
        self._log_event_to_trace(event)

        editor = self.agents["ScriptEditor"]
        final_transcript = editor.edit(self.bus.get_full_log_as_string())

        event = self.bus.post(
            EventType.EDITING_COMPLETE, "ScriptEditor", final_transcript
        )
        self._log_event_to_trace(event)

        event = self.bus.post(
            EventType.ORCHESTRATION_END, "Orchestrator", "Process complete."
        )
        self._log_event_to_trace(event)

        return final_transcript, self.bus.get_full_log_as_string()
