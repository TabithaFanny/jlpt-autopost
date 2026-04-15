"""
事件发射器
"""

import json
import threading
from datetime import datetime
from typing import Optional

from .event_types import EventType, PipelineEvent
from .event_queue import EventQueue


class EventEmitter:
    """
    Pipeline 事件发射器

    用法:
        emitter = EventEmitter()
        emitter.emit(EventType.PROFILE_SUCCESS, {"profile": "ig_1"})
    """

    def __init__(self, queue: EventQueue = None, enabled: bool = True):
        """
        Args:
            queue: 事件队列，不提供则创建默认队列
            enabled: 是否启用事件发射
        """
        self._queue = queue or EventQueue()
        self._enabled = enabled
        self._local_listeners = []  # 本地监听器（同步回调）
        self._lock = threading.Lock()

    @property
    def queue(self) -> EventQueue:
        return self._queue

    def enable(self):
        """启用事件发射"""
        self._enabled = True

    def disable(self):
        """禁用事件发射"""
        self._enabled = False

    def emit(self, event_type: EventType, data: dict, source: str = "pipeline") -> bool:
        """
        发射事件

        Args:
            event_type: 事件类型
            data: 事件数据
            source: 事件来源

        Returns:
            是否成功发射
        """
        if not self._enabled:
            return False

        event = PipelineEvent(
            type=event_type,
            timestamp=datetime.now().isoformat(),
            data=data,
            source=source,
        )

        # 调用本地监听器
        self._notify_listeners(event)

        # 发布到队列
        return self._queue.publish(event)

    def on(self, event_type: EventType, callback):
        """
        注册本地监听器（同步回调）

        Args:
            event_type: 监听的事件类型
            callback: 回调函数，签名: callback(event: PipelineEvent)

        Returns:
            取消注册的函数
        """
        def unsubscribe():
            with self._lock:
                self._local_listeners = [l for l in self._local_listeners if l[0] != event_type or l[1] != callback]

        with self._lock:
            self._local_listeners.append((event_type, callback))
        return unsubscribe

    def _notify_listeners(self, event: PipelineEvent):
        """通知本地监听器"""
        with self._lock:
            listeners = list(self._local_listeners)

        for listener_type, callback in listeners:
            if listener_type == event.type or listener_type is None:
                try:
                    callback(event)
                except Exception as e:
                    print(f"[ERROR] Listener callback failed: {e}")

    # ============ 便捷方法 ============
    def pipeline_start(self, date: str, level: str = None):
        """发射 pipeline 开始事件"""
        data = {"date": date}
        if level:
            data["level"] = level
        return self.emit(EventType.PIPELINE_START, data)

    def pipeline_complete(self, duration: float, success_count: int, failure_count: int):
        """发射 pipeline 完成事件"""
        return self.emit(EventType.PIPELINE_COMPLETE, {
            "duration_seconds": duration,
            "success_count": success_count,
            "failure_count": failure_count,
        })

    def pipeline_error(self, error: str, step: str = None):
        """发射 pipeline 错误事件"""
        data = {"error": error}
        if step:
            data["step"] = step
        return self.emit(EventType.PIPELINE_ERROR, data)

    def step_start(self, step: int, name: str):
        """发射 Step 开始事件"""
        return self.emit(EventType.STEP_START, {"step": step, "name": name})

    def step_complete(self, step: int, name: str):
        """发射 Step 完成事件"""
        return self.emit(EventType.STEP_COMPLETE, {"step": step, "name": name})

    def platform_start(self, platform: str, profiles: list):
        """发射平台开始事件"""
        return self.emit(EventType.PLATFORM_START, {
            "platform": platform,
            "profile_count": len(profiles),
        })

    def platform_complete(self, platform: str, success: int, failed: int):
        """发射平台完成事件"""
        return self.emit(EventType.PLATFORM_COMPLETE, {
            "platform": platform,
            "success": success,
            "failed": failed,
        })

    def profile_start(self, profile: str, platform: str, image: str):
        """发射 Profile 开始事件"""
        return self.emit(EventType.PROFILE_START, {
            "profile": profile,
            "platform": platform,
            "image": image,
        })

    def profile_success(self, profile: str, platform: str, screenshot: str = None):
        """发射 Profile 成功事件"""
        data = {"profile": profile, "platform": platform}
        if screenshot:
            data["screenshot"] = screenshot
        return self.emit(EventType.PROFILE_SUCCESS, data)

    def profile_failed(self, profile: str, platform: str, error: str, attempt: int = 1):
        """发射 Profile 失败事件"""
        return self.emit(EventType.PROFILE_FAILED, {
            "profile": profile,
            "platform": platform,
            "error": error,
            "attempt": attempt,
        })

    def profile_retry(self, profile: str, platform: str, attempt: int, delay: int = 30):
        """发射 Profile 重试事件"""
        return self.emit(EventType.PROFILE_RETRY, {
            "profile": profile,
            "platform": platform,
            "attempt": attempt,
            "delay_seconds": delay,
        })

    def alert(self, level: str, title: str, details: str, suggestions: list = None):
        """发射告警事件"""
        data = {
            "level": level,
            "title": title,
            "details": details,
        }
        if suggestions:
            data["suggestions"] = suggestions
        return self.emit(EventType.ALERT_TRIGGERED, data)
