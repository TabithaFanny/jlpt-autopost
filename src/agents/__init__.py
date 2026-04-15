"""
Agents Package - Hierarchical Agent Team

架构：
- Supervisor (Leader): 任务分配 + 审核
- Query Agent: 查询词汇
- Image Agent: 生成图片
- Copy Agent: 生成文案
- Publish Agent: 多平台发布（待实现）
- Monitor Agent: 实时监控
"""

from .base_agent import Agent
from .supervisor import Supervisor, QueryCondition, ReviewResult
from .query_agent import QueryAgent
from .image_agent import ImageAgent
from .copy_agent import CopyAgent
from .monitor_agent import MonitorAgent, PipelineState, run_monitor

__all__ = [
    # Base
    "Agent",
    # Supervisor
    "Supervisor",
    "QueryCondition",
    "ReviewResult",
    # Sub Agents
    "QueryAgent",
    "ImageAgent",
    "CopyAgent",
    # Monitor
    "MonitorAgent",
    "PipelineState",
    "run_monitor",
]
