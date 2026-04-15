# Monitor Agent 使用指南

## 概述

Monitor Agent 是 JLPT AutoPost 的实时监控系统，作为独立进程运行，提供：

- ✅ **实时状态监控**：Pipeline 执行进度、成功/失败统计
- 🚨 **智能告警**：P0/P1/P2 级别告警，连续失败自动触发
- 🎮 **人机交互**：通过命令控制 Pipeline（暂停/恢复/重试）
- 📊 **状态追踪**：详细的事件历史和失败分析

---

## 快速开始

### 1. 启动 Monitor Agent（独立终端）

```bash
# 自动检测后端（优先 Redis，否则 SQLite）
python3 run_monitor.py

# 强制使用 SQLite
python3 run_monitor.py --backend sqlite

# 自定义轮询间隔（默认 0.5 秒）
python3 run_monitor.py --poll-interval 0.1
```

### 2. 运行 Pipeline（另一个终端）

```bash
# 启用事件发射（必须）
python3 run.py --n 6 --level N1 --events

# 不加 --events 参数时，Pipeline 正常运行但不发射事件
python3 run.py --n 6 --level N1
```

### 3. 实时监控

Monitor Agent 会自动显示：

```
============================================================
Monitor Agent started
Backend: sqlite
P1 threshold: 2 consecutive failures
Press Ctrl+C to stop
============================================================

🔄 *JLPT Pipeline - 运行中*
⏱️ 已运行: 45s
📊 进度: 8/12
📍 当前: Step 7 (publish_all)
👤 正在发布: ig_profile_3

✅ 成功: 6
❌ 失败: 2
📈 失败率: 25.0%

🚨 最近失败:
  • ig_profile_2: Connection timeout...
  • xhs_profile_1: Auth failed...
```

---

## 架构说明

```
┌─────────────────────────────────────────────────────────┐
│  JLPT Pipeline (Publisher)                              │
│  - 发射事件到消息队列                                    │
└────────────────────┬────────────────────────────────────┘
                     │ real-time events
                     ▼
┌─────────────────────────────────────────────────────────┐
│  消息队列 (Redis Pub/Sub 或 SQLite Polling)              │
│  - events 表：存储所有事件                               │
│  - commands 表：存储人类指令                             │
└────────────────────┬────────────────────────────────────┘
                     │ subscribe/poll
                     ▼
┌─────────────────────────────────────────────────────────┐
│  Monitor Agent (独立进程)                                │
│  - 实时状态面板                                          │
│  - 告警决策引擎                                          │
│  - 命令处理器                                            │
└─────────────────────────────────────────────────────────┘
```

### 事件类型

| 事件类型 | 说明 | 数据字段 |
|---------|------|---------|
| `pipeline:start` | Pipeline 开始 | `date`, `level` |
| `pipeline:complete` | Pipeline 完成 | `duration`, `success_count`, `failure_count` |
| `pipeline:error` | Pipeline 错误 | `error`, `step` |
| `step:start` | 步骤开始 | `step`, `name` |
| `step:complete` | 步骤完成 | `step`, `name` |
| `platform:start` | 平台发布开始 | `platform`, `profiles` |
| `platform:complete` | 平台发布完成 | `platform`, `success`, `failed` |
| `profile:start` | Profile 发布开始 | `profile`, `platform`, `image` |
| `profile:success` | Profile 发布成功 | `profile`, `platform` |
| `profile:failed` | Profile 发布失败 | `profile`, `platform`, `error`, `attempt` |
| `profile:retry` | Profile 重试 | `profile`, `platform`, `attempt` |
| `alert:triggered` | 告警触发 | `level`, `title`, `details` |

---

## 命令参考

### 通过 Python 发送命令

```python
from src.events import EventQueue

queue = EventQueue()

# 查询状态
queue.send_command("/status")

# 暂停 Pipeline
queue.send_command("/pause")

# 恢复 Pipeline
queue.send_command("/resume")

# 停止 Pipeline（当前步骤后）
queue.send_command("/stop")

# 重试失败的 Profile
queue.send_command("/retry", "ig_profile_2")

# 广播当前状态
queue.send_command("/broadcast")
```

### 命令说明

| 命令 | 参数 | 说明 |
|-----|------|------|
| `/status` | 无 | 返回当前 Pipeline 状态摘要 |
| `/pause` | 无 | 暂停 Pipeline（不会立即停止，等待当前任务完成） |
| `/resume` | 无 | 恢复已暂停的 Pipeline |
| `/stop` | 无 | 停止 Pipeline（当前步骤后） |
| `/retry` | `profile_name` | 重试指定 Profile 的发布 |
| `/broadcast` | 无 | 广播当前状态到 Telegram |

