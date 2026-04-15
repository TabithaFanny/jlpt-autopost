# Monitor Agent 代码审查报告

## 📋 交互流程图

```
┌─────────────────────────────────────────────────────────────────┐
│  1. Pipeline 启动 (main_pipeline.py)                             │
│     python run.py --n 6 --level N1 --events                     │
│                                                                  │
│     ✓ 初始化 EventQueue (auto-detect Redis/SQLite)              │
│     ✓ 创建 EventEmitter(queue, enabled=True)                    │
│     ✓ 发射 pipeline:start 事件                                  │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. EventEmitter 发射事件 (event_emitter.py)                    │
│                                                                  │
│     emit(EventType.PIPELINE_START, {"date": "2024-01-01"})     │
│       ↓                                                          │
│     创建 PipelineEvent 对象                                      │
│       ↓                                                          │
│     queue.publish(event)                                        │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. EventQueue 存储事件 (event_queue.py)                        │
│                                                                  │
│     Redis 模式:                                                  │
│       redis.publish("jlpt:events", json.dumps(event))          │
│                                                                  │
│     SQLite 模式:                                                 │
│       INSERT INTO events (type, timestamp, data, ...)          │
│       VALUES (?, ?, ?, ...)                                     │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  4. Monitor Agent 轮询事件 (monitor_agent.py)                   │
│     python run_monitor.py                                       │
│                                                                  │
│     while running:                                              │
│       events = queue.poll_events(timeout=0.5)                  │
│       for event in events:                                      │
│         state.update(event)  # 更新状态                         │
│         _log_event(event)    # 打印日志                         │
│         _check_alerts()      # 检查告警                         │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  5. Profile 发布流程 (step5_multi_platform_publish.py)          │
│                                                                  │
│     for platform in ["instagram", "xiaohongshu", "video"]:     │
│       events.platform_start(platform, profiles)                │
│                                                                  │
│       for profile in profiles:                                  │
│         events.profile_start(profile, platform, image)         │
│         ↓                                                        │
│         result = publish_single(profile, image, content)       │
│         ↓                                                        │
│         if success:                                             │
│           events.profile_success(profile, platform)            │
│         else:                                                   │
│           events.profile_failed(profile, platform, error)      │
│           ↓                                                      │
│           if attempt < 3:                                       │
│             events.profile_retry(profile, platform, attempt)   │
│                                                                  │
│       events.platform_complete(platform, success, failed)      │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  6. Monitor Agent 实时告警                                       │
│                                                                  │
│     _check_alerts():                                            │
│       if consecutive_failures >= 3:                             │
│         alerter.send_alert(level="P0", title="连续发布失败")    │
│                                                                  │
│       if consecutive_failures >= 2:                             │
│         alerter.send_alert(level="P1", title="Profile 连续失败")│
└─────────────────────────────────────────────────────────────────┘
```

---

## ✅ 架构优点

### 1. 解耦设计
- Pipeline 和 Monitor Agent 完全独立
- 通过消息队列通信，无直接依赖
- 向后兼容（`--events` 可选）

### 2. 双后端支持
- Redis: 实时 Pub/Sub，低延迟
- SQLite: 持久化，无需额外服务

### 3. 事件粒度合理
- Pipeline 级别：整体进度
- Step 级别：步骤进度
- Platform 级别：平台统计
- Profile 级别：详细发布结果

### 4. 重试机制完善
- 最多 3 次重试
- 发射 `profile_retry` 事件
- 30 秒延迟

---

## 🐛 发现的问题

### ❌ P0 - 严重 Bug

#### 问题 1: `duration` 变量未定义就使用

**位置**: `src/main_pipeline.py:374`

```python
# 错误代码
if self.events:
    self.events.pipeline_complete(
        duration=duration,  # ❌ duration 未定义！
        success_count=...,
        failure_count=...,
    )

# duration 在第 399 行才计算
duration = (pipeline_end - pipeline_start).total_seconds()
```

**影响**: Pipeline 运行时会抛出 `NameError: name 'duration' is not defined`

**修复方案**:
```python
# 在 try 块开始时记录时间
pipeline_start = datetime.now()

# 在 pipeline_complete 之前计算 duration
except Exception as e:
    # ... 错误处理 ...
else:
    # 成功完成
    pipeline_end = datetime.now()
    duration = (pipeline_end - pipeline_start).total_seconds()

    if self.events:
        self.events.pipeline_complete(
            duration=duration,
            success_count=...,
            failure_count=...,
        )
```

