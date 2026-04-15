#!/usr/bin/env python3
"""
Monitor Agent 测试脚本

测试场景：
1. 事件发射和接收
2. 状态跟踪
3. 告警触发
4. 命令处理
"""

import sys
import os
import time
from datetime import datetime

# 确保 src 在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.events import EventQueue, EventEmitter, EventType


def test_event_emission():
    """测试 1: 事件发射和接收"""
    print("\n" + "=" * 60)
    print("测试 1: 事件发射和接收")
    print("=" * 60)

    queue = EventQueue(backend="sqlite", db_path="output/test_events.db")
    emitter = EventEmitter(queue, enabled=True)

    # 发射测试事件
    print("\n[发射] Pipeline 开始事件...")
    emitter.pipeline_start(date="2024-01-01", level="N1")

    print("[发射] Step 开始事件...")
    emitter.step_start(1, "load_sample")

    print("[发射] Profile 成功事件...")
    emitter.profile_success("ig_profile_1", "instagram")

    print("[发射] Profile 失败事件...")
    emitter.profile_failed("ig_profile_2", "instagram", "Connection timeout")

    # 轮询事件
    print("\n[轮询] 等待事件...")
    time.sleep(0.5)
    events = queue.poll_events(timeout=2, limit=10)

    print(f"\n[结果] 接收到 {len(events)} 个事件:")
    for i, event in enumerate(events, 1):
        print(f"  {i}. {event.type.value} | {event.data}")

    queue.close()
    return len(events) == 4


def test_state_tracking():
    """测试 2: 状态跟踪"""
    print("\n" + "=" * 60)
    print("测试 2: 状态跟踪")
    print("=" * 60)

    from src.agents.monitor_agent import PipelineState
    from src.events import PipelineEvent

    state = PipelineState()

    # 模拟事件序列
    events = [
        PipelineEvent(EventType.PIPELINE_START, datetime.now().isoformat(), {"date": "2024-01-01"}, "test"),
        PipelineEvent(EventType.STEP_START, datetime.now().isoformat(), {"step": 1, "name": "load_sample"}, "test"),
        PipelineEvent(EventType.PROFILE_START, datetime.now().isoformat(), {"profile": "ig_1", "platform": "instagram"}, "test"),
        PipelineEvent(EventType.PROFILE_SUCCESS, datetime.now().isoformat(), {"profile": "ig_1", "platform": "instagram"}, "test"),
        PipelineEvent(EventType.PROFILE_START, datetime.now().isoformat(), {"profile": "ig_2", "platform": "instagram"}, "test"),
        PipelineEvent(EventType.PROFILE_FAILED, datetime.now().isoformat(), {"profile": "ig_2", "platform": "instagram", "error": "Timeout"}, "test"),
        PipelineEvent(EventType.PROFILE_START, datetime.now().isoformat(), {"profile": "ig_3", "platform": "instagram"}, "test"),
        PipelineEvent(EventType.PROFILE_FAILED, datetime.now().isoformat(), {"profile": "ig_3", "platform": "instagram", "error": "Auth failed"}, "test"),
    ]

    print("\n[模拟] 处理事件序列...")
    for event in events:
        state.update(event)
        time.sleep(0.1)

    print(f"\n[状态] 运行中: {state.is_running}")
    print(f"[状态] 当前步骤: Step {state.current_step} ({state.current_step_name})")
    print(f"[状态] 成功: {state.success_count}")
    print(f"[状态] 失败: {state.failure_count}")
    print(f"[状态] 连续失败: {state.consecutive_failures()}")

    print("\n[摘要]")
    print(state.to_summary())

    return state.consecutive_failures() == 2 and state.success_count == 1 and state.failure_count == 2


