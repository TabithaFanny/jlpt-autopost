"""
Monitor Agent - 实时监控代理

独立进程，订阅 Pipeline 事件，提供实时状态和告警
"""

import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict

from ..events import EventQueue, EventEmitter, EventType, PipelineEvent, AgentCommand
from ..step6_monitor_report import TelegramAlerter


class PipelineState:
    """
    Pipeline 实时状态跟踪

    维护当前运行的 Pipeline 的完整状态
    """

    def __init__(self):
        self.reset()

    def reset(self):
        """重置状态"""
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.is_running: bool = False

        # Step 进度
        self.current_step: int = 0
        self.current_step_name: str = ""

        # 发布进度
        self.current_platform: str = ""
        self.current_profile: str = ""
        self.current_image: str = ""

        # 统计
        self.total_profiles: int = 0
        self.success_count: int = 0
        self.failure_count: int = 0
        self.platform_stats: Dict[str, dict] = {}

        # 失败追踪
        self.recent_failures: List[dict] = []  # {"profile", "timestamp", "error"}

        # 控制
        self.paused: bool = False
        self.should_stop: bool = False

        # 事件历史
        self.event_history: List[PipelineEvent] = []

    def update(self, event: PipelineEvent):
        """根据事件更新状态"""
        self.event_history.append(event)

        if event.type == EventType.PIPELINE_START:
            self.start_time = datetime.fromisoformat(event.timestamp)
            self.is_running = True
            if "level" in event.data:
                self.level = event.data["level"]

        elif event.type == EventType.PIPELINE_COMPLETE:
            self.is_running = False
            self.end_time = datetime.fromisoformat(event.timestamp)

        elif event.type == EventType.PIPELINE_ERROR:
            self.is_running = False
            self.end_time = datetime.fromisoformat(event.timestamp)

        elif event.type == EventType.STEP_START:
            self.current_step = event.data.get("step", 0)
            self.current_step_name = event.data.get("name", "")

        elif event.type == EventType.PLATFORM_START:
            self.current_platform = event.data.get("platform", "")
            if self.current_platform not in self.platform_stats:
                self.platform_stats[self.current_platform] = {"success": 0, "failed": 0}

        elif event.type == EventType.PROFILE_START:
            self.current_profile = event.data.get("profile", "")
            self.current_image = event.data.get("image", "")

        elif event.type == EventType.PROFILE_SUCCESS:
            self.success_count += 1
            self.current_profile = ""
            platform = event.data.get("platform", self.current_platform)
            if platform in self.platform_stats:
                self.platform_stats[platform]["success"] += 1

        elif event.type == EventType.PROFILE_FAILED:
            self.failure_count += 1
            self.current_profile = ""
            platform = event.data.get("platform", self.current_platform)
            if platform in self.platform_stats:
                self.platform_stats[platform]["failed"] += 1

            # 记录失败
            self.recent_failures.append({
                "profile": event.data.get("profile", ""),
                "platform": platform,
                "error": event.data.get("error", ""),
                "timestamp": event.timestamp,
            })

            # 只保留最近 10 条失败记录
            if len(self.recent_failures) > 10:
                self.recent_failures = self.recent_failures[-10:]

    @property
    def elapsed_seconds(self) -> float:
        """已运行时间（秒）"""
        if not self.start_time:
            return 0
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()

    def consecutive_failures(self) -> int:
        """计算连续失败次数（从最近往前数）"""
        count = 0
        for evt in reversed(self.event_history):
            if evt.type == EventType.PROFILE_FAILED:
                count += 1
            elif evt.type == EventType.PROFILE_SUCCESS:
                break
        return count

    def recent_failure_count(self, seconds: int = 300) -> int:
        """最近 N 秒内的失败次数"""
        cutoff = datetime.now() - timedelta(seconds=seconds)
        return sum(
            1 for f in self.recent_failures
            if datetime.fromisoformat(f["timestamp"]) >= cutoff
        )

    def to_summary(self) -> str:
        """生成状态摘要"""
        if not self.is_running and not self.start_time:
            return "🛑 Pipeline 未运行"

        status_emoji = "⏸️" if self.paused else "🔄"
        running_text = "已暂停" if self.paused else "运行中"

        lines = [
            f"{status_emoji} *JLPT Pipeline - {running_text}*",
            f"⏱️ 已运行: {self.elapsed_seconds:.0f}s",
            f"📊 进度: {self.success_count + self.failure_count}/{self.total_profiles}",
        ]

        if self.current_step_name:
            lines.append(f"📍 当前: Step {self.current_step} ({self.current_step_name})")

        if self.current_profile:
            lines.append(f"👤 正在发布: {self.current_profile}")

        lines.append("")
        lines.append(f"✅ 成功: {self.success_count}")
        lines.append(f"❌ 失败: {self.failure_count}")

        if self.failure_count > 0:
            rate = self.failure_count / (self.success_count + self.failure_count) * 100
            lines.append(f"📈 失败率: {rate:.1f}%")

        # 最近失败
        if self.recent_failures:
            lines.append("")
            lines.append("🚨 最近失败:")
            for f in self.recent_failures[-3:]:
                lines.append(f"  • {f['profile']}: {f['error'][:30]}...")

        return "\n".join(lines)

    def to_brief_summary(self) -> str:
        """生成简短状态（用于 Telegram 推送）"""
        if not self.is_running:
            return "🛑 Pipeline 空闲"

        return (
            f"🔄 {self.success_count}✅ {self.failure_count}❌ "
            f"| Step{self.current_step} | {self.current_profile or '-'} "
            f"| {self.elapsed_seconds:.0f}s"
        )