---

### ⚠️ P1 - 重要问题

#### 问题 2: SQLite 多进程并发问题

**位置**: `src/events/event_queue.py:92-93`

```python
self._sqlite_conn = sqlite3.connect(self._sqlite_path, check_same_thread=False)
self._sqlite_lock = threading.Lock()
```

**问题**:
- `threading.Lock()` 只在单进程内有效
- Pipeline 和 Monitor Agent 是不同进程
- 可能出现 `database is locked` 错误

**影响**: 高并发场景下可能丢失事件或命令

**修复方案**:
```python
# 方案 1: 使用 SQLite 的 WAL 模式（推荐）
self._sqlite_conn = sqlite3.connect(
    self._sqlite_path,
    check_same_thread=False,
    timeout=10.0  # 等待锁超时
)
# 启用 WAL 模式（Write-Ahead Logging）
self._sqlite_conn.execute("PRAGMA journal_mode=WAL")

# 方案 2: 添加重试逻辑
def _sqlite_publish(self, event):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            with self._sqlite_lock:
                cursor = self._sqlite_conn.cursor()
                cursor.execute(...)
                self._sqlite_conn.commit()
                return cursor.lastrowid
        except sqlite3.OperationalError as e:
            if "locked" in str(e) and attempt < max_retries - 1:
                time.sleep(0.1 * (attempt + 1))
            else:
                raise
```

#### 问题 3: 告警状态未持久化

**位置**: `src/agents/monitor_agent.py:226-227`

```python
self._p1_triggered_profiles = set()
self._p0_triggered = False
```

**问题**:
- Monitor Agent 重启后，告警状态丢失
- 可能重复发送告警

**影响**: 用户收到重复告警，造成干扰

**修复方案**:
```python
# 将告警状态存储到 SQLite
def _init_alert_state(self):
    cursor = self.queue._sqlite_conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alert_state (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT
        )
    """)

    # 读取状态
    cursor.execute("SELECT value FROM alert_state WHERE key = 'p1_triggered_profiles'")
    row = cursor.fetchone()
    if row:
        self._p1_triggered_profiles = set(json.loads(row[0]))

def _save_alert_state(self):
    cursor = self.queue._sqlite_conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO alert_state (key, value, updated_at)
        VALUES (?, ?, ?)
    """, (
        'p1_triggered_profiles',
        json.dumps(list(self._p1_triggered_profiles)),
        datetime.now().isoformat()
    ))
    self.queue._sqlite_conn.commit()
```

---

### 💡 P2 - 改进建议

#### 建议 1: 添加事件 ID 去重

**问题**: 如果 Pipeline 重启或网络抖动，可能重复发送事件

**建议**:
```python
# event_queue.py
def _sqlite_publish(self, event):
    try:
        cursor.execute(
            "INSERT INTO events (type, timestamp, data, source, event_id) VALUES (?, ?, ?, ?, ?)",
            (event.type.value, event.timestamp, json.dumps(event.data), event.source, event.event_id)
        )
    except sqlite3.IntegrityError:
        # event_id 已存在，跳过
        print(f"[WARN] Duplicate event: {event.event_id}")
        return None
```

#### 建议 2: 添加心跳检测

**问题**: 无法判断 Pipeline 是否还在运行

**建议**:
```python
# 在 Pipeline 主循环中定期发送心跳
if self.events:
    self.events.emit(EventType.HEARTBEAT, {"timestamp": datetime.now().isoformat()})

# Monitor Agent 检测心跳超时
def _check_heartbeat(self):
    if self.state.is_running:
        last_heartbeat = self.state.last_heartbeat_time
        if datetime.now() - last_heartbeat > timedelta(minutes=5):
            self.alerter.send_alert(
                level="P1",
                title="Pipeline 心跳超时",
                details="5 分钟内未收到心跳信号，Pipeline 可能已崩溃"
            )
```

#### 建议 3: 添加事件统计和监控

**建议**:
```python
# Monitor Agent 添加统计面板
def get_statistics(self) -> dict:
    return {
        "total_events": len(self.state.event_history),
        "events_per_minute": self._calculate_event_rate(),
        "average_publish_time": self._calculate_avg_publish_time(),
        "platform_stats": self.state.platform_stats,
    }
```

#### 建议 4: 优化轮询性能

**问题**: 默认 0.5 秒轮询可能导致高 CPU 使用