---

## 告警级别

### P0 - 严重告警（立即处理）

**触发条件**：连续 3 次发布全部失败

**示例**：
```
🚨 P0 告警：连续发布失败
连续 3 次发布全部失败，请立即检查系统！

建议：
- 检查 OpenClaw 连接状态
- 检查网络和代理
- 检查账号状态
```

### P1 - 重要告警（尽快处理）

**触发条件**：单个 Profile 连续 2 次失败

**示例**：
```
🚨 P1 告警：Profile ig_profile_2 连续失败
错误: Connection timeout

建议：
- 检查该 Profile 的登录状态
- 检查是否被平台限流
```

### P2 - 一般告警（关注即可）

**触发条件**：成功率低于 90%

**示例**：
```
⚠️ P2 告警：发布成功率偏低
当前成功率: 75.0%

建议：
- 检查网络稳定性
- 检查账号健康度
```

---

## 使用场景

### 场景 1：长时间运行监控

```bash
# Terminal 1: 启动 Monitor Agent
python3 run_monitor.py

# Terminal 2: 运行 Pipeline（2 小时+）
python3 run.py --n 100 --events

# Monitor Agent 会实时显示进度，失败时立即告警
```

### 场景 2：调试失败问题

```bash
# 启动 Monitor Agent
python3 run_monitor.py --poll-interval 0.1

# 运行 Pipeline
python3 run.py --n 6 --level N3 --events

# 观察 Monitor Agent 输出，定位失败原因
```

### 场景 3：人工干预

```python
# 发现某个 Profile 连续失败，手动重试
from src.events import EventQueue
queue = EventQueue()
queue.send_command("/retry", "ig_profile_2")

# 或者暂停 Pipeline，检查问题后恢复
queue.send_command("/pause")
# ... 检查问题 ...
queue.send_command("/resume")
```

### 场景 4：测试和验证

```bash
# 运行测试套件
python3 test_monitor.py

# 输出：
# ✅ PASS - 事件发射和接收
# ✅ PASS - 状态跟踪
# ✅ PASS - 告警条件触发
# ✅ PASS - 命令处理
# ✅ PASS - 完整集成测试
```

---

## 后端选择

### Redis（推荐）

**优点**：
- 真正的 Pub/Sub，实时性最好
- 支持多个 Monitor Agent 同时订阅
- 性能高，延迟低

**安装**：
```bash
# macOS
brew install redis
brew services start redis

# Ubuntu
sudo apt install redis-server
sudo systemctl start redis

# Python 依赖
pip install redis
```

**使用**：
```bash
python3 run_monitor.py --backend redis
```

### SQLite（默认）

**优点**：
- 无需额外安装
- 数据持久化，可恢复状态
- 适合单机部署

**缺点**：
- 轮询模式，有延迟（默认 0.5 秒）
- 不支持多个 Monitor Agent

**使用**：
```bash
python3 run_monitor.py --backend sqlite
```

---

## 故障排查

### 问题 1：Monitor Agent 收不到事件

**检查**：
1. Pipeline 是否加了 `--events` 参数？
2. 后端是否正常？（Redis 是否启动？SQLite 文件是否可写？）
3. 轮询间隔是否太长？

**解决**：
```bash
# 确保 Pipeline 启用事件
python3 run.py --n 6 --events

# 检查 Redis 状态
redis-cli ping  # 应该返回 PONG

# 缩短轮询间隔
python3 run_monitor.py --poll-interval 0.1
```

### 问题 2：告警没有触发

**检查**：
1. Telegram Bot Token 是否配置？
2. 失败次数是否达到阈值？（P0: 3 次，P1: 2 次）

**解决**：
```bash
# 检查环境变量
echo $TELEGRAM_BOT_TOKEN
echo $TELEGRAM_CHAT_ID

# 查看 Monitor Agent 日志
# 应该看到 "🚨 ALERT P0: ..." 输出
```

### 问题 3：命令不生效

**检查**：
1. 命令是否正确发送到队列？
2. Monitor Agent 是否正在运行？

**解决**：
```python
# 测试命令发送
from src.events import EventQueue
queue = EventQueue()
queue.send_command("/status")

# 检查命令是否入队
commands = queue.poll_commands()
print(commands)  # 应该看到 /status 命令
```