class MonitorAgent:
    """
    Monitor Agent - 独立监控进程

    功能:
    - 订阅 Pipeline 事件
    - 维护实时状态
    - 实时告警（P0/P1）
    - 处理人类指令
    """

    def __init__(
        self,
        queue: EventQueue = None,
        alerter: TelegramAlerter = None,
        poll_interval: float = 0.5,
    ):
        """
        Args:
            queue: 事件队列
            alerter: Telegram 告警器
            poll_interval: 轮询间隔（秒）
        """
        self.queue = queue or EventQueue()
        self.alerter = alerter or TelegramAlerter()
        self.poll_interval = poll_interval

        self.state = PipelineState()
        self.running = False

        # 告警阈值
        self.p1_threshold = 2  # 连续 2 次失败触发 P1
        self.p0_threshold = 3  # 连续 3 次失败触发 P0

        # 已触发的告警（防止重复）
        self._p1_triggered_profiles = set()
        self._p0_triggered = False

    def run(self):
        """主循环"""
        self.running = True
        print("=" * 60)
        print("Monitor Agent started")
        print(f"Backend: {self.queue.backend}")
        print(f"P1 threshold: {self.p1_threshold} consecutive failures")
        print(f"Press Ctrl+C to stop")
        print("=" * 60)

        self._print_status()

        while self.running:
            try:
                # 处理事件
                events = self.queue.poll_events(timeout=self.poll_interval)
                for event in events:
                    self._handle_event(event)

                # 处理命令
                commands = self.queue.poll_commands(limit=10)
                for cmd in commands:
                    self._handle_command(cmd)

                # 检查告警条件
                self._check_alerts()

            except KeyboardInterrupt:
                print("\n[INFO] Received Ctrl+C, stopping...")
                self.running = False
            except Exception as e:
                print(f"[ERROR] Main loop error: {e}")

        self._shutdown()

    def _handle_event(self, event: PipelineEvent):
        """处理事件"""
        # 更新状态
        self.state.update(event)

        # 打印事件日志
        self._log_event(event)

    def _log_event(self, event: PipelineEvent):
        """记录事件到控制台"""
        emoji_map = {
            EventType.PIPELINE_START: "🚀",
            EventType.PIPELINE_COMPLETE: "✅",
            EventType.PIPELINE_ERROR: "💥",
            EventType.STEP_START: "▶️",
            EventType.STEP_COMPLETE: "⏹️",
            EventType.PLATFORM_START: "🌐",
            EventType.PLATFORM_COMPLETE: "🌐",
            EventType.PROFILE_START: "👤",
            EventType.PROFILE_SUCCESS: "✅",
            EventType.PROFILE_FAILED: "❌",
            EventType.PROFILE_RETRY: "🔄",
            EventType.ALERT_TRIGGERED: "🚨",
        }

        emoji = emoji_map.get(event.type, "📌")
        data = event.data

        if event.type == EventType.PROFILE_SUCCESS:
            print(f"{emoji} {event.type.value}: {data.get('profile')} on {data.get('platform')}")
        elif event.type == EventType.PROFILE_FAILED:
            print(f"{emoji} {event.type.value}: {data.get('profile')} - {data.get('error', '')[:50]}")
        elif event.type == EventType.STEP_START:
            print(f"{emoji} Step {data.get('step')}: {data.get('name')}")
        elif event.type == EventType.ALERT_TRIGGERED:
            print(f"{emoji} ALERT {data.get('level')}: {data.get('title')}")

    def _handle_command(self, cmd: AgentCommand):
        """处理命令"""
        print(f"[CMD] Received: {cmd.command} {cmd.args}")

        response = None

        if cmd.command == "/status":
            response = self.state.to_summary()

        elif cmd.command == "/pause":
            self.state.paused = True
            response = "⏸️ Pipeline 已暂停"

        elif cmd.command == "/resume":
            self.state.paused = False
            response = "▶️ Pipeline 已恢复"

        elif cmd.command == "/stop":
            self.state.should_stop = True
            response = "🛑 Pipeline 将在当前步骤后停止"

        elif cmd.command == "/retry":
            profile = cmd.args.strip()
            if profile:
                # 发送重试命令到队列
                self.queue.emit(EventType.COMMAND_RECEIVED, {
                    "command": "/retry",
                    "target": profile,
                })
                response = f"🔄 发送重试命令: {profile}"
            else:
                response = "⚠️ 请指定 profile: /retry ig_profile_1"

        elif cmd.command == "/broadcast":
            # 广播当前状态
            response = self.state.to_summary()

        else:
            response = f"⚠️ 未知命令: {cmd.command}"

        # 标记命令已处理
        self.queue.mark_command_processed(cmd.command_id)

        # 发送响应
        if response and self.alerter:
            self.alerter.send_message(response)

        # 打印状态
        self._print_status()

    def _check_alerts(self):
        """检查告警条件"""
        if not self.state.is_running:
            return

        # P0: 连续 3 次失败
        consecutive = self.state.consecutive_failures()
        if consecutive >= self.p0_threshold and not self._p0_triggered:
            self._p0_triggered = True
            self.alerter.send_alert(
                level="P0",
                title="连续发布失败",
                details=f"连续 {consecutive} 次发布全部失败，请立即检查系统！",
                suggestions=[
                    "检查 OpenClaw 连接状态",
                    "检查网络和代理",
                    "检查账号状态",
                ]
            )

        # P1: 单次重试失败
        for failure in self.state.recent_failures[-self.state.failure_count:]:
            profile = failure.get("profile", "")
            if profile and profile not in self._p1_triggered_profiles:
                if consecutive >= self.p1_threshold:
                    self._p1_triggered_profiles.add(profile)
                    self.alerter.send_alert(
                        level="P1",
                        title=f"Profile {profile} 连续失败",
                        details=f"错误: {failure.get('error', 'Unknown')}",
                        suggestions=[
                            "检查该 Profile 的登录状态",
                            "检查是否被平台限流",
                        ]
                    )

        # 实时状态推送（每 30 秒或重要事件后）
        if self.state.failure_count > 0 and self.state.success_count == 0:
            # 全失败状态，实时告警
            if self.state.elapsed_seconds % 30 < self.poll_interval:
                msg = f"🚨 全部失败！({self.state.failure_count}次) 已运行 {self.state.elapsed_seconds:.0f}s"
                self.alerter.send_message(msg)

    def _print_status(self):
        """打印当前状态"""
        print("\n" + "-" * 40)
        print(self.state.to_summary())
        print("-" * 40)

    def _shutdown(self):
        """关闭"""
        self.running = False
        self.queue.close()
        print("[OK] Monitor Agent stopped")


def run_monitor():
    """便捷入口"""
    import argparse

    parser = argparse.ArgumentParser(description="JLPT Monitor Agent")
    parser.add_argument("--backend", choices=["redis", "sqlite", "auto"], default="auto", help="Event queue backend")
    parser.add_argument("--db-path", default="output/events.db", help="SQLite DB path")
    parser.add_argument("--poll-interval", type=float, default=0.5, help="Poll interval in seconds")

    args = parser.parse_args()

    queue = EventQueue(backend=args.backend, db_path=args.db_path)
    alerter = TelegramAlerter()
    agent = MonitorAgent(queue=queue, alerter=alerter, poll_interval=args.poll_interval)

    try:
        agent.run()
    except KeyboardInterrupt:
        print("\n[INFO] Shutting down...")


if __name__ == "__main__":
    run_monitor()