**建议**:
```python
# 使用自适应轮询间隔
def run(self):
    idle_count = 0
    while self.running:
        events = self.queue.poll_events(timeout=self.poll_interval)

        if events:
            idle_count = 0
            self.poll_interval = 0.1  # 有事件时快速轮询
        else:
            idle_count += 1
            if idle_count > 10:
                self.poll_interval = min(2.0, self.poll_interval * 1.5)  # 逐渐降低频率
```

---

## 🔍 代码质量检查

### ✅ 良好实践

1. **类型提示**: 使用了 `TYPE_CHECKING` 避免循环导入
2. **异常处理**: 主循环有完善的异常捕获
3. **日志输出**: 关键步骤都有日志
4. **测试覆盖**: 有完整的测试套件

### ⚠️ 需要改进

1. **日志级别**: 使用 `print()` 而不是 `logging` 模块
2. **配置管理**: 硬编码的配置（如重试次数、延迟时间）
3. **文档字符串**: 部分方法缺少详细的 docstring
4. **类型注解**: 部分方法缺少返回类型注解

---

## 🚀 真实 API 测试前的检查清单

### 必须修复（P0）

- [ ] **修复 `duration` 变量未定义 bug**
  - 文件: `src/main_pipeline.py:374`
  - 优先级: 🔴 P0
  - 影响: Pipeline 无法正常运行

### 强烈建议（P1）

- [ ] **启用 SQLite WAL 模式**
  - 文件: `src/events/event_queue.py:92`
  - 优先级: 🟡 P1
  - 影响: 避免 `database is locked` 错误

- [ ] **添加 SQLite 重试逻辑**
  - 文件: `src/events/event_queue.py:119-129`
  - 优先级: 🟡 P1
  - 影响: 提高并发稳定性

- [ ] **检查 TelegramAlerter 初始化**
  - 文件: `src/agents/monitor_agent.py:215`
  - 优先级: 🟡 P1
  - 影响: 确保告警能正常发送

### 可选优化（P2）

- [ ] 添加事件去重
- [ ] 添加心跳检测
- [ ] 优化轮询性能
- [ ] 使用 `logging` 模块

---

## 📝 测试建议

### 1. 单元测试

```bash
# 已有测试套件
python3 test_monitor.py
```

### 2. 集成测试

```bash
# Terminal 1: 启动 Monitor Agent
python3 run_monitor.py --backend sqlite --poll-interval 0.1

# Terminal 2: 运行 Pipeline（小规模测试）
python3 run.py --n 2 --level N3 --events

# 观察 Monitor Agent 输出，确认：
# ✓ 事件正常接收
# ✓ 状态正确更新
# ✓ 告警正常触发
```

### 3. 压力测试

```bash
# 模拟大规模发布
python3 run.py --n 20 --events

# 观察：
# - SQLite 是否出现 locked 错误
# - Monitor Agent 是否有延迟
# - 内存和 CPU 使用情况
```

### 4. 故障恢复测试

```bash
# 测试 1: Pipeline 中途崩溃
# 1. 启动 Pipeline
# 2. 中途 Ctrl+C 停止
# 3. 重新启动 Pipeline
# 4. 确认 Monitor Agent 能正确处理

# 测试 2: Monitor Agent 重启
# 1. 启动 Pipeline
# 2. 中途重启 Monitor Agent
# 3. 确认能继续接收事件
```

---

## 🎯 总结

### 当前状态
- ✅ 架构设计合理
- ✅ 核心功能完整
- ✅ 测试覆盖充分
- ❌ 有 1 个严重 bug（P0）
- ⚠️ 有 2 个重要问题（P1）

### 建议行动

1. **立即修复 P0 bug**（5 分钟）
2. **启用 SQLite WAL 模式**（2 分钟）
3. **运行集成测试**（10 分钟）
4. **小规模真实 API 测试**（n=2, 2 个 profile）
5. **观察日志和告警**
6. **逐步扩大规模**

### 风险评估

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|---------|
| SQLite 锁冲突 | 中 | 中 | 启用 WAL 模式 + 重试逻辑 |
| 告警重复发送 | 低 | 低 | 持久化告警状态 |
| OpenClaw 连接失败 | 高 | 高 | 完善错误处理 + 重试机制 |
| 平台限流 | 高 | 中 | 随机延迟 + 降低频率 |

---

**准备好进行真实 API 测试了吗？建议先修复 P0 bug，然后从小规模开始测试！** 🚀