---

## 性能优化

### 1. 调整轮询间隔

```bash
# 更快的响应（更高 CPU 使用）
python3 run_monitor.py --poll-interval 0.1

# 更低的 CPU 使用（更慢响应）
python3 run_monitor.py --poll-interval 1.0
```

### 2. 使用 Redis

```bash
# Redis 模式下，实时性最好，CPU 使用最低
python3 run_monitor.py --backend redis
```

### 3. 限制事件历史

```python
# 在 PipelineState 中，只保留最近 100 个事件
if len(self.event_history) > 100:
    self.event_history = self.event_history[-100:]
```

---

## 扩展功能

### 1. Telegram Bot 集成

```python
# 在 monitor_agent.py 中添加
from telegram import Bot

class MonitorAgent:
    def __init__(self, ..., telegram_bot: Bot = None):
        self.telegram_bot = telegram_bot

    def _handle_event(self, event):
        # ... 现有逻辑 ...

        # 实时推送到 Telegram
        if event.type == EventType.PROFILE_FAILED:
            self.telegram_bot.send_message(
                chat_id=CHAT_ID,
                text=f"❌ {event.data['profile']} 发布失败"
            )
```

### 2. Web Dashboard

```python
# 使用 Flask 提供 Web 界面
from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/api/status")
def get_status():
    return jsonify(agent.state.to_dict())

@app.route("/api/events")
def get_events():
    return jsonify([e.to_dict() for e in agent.state.event_history])
```

### 3. 多 Agent 协作

```python
# Agent 1: 监控 Instagram
agent1 = MonitorAgent(event_types=[EventType.PROFILE_START, EventType.PROFILE_FAILED])
agent1.filter_platform = "instagram"

# Agent 2: 监控 Xiaohongshu
agent2 = MonitorAgent(event_types=[EventType.PROFILE_START, EventType.PROFILE_FAILED])
agent2.filter_platform = "xiaohongshu"
```

---

## 最佳实践

1. **始终启动 Monitor Agent**：即使不需要实时监控，也建议启动 Agent 记录事件历史
2. **使用 Redis**：生产环境推荐使用 Redis，性能和实时性更好
3. **设置告警阈值**：根据实际情况调整 P0/P1 阈值（默认 3/2）
4. **定期清理数据**：SQLite 模式下，定期清理旧事件避免数据库过大
5. **监控 Agent 本身**：使用 systemd 或 supervisor 确保 Agent 持续运行

---

## 文件结构

```
src/
├── events/
│   ├── __init__.py           # 包导出
│   ├── event_types.py        # 事件类型定义
│   ├── event_emitter.py      # 事件发射器
│   └── event_queue.py        # 消息队列（Redis/SQLite）
├── agents/
│   ├── __init__.py           # 包导出
│   └── monitor_agent.py      # Monitor Agent 主逻辑
├── main_pipeline.py          # Pipeline（已集成事件）
└── step5_multi_platform_publish.py  # 发布模块（已集成事件）

run_monitor.py                # Monitor Agent 入口
test_monitor.py               # 测试套件
output/
└── events.db                 # SQLite 数据库（自动创建）
```

---

## 常见问题

**Q: Monitor Agent 可以在 Pipeline 运行后启动吗？**

A: 可以。SQLite 模式下，事件会持久化，Agent 启动后可以读取历史事件。Redis 模式下只能接收启动后的事件。

**Q: 可以同时运行多个 Monitor Agent 吗？**

A: Redis 模式支持，SQLite 模式不支持（会有并发问题）。

**Q: 如何禁用事件系统？**

A: 不加 `--events` 参数即可，Pipeline 会正常运行，不发射事件。

**Q: 事件数据会占用多少空间？**

A: 每个事件约 200-500 字节，1000 个事件约 0.5 MB。建议定期清理旧数据。

**Q: 可以自定义告警规则吗？**

A: 可以。修改 `monitor_agent.py` 中的 `_check_alerts()` 方法，添加自定义规则。

---

## 更新日志

### v1.0.0 (2024-01-01)

- ✅ 初始版本
- ✅ 支持 Redis 和 SQLite 双后端
- ✅ 实时状态监控
- ✅ P0/P1/P2 告警
- ✅ 命令处理（/status, /pause, /resume, /retry）
- ✅ 完整测试套件

---

## 贡献

欢迎提交 Issue 和 Pull Request！

## 许可证

MIT License
