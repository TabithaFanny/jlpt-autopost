"""
Human Review Interface - PRD Section 6.3.8

抽象基类定义
支持多种后端：飞书机器人 / Telegram Bot / Slack Bot
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional
from datetime import datetime


class ReviewStatus(Enum):
    """审核状态"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    MODIFIED = "modified"
    TIMEOUT = "timeout"


@dataclass
class ReviewResponse:
    """审核响应"""
    status: ReviewStatus
    reviewer: str  # 审核人 ID
    comment: Optional[str] = None
    modified_data: Optional[Any] = None
    timestamp: str = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


class HumanReviewInterface(ABC):
    """
    Human-in-the-Loop 审核接口抽象基类

    PRD Section 6.3.8:
    - 支持发送内容等待人工审核
    - 支持超时机制
    - 审核选项：approve / reject / modify
    """

    @abstractmethod
    async def send_for_review(
        self,
        stage: str,
        data: Any,
        options: list[str] = None
    ) -> str:
        """
        发送内容等待人工审核

        Args:
            stage: 审核阶段 (query/image/copy/publish)
            data: 待审核的数据
            options: 可选的审核选项，默认 ["approve", "reject", "modify"]

        Returns:
            审核结果 ("approve" | "reject" | "modify" | "timeout")
        """
        pass

    @abstractmethod
    async def wait_for_response(
        self,
        timeout_seconds: int = 3600
    ) -> ReviewResponse:
        """
        等待人工响应（支持超时）

        Args:
            timeout_seconds: 超时时间（秒），默认 1 小时

        Returns:
            ReviewResponse
        """
        pass

    @abstractmethod
    async def cancel_review(self, stage: str) -> bool:
        """
        取消待处理的审核

        Args:
            stage: 审核阶段

        Returns:
            是否成功取消
        """
        pass

    def _format_review_message(self, stage: str, data: Any) -> str:
        """
        格式化审核消息

        Args:
            stage: 审核阶段
            data: 待审核的数据

        Returns:
            格式化的消息文本
        """
        header = f"📋 **[{stage.upper()}] 审核请求**"
        header += f"\n时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        header += "\n" + "=" * 40

        if isinstance(data, list):
            body = f"\n📦 数据预览 ({len(data)} 项):\n"
            for i, item in enumerate(data[:3], 1):
                if isinstance(item, dict):
                    preview = item.get("word", item.get("title", str(item)[:50]))
                else:
                    preview = str(item)[:50]
                body += f"  {i}. {preview}\n"
            if len(data) > 3:
                body += f"  ... 还有 {len(data) - 3} 项\n"
        elif isinstance(data, dict):
            body = "\n📄 数据内容:\n"
            for key, value in list(data.items())[:10]:
                if isinstance(value, str) and len(value) > 100:
                    value = value[:100] + "..."
                body += f"  • {key}: {value}\n"
        else:
            body = f"\n📄 数据: {str(data)[:200]}"

        footer = "\n" + "=" * 40
        footer += "\n😐 请回复: **确认** 通过 / **修改** 调整 / **拒绝** 拒绝"

        return header + body + footer


# 便捷函数
async def quick_review(
    interface: HumanReviewInterface,
    stage: str,
    data: Any,
    timeout: int = 3600
) -> ReviewResponse:
    """
    快速审核（发送后等待响应）

    Args:
        interface: HumanReviewInterface 实例
        stage: 审核阶段
        data: 待审核数据
        timeout: 超时时间

    Returns:
        ReviewResponse
    """
    result = await interface.send_for_review(stage, data)
    if result == "approve":
        return ReviewResponse(status=ReviewStatus.APPROVED, reviewer="human")
    elif result == "reject":
        return ReviewResponse(status=ReviewStatus.REJECTED, reviewer="human")
    elif result == "modify":
        return ReviewResponse(status=ReviewStatus.MODIFIED, reviewer="human")
    else:
        return ReviewResponse(status=ReviewStatus.TIMEOUT, reviewer="system")
