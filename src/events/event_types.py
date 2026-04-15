"""
事件类型定义
"""

from enum import Enum
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


class EventType(Enum):
    """Pipeline 事件类型"""
    # Pipeline 生命周期
    PIPELINE_START = "pipeline:start"
    PIPELINE_COMPLETE = "pipeline:complete"
    PIPELINE_ERROR = "pipeline:error"

    # Step 级别
    STEP_START = "step:start"
    STEP_COMPLETE = "step:complete"
    STEP_SKIP = "step:skip"

    # 平台级别
    PLATFORM_START = "platform:start"
    PLATFORM_COMPLETE = "platform:complete"

    # Profile 级别
    PROFILE_START = "profile:start"
    PROFILE_SUCCESS = "profile:success"
    PROFILE_FAILED = "profile:failed"
    PROFILE_RETRY = "profile:retry"

    # 告警
    ALERT_TRIGGERED = "alert:triggered"
    TELEGRAM_SENT = "telegram:sent"

    # 命令
    COMMAND_RECEIVED = "command:received"
    STATUS_QUERY = "status:query"


class AlertLevel(Enum):
    """告警级别"""
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"


@dataclass
class PipelineEvent:
    """Pipeline 事件"""
    type: EventType
    timestamp: str
    data: dict
    source: str = "pipeline"
    event_id: Optional[str] = None

    def __post_init__(self):
        if self.event_id is None:
            self.event_id = f"{self.type.value}_{self.timestamp}"

    def to_dict(self) -> dict:
        return {
            "type": self.type.value,
            "timestamp": self.timestamp,
            "data": self.data,
            "source": self.source,
            "event_id": self.event_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PipelineEvent":
        return cls(
            type=EventType(d["type"]),
            timestamp=d["timestamp"],
            data=d["data"],
            source=d.get("source", "pipeline"),
            event_id=d.get("event_id"),
        )


@dataclass
class AgentCommand:
    """Agent 命令"""
    command: str
    args: str = ""
    status: str = "pending"  # pending, processed, failed
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    command_id: Optional[str] = None

    def __post_init__(self):
        if self.command_id is None:
            self.command_id = f"cmd_{self.created_at}_{self.command}"

    def to_dict(self) -> dict:
        return {
            "command": self.command,
            "args": self.args,
            "status": self.status,
            "created_at": self.created_at,
            "command_id": self.command_id,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "AgentCommand":
        return cls(
            command=d["command"],
            args=d.get("args", ""),
            status=d.get("status", "pending"),
            created_at=d.get("created_at", datetime.now().isoformat()),
            command_id=d.get("command_id"),
        )


def create_event(event_type: EventType, data: dict, source: str = "pipeline") -> PipelineEvent:
    """创建事件的便捷函数"""
    return PipelineEvent(
        type=event_type,
        timestamp=datetime.now().isoformat(),
        data=data,
        source=source,
    )
