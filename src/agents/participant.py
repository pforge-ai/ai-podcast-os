import json
from typing import Dict, Any, List

# crewAI imports
from crewai import Agent, Task

# Langchain import for LLM
from langchain_openai import ChatOpenAI

# Internal imports
from src.agents.prompts import PodcastPrompts
from src.config import LLM_MODEL_NAME, OPENAI_API_KEY, os

# --- LLM Client Initialization ---
# Centralized LLM client configuration
llm_client_params = {
    "model": LLM_MODEL_NAME,
    "api_key": OPENAI_API_KEY,
}
if os.getenv("OPENAI_BASE_URL"):
    llm_client_params["base_url"] = os.getenv("OPENAI_BASE_URL")

# Initialize the LLM client instance to be shared by all agents

llm = ChatOpenAI(**llm_client_params)


class Participant:
    """
    Defines a participant Agent, which can be a researcher, guest, or editor.
    This class encapsulates the logic for interacting with the LLM.
    """

    def __init__(
        self, name: str, role_description: str, topic: str, tools: List[Any] = None
    ):
        """
        Initializes a Participant.

        Args:
            name (str): The name of the agent.
            role_description (str): The backstory and persona for the agent.
            topic (str): The podcast topic.
            tools (List[Any], optional): A list of tools for the agent to use. Defaults to None.
        """
        self.name = name
        self.topic = topic
        self.prompter = PodcastPrompts()

        # We use a crewAI Agent internally to simplify interaction with the LLM
        self._crew_agent = Agent(
            role=name,
            goal=f"As a participant in a podcast about '{topic}', your goal is to fulfill your specific role instructions.",
            backstory=role_description,
            llm=llm,  # Pass the centrally initialized LLM client
            verbose=True,
            memory=False,  # Our MessageBus is the global memory
            tools=tools or [],
            allow_delegation=False,
        )

    def _execute_task(self, prompt: str) -> str:
        """A generic function to execute a task using the agent."""
        task = Task(
            description=prompt,
            expected_output="The direct output as specified in the prompt instructions.",
            agent=self._crew_agent,
        )
        # ** FIX: Execute the task using the AGENT, not the task itself **
        return self._crew_agent.execute_task(task)

    def think_and_act(self, event_history: str) -> Dict[str, Any]:
        """
        The core method for guest Agents. It receives the event history and returns a structured JSON output.
        """
        prompt = self.prompter.participant_prompt(
            persona=self._crew_agent.backstory, event_history=event_history
        )
        raw_output = self._execute_task(prompt)

        try:
            # Clean and parse the JSON, which might be wrapped in markdown code blocks
            if "```json" in raw_output:
                json_part = raw_output.split("```json")[1].split("```")[0].strip()
            else:
                json_part = raw_output.strip()

            parsed_json = json.loads(json_part)
            return parsed_json
        except (json.JSONDecodeError, IndexError) as e:
            print(
                f"Error parsing JSON from {self.name}: {e}\nRaw output was:\n{raw_output}"
            )
            # Return a safe default value to prevent system crash
            return {
                "thought": "Error: Failed to parse LLM output as JSON.",
                "dialogue": None,
                "request_to_speak": {"is_requesting": False, "reason": None},
            }

    def research(self) -> str:
        """Method for the Researcher Agent."""
        prompt = self.prompter.researcher_prompt(self.topic)
        return self._execute_task(prompt)

    def edit(self, event_history: str) -> str:
        """Method for the Editor Agent."""
        prompt = self.prompter.editor_prompt(
            event_history=event_history, topic=self.topic
        )
        return self._execute_task(prompt)