def test_alert_conditions():
    """测试 3: 告警条件"""
    print("\n" + "=" * 60)
    print("测试 3: 告警条件触发")
    print("=" * 60)

    from src.agents.monitor_agent import PipelineState
    from src.events import PipelineEvent

    state = PipelineState()

    # 模拟连续失败
    print("\n[模拟] 连续 3 次失败...")
    for i in range(3):
        event = PipelineEvent(
            EventType.PROFILE_FAILED,
            datetime.now().isoformat(),
            {"profile": f"profile_{i}", "platform": "instagram", "error": "Test error"},
            "test"
        )
        state.update(event)

    consecutive = state.consecutive_failures()
    print(f"\n[结果] 连续失败次数: {consecutive}")

    if consecutive >= 3:
        print("[告警] 🚨 P0 告警应该触发！")
        return True
    else:
        print("[告警] ⚠️ P0 告警未触发")
        return False


def test_command_processing():
    """测试 4: 命令处理"""
    print("\n" + "=" * 60)
    print("测试 4: 命令处理")
    print("=" * 60)

    queue = EventQueue(backend="sqlite", db_path="output/test_events.db")

    # 发送命令
    print("\n[发送] 命令: /status")
    queue.send_command("/status")

    print("[发送] 命令: /pause")
    queue.send_command("/pause")

    print("[发送] 命令: /retry ig_profile_1")
    queue.send_command("/retry", "ig_profile_1")

    # 轮询命令
    print("\n[轮询] 等待命令...")
    time.sleep(0.5)
    commands = queue.poll_commands(limit=10)

    print(f"\n[结果] 接收到 {len(commands)} 个命令:")
    for i, cmd in enumerate(commands, 1):
        print(f"  {i}. {cmd.command} {cmd.args} (status: {cmd.status})")
        queue.mark_command_processed(cmd.command_id)

    queue.close()
    return len(commands) == 3


def test_full_integration():
    """测试 5: 完整集成测试"""
    print("\n" + "=" * 60)
    print("测试 5: 完整集成测试")
    print("=" * 60)

    queue = EventQueue(backend="sqlite", db_path="output/test_events.db")
    emitter = EventEmitter(queue, enabled=True)

    print("\n[场景] 模拟完整 Pipeline 执行...")

    # Pipeline 开始
    emitter.pipeline_start(date="2024-01-01", level="N1")

    # Step 1
    emitter.step_start(1, "load_sample")
    time.sleep(0.1)
    emitter.step_complete(1, "load_sample")

    # 发布到多个 profile
    profiles = [
        ("ig_profile_1", "instagram", True),
        ("ig_profile_2", "instagram", False),
        ("xhs_profile_1", "xiaohongshu", True),
        ("xhs_profile_2", "xiaohongshu", False),
    ]

    for profile, platform, success in profiles:
        emitter.profile_start(profile, platform, "test.jpg")
        time.sleep(0.1)
        if success:
            emitter.profile_success(profile, platform)
        else:
            emitter.profile_failed(profile, platform, "Test error")

    # Pipeline 完成
    emitter.pipeline_complete(duration=10.5, success_count=2, failure_count=2)

    # 轮询所有事件
    print("\n[轮询] 收集所有事件...")
    time.sleep(0.5)
    events = queue.poll_events(timeout=2, limit=100)

    print(f"\n[结果] 总共 {len(events)} 个事件:")
    event_types = {}
    for event in events:
        event_type = event.type.value
        event_types[event_type] = event_types.get(event_type, 0) + 1

    for event_type, count in sorted(event_types.items()):
        print(f"  - {event_type}: {count}")

    queue.close()
    return len(events) >= 10


def run_all_tests():
    """运行所有测试"""
    print("\n" + "#" * 60)
    print("# Monitor Agent 测试套件")
    print("#" * 60)

    tests = [
        ("事件发射和接收", test_event_emission),
        ("状态跟踪", test_state_tracking),
        ("告警条件触发", test_alert_conditions),
        ("命令处理", test_command_processing),
        ("完整集成测试", test_full_integration),
    ]

    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n[错误] {name} 失败: {e}")
            results.append((name, False))

    # 总结
    print("\n" + "#" * 60)
    print("# 测试结果总结")
    print("#" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")

    print(f"\n总计: {passed}/{total} 通过")

    if passed == total:
        print("\n🎉 所有测试通过！")
        return 0
    else:
        print(f"\n⚠️ {total - passed} 个测试失败")
        return 1


if __name__ == "__main__":
    sys.exit(run_all_tests())
