"""
JLPT AutoPost Agent Framework
Hierarchical Agent Architecture with Supervisor

PRD Section 6: Agent Team Architecture
- Supervisor (Leader): 任务分配 + 审核
- Query Agent: 词汇查询
- Image Agent: 图片生成
- Copy Agent: 文案生成
- Publish Agent: 异步多平台发布
"""

from .base import Agent, AgentResult, AgentStatus, TaskContext, ReviewCriteria

# Supervisor
from .supervisor import Supervisor

# Sub Agents
from .query_agent import QueryAgent
from .image_agent import ImageAgent
from .copy_agent import CopyAgent
from .publish_agent import AsyncPublishAgent

# Tools
from .tools import (
    DatabaseTool,
    query_vocabulary,
    get_database,
    ImageGeneratorTool,
    CopyWriterTool,
    FallbackStrategy,
    get_fallback_strategy,
    get_fallback_prompt_for_theme,
)

__all__ = [
    # Base
    "Agent",
    "AgentResult",
    "AgentStatus",
    "TaskContext",
    "ReviewCriteria",
    # Supervisor
    "Supervisor",
    # Sub Agents
    "QueryAgent",
    "ImageAgent",
    "CopyAgent",
    "AsyncPublishAgent",
    # Tools
    "DatabaseTool",
    "query_vocabulary",
    "get_database",
    "ImageGeneratorTool",
    "CopyWriterTool",
    "FallbackStrategy",
    "get_fallback_strategy",
    "get_fallback_prompt_for_theme",
]

# 版本信息
__version__ = "2.0.0"
