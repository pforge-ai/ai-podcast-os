import json
from typing import Dict, Any, Optional, List

from crewai import Agent, Task

# 从 participant 文件中复用已经初始化好的 LLM 客户端
from src.agents.participant import llm
from src.agents.prompts import PodcastPrompts
from src.config import AGENT_PRIORITIES


class Arbiter:
    """
    仲裁者 (Arbiter) Agent，负责决策和控制播客流程。
    它是整个对话系统的“大脑”或“中央处理器”。
    """

    def __init__(self, topic: str, research_outline: str):
        self.name = "Arbiter"
        self.topic = topic
        self.research_outline = research_outline
        self.prompter = PodcastPrompts()

        self._crew_agent = Agent(
            role="Podcast Flow Arbiter",
            goal=f"Based on a research outline and the real-time conversation progress, make precise decisions to lead and control the podcast flow about '{topic}'.",
            backstory=(
                "You are an experienced TV show producer and moderator, you know that a great conversation is the result of careful orchestration, not just free talk. "
                "Your core competency is making decisions to schedule the conversation. You are the 'CPU' of the entire crew."
            ),
            llm=llm,
            verbose=True,
            memory=False,  # Arbiter's memory is the event bus itself
            allow_delegation=False,
        )

    def _execute_task(self, prompt: str) -> str:
        """一个通用的任务执行函数"""
        task = Task(
            description=prompt,
            expected_output="A valid JSON object containing your thought process and the next action to take.",
            agent=self._crew_agent,
        )
        return self._crew_agent.execute_task(task, context=None)

    def decide_next_action(
        self, event_history: str, available_agents: List[str]
    ) -> Optional[Dict[str, Any]]:  # <--- MODIFIED
        """
        仲裁者的核心决策方法。
        它分析事件历史和研究大纲，返回下一步的行动指令。
        """
        prompt = self.prompter.arbiter_prompt(
            research_outline=self.research_outline,
            event_history=event_history,
            available_agents=available_agents,  # <--- NEW
        )
        raw_output = self._execute_task(prompt)

        try:
            if "```json" in raw_output:
                json_part = raw_output.split("```json")[1].split("```")[0].strip()
            else:
                json_part = raw_output.strip()

            parsed_json = json.loads(json_part)

            if "next_action" in parsed_json and isinstance(
                parsed_json["next_action"], dict
            ):
                print(f"ARBITER DECISION: {parsed_json['next_action']}")
                return parsed_json["next_action"]
            else:
                print(
                    f"Error: Arbiter output missing 'next_action'.\nRaw output:\n{raw_output}"
                )
                return None
        except (json.JSONDecodeError, IndexError) as e:
            print(f"Error parsing JSON from Arbiter: {e}\nRaw output:\n{raw_output}")
            return None
