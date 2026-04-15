"""
Feishu Review Interface - 飞书机器人实现

PRD Section 6.3.8 / US-021

使用飞书机器人 Webhook 实现人工审核
"""

import asyncio
import json
import logging
from typing import Any, Optional
from datetime import datetime
from pathlib import Path

from .base import HumanReviewInterface, ReviewResponse, ReviewStatus


class FeishuReviewInterface(HumanReviewInterface):
    """
    飞书机器人审核接口

    实现方式：
    1. 使用飞书 Webhook 发送消息到群组
    2. 通过消息中的 button 交互获取审核结果
    3. 或者轮询指定文件获取审核结果

    注意：这是一个基础实现，实际使用时需要根据飞书机器人能力调整
    """

    def __init__(
        self,
        webhook_url: str,
        review_file_path: str = "logs/review_pending.json",
        timeout_seconds: int = 3600,
    ):
        """
        Args:
            webhook_url: 飞书机器人 Webhook URL
            review_file_path: 临时存储待审核数据的文件路径
            timeout_seconds: 超时时间（秒）
        """
        self.webhook_url = webhook_url
        self.review_file_path = Path(review_file_path)
        self.review_file_path.parent.mkdir(parents=True, exist_ok=True)
        self.timeout_seconds = timeout_seconds
        self._pending_reviews: dict[str, asyncio.Future] = {}
        self._logger = logging.getLogger("FeishuReview")

    async def send_for_review(
        self,
        stage: str,
        data: Any,
        options: list[str] = None
    ) -> str:
        """
        发送审核请求到飞书

        Args:
            stage: 审核阶段
            data: 待审核数据
            options: 审核选项

        Returns:
            审核结果
        """
        options = options or ["approve", "reject", "modify"]

        # 保存待审核数据
        review_id = f"{stage}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        review_data = {
            "review_id": review_id,
            "stage": stage,
            "data": data,
            "options": options,
            "timestamp": datetime.now().isoformat(),
            "status": "pending",
        }

        # 写入临时文件
        with open(self.review_file_path, "w", encoding="utf-8") as f:
            json.dump(review_data, f, ensure_ascii=False, indent=2)

        # 发送飞书消息
        await self._send_feishu_message(review_id, stage, data, options)

        # 创建 Future 等待响应
        future = asyncio.Future()
        self._pending_reviews[review_id] = future

        try:
            # 等待响应（支持超时）
            result = await asyncio.wait_for(future, timeout=self.timeout_seconds)
            return result
        except asyncio.TimeoutError:
            self._logger.warning(f"Review timeout for {review_id}")
            return "timeout"
        finally:
            self._pending_reviews.pop(review_id, None)

    async def wait_for_response(self, timeout_seconds: int = None) -> ReviewResponse:
        """
        等待审核响应（实际由 send_for_review 内部处理）

        这个方法主要用于被动接收审核结果
        """
        timeout = timeout_seconds or self.timeout_seconds

        # 检查是否有待处理的审核
        if not self._pending_reviews:
            return ReviewResponse(
                status=ReviewStatus.TIMEOUT,
                reviewer="system",
                comment="No pending reviews"
            )

        # 等待任意一个审核完成
        done, _ = await asyncio.wait(
            self._pending_reviews.values(),
            timeout=timeout,
            return_when=asyncio.FIRST_COMPLETED
        )

        for future in done:
            result = future.result()
            return ReviewResponse(
                status=ReviewStatus.APPROVED if result == "approve" else ReviewStatus.REJECTED,
                reviewer="human",
                comment=f"Result: {result}"
            )

        return ReviewResponse(
            status=ReviewStatus.TIMEOUT,
            reviewer="system"
        )

    async def cancel_review(self, stage: str) -> bool:
        """
        取消审核

        Args:
            stage: 审核阶段

        Returns:
            是否成功取消
        """
        # 查找对应的审核
        for review_id, future in list(self._pending_reviews.items()):
            if stage in review_id:
                if not future.done():
                    future.cancel()
                self._pending_reviews.pop(review_id, None)
                self._logger.info(f"Review cancelled: {review_id}")
                return True
        return False

    async def _send_feishu_message(
        self,
        review_id: str,
        stage: str,
        data: Any,
        options: list[str]
    ):
        """
        发送飞书消息

        注意：这是简化实现，实际使用需要根据飞书 webhook 格式调整
        """
        try:
            import requests

            # 构造消息内容
            content = self._format_review_content(review_id, stage, data, options)

            payload = {
                "msg_type": "interactive",
                "card": {
                    "header": {
                        "title": {
                            "tag": "plain_text",
                            "content": f"📋 [{stage.upper()}] 审核请求"
                        },
                        "template": "blue"
                    },
                    "elements": content
                }
            }

            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=10
            )

            if response.status_code != 200:
                self._logger.error(f"Feishu webhook failed: {response.status_code}")
            else:
                self._logger.info(f"Review request sent: {review_id}")

        except Exception as e:
            self._logger.error(f"Failed to send Feishu message: {str(e)}")

    def _format_review_content(
        self,
        review_id: str,
        stage: str,
        data: Any,
        options: list[str]
    ) -> list[dict]:
        """构造飞书消息内容"""
        elements = []

        # 数据预览
        if isinstance(data, list):
            elements.append({
                "tag": "markdown",
                "content": f"**数据预览** ({len(data)} 项)\n\n" + "\n".join([
                    f"• {item.get('word', item.get('title', str(item)[:30]))}"
                    for item in data[:5]
                ])
            })
        elif isinstance(data, dict):
            preview_lines = []
            for key, value in list(data.items())[:5]:
                if isinstance(value, str) and len(value) > 50:
                    value = value[:50] + "..."
                preview_lines.append(f"**{key}**: {value}")
            elements.append({
                "tag": "markdown",
                "content": "**数据内容**\n\n" + "\n".join(preview_lines)
            })

        # 操作按钮
        if "approve" in options:
            elements.append({
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "✅ 确认"},
                        "type": "primary",
                        "value": {"action": "approve", "review_id": review_id}
                    }
                ]
            })

        if "reject" in options:
            elements.append({
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "❌ 拒绝"},
                        "type": "danger",
                        "value": {"action": "reject", "review_id": review_id}
                    }
                ]
            })

        if "modify" in options:
            elements.append({
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "🔄 修改"},
                        "type": "warning",
                        "value": {"action": "modify", "review_id": review_id}
                    }
                ]
            })

        # 底部说明
        elements.append({
            "tag": "note",
            "elements": [
                {
                    "tag": "plain_text",
                    "content": f"审核ID: {review_id} | 超时: {self.timeout_seconds // 60} 分钟"
                }
            ]
        })

        return elements

    def handle_callback(self, callback_data: dict) -> bool:
        """
        处理飞书回调（从消息 button 点击）

        Args:
            callback_data: 飞书回调数据

        Returns:
            是否成功处理
        """
        try:
            action = callback_data.get("action")
            review_id = callback_data.get("review_id")

            if review_id in self._pending_reviews:
                future = self._pending_reviews[review_id]
                if not future.done():
                    future.set_result(action)
                    return True

        except Exception as e:
            self._logger.error(f"Callback handling failed: {str(e)}")

        return False


def create_feishu_interface(
    webhook_url: str = None,
    timeout: int = 3600
) -> FeishuReviewInterface:
    """
    创建飞书审核接口实例

    Args:
        webhook_url: 飞书 Webhook URL（从环境变量或配置获取）
        timeout: 超时时间

    Returns:
        FeishuReviewInterface 实例
    """
    # 尝试从环境变量获取
    if not webhook_url:
        webhook_url = os.environ.get("FEISHU_WEBHOOK_URL")

    if not webhook_url:
        raise ValueError("Feishu webhook URL not provided")

    return FeishuReviewInterface(
        webhook_url=webhook_url,
        timeout_seconds=timeout
    )


import os
