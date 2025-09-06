import datetime
from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class EventType(str, Enum):
    """定义系统中所有可能的事件类型"""

    SYSTEM_INIT = "SYSTEM_INIT"  # 系统初始化
    ORCHESTRATION_START = "ORCHESTRATION_START"  # 编排开始

    RESEARCH_START = "RESEARCH_START"  # 研究任务开始
    RESEARCH_COMPLETE = "RESEARCH_COMPLETE"  # 研究任务完成

    GRANT_TURN = "GRANT_TURN"  # 授予发言权
    REQUEST_TO_SPEAK = "REQUEST_TO_SPEAK"  # 请求发言
    DIALOGUE = "DIALOGUE"  # 对话内容

    TIMEOUT_ERROR = "TIMEOUT_ERROR"  # Agent响应超时
    AGENT_ACTION_COMPLETE = "AGENT_ACTION_COMPLETE"  # Agent动作完成

    CONVERSATION_COMPLETE = "CONVERSATION_COMPLETE"  # 对话环节结束
    EDITING_START = "EDITING_START"  # 编辑任务开始
    EDITING_COMPLETE = "EDITING_COMPLETE"  # 编辑任务完成

    ORCHESTRATION_END = "ORCHESTRATION_END"  # 编排结束


class Event(BaseModel):
    """定义事件的数据结构"""

    event_id: int = Field(..., description="事件的唯一序列号")
    timestamp: datetime.datetime = Field(
        default_factory=datetime.datetime.now, description="事件发生的时间戳"
    )
    event_type: EventType = Field(..., description="事件的类型")
    source: str = Field(..., description="事件来源的Agent或系统组件名称")
    content: str = Field(..., description="事件的主要内容或消息")
    metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="可选的元数据字典，用于存储额外信息"
    )

    def __str__(self):
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] Event {self.event_id} | {self.event_type.value} from {self.source} | Content: {self.content}"


class MessageBus:
    """
    内存消息总线，作为我们系统的“共享上下文”或“事件日志”。
    """

    def __init__(self):
        self._events: List[Event] = []
        self._event_counter: int = 0

    def post(
        self,
        event_type: EventType,
        source: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """向总线发布一个新事件。"""
        self._event_counter += 1
        event = Event(
            event_id=self._event_counter,
            event_type=event_type,
            source=source,
            content=content,
            metadata=metadata or {},
        )
        self._events.append(event)
        print(f"EVENT POSTED: {event}")  # 实时打印事件日志，便于调试
        return event

    def get_history(self, last_n: Optional[int] = None) -> List[Event]:
        """获取历史事件。"""
        if last_n is None:
            return self._events.copy()
        return self._events[-last_n:]

    def get_full_log_as_string(self) -> str:
        """将完整的事件日志格式化为字符串，用于最终产出和MLflow记录。"""
        return "\n".join([str(e) for e in self._events])
