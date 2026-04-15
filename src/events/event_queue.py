"""
事件队列 - Redis Pub/Sub 或 SQLite 实现
"""

import json
import os
import time
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Generator, List, Optional

from .event_types import PipelineEvent, AgentCommand, EventType


class EventQueue:
    """
    事件队列，支持 Redis 和 SQLite 两种后端

    优先使用 Redis（如果可用），否则使用 SQLite
    """

    def __init__(self, backend: str = "auto", db_path: str = None):
        """
        Args:
            backend: "redis", "sqlite", "auto"
            db_path: SQLite 数据库路径（仅 sqlite 模式）
        """
        self.backend = backend
        self._redis_client = None
        self._sqlite_conn = None
        self._sqlite_path = db_path or self._get_default_db_path()

        if backend == "auto":
            self.backend = self._detect_backend()

        if self.backend == "redis":
            self._init_redis()
        else:
            self._init_sqlite()

        print(f"[OK] EventQueue initialized with {self.backend} backend")

    def _detect_backend(self) -> str:
        """检测可用的后端"""
        try:
            import redis
            client = redis.Redis(host='localhost', port=6379, socket_timeout=1)
            client.ping()
            return "redis"
        except Exception:
            return "sqlite"

    def _get_default_db_path(self) -> str:
        """获取默认数据库路径"""
        return str(Path("output/events.db"))

    # ============ Redis 实现 ============
    def _init_redis(self):
        """初始化 Redis 连接"""
        try:
            import redis
            self._redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)
            self._redis_client.ping()
            self._pubsub = self._redis_client.pubsub()
            # Redis 模式下仍初始化 SQLite 用于命令存储
            self._init_sqlite()
        except Exception as e:
            print(f"[WARN] Redis connection failed: {e}, falling back to SQLite")
            self.backend = "sqlite"
            self._init_sqlite()

    def _redis_publish(self, event: PipelineEvent):
        """通过 Redis 发布事件"""
        self._redis_client.publish("jlpt:events", json.dumps(event.to_dict()))

    def _redis_subscribe(self, event_types: List[EventType]) -> Generator[PipelineEvent, None, None]:
        """订阅 Redis 事件"""
        self._pubsub.subscribe("jlpt:events")
        for message in self._pubsub.listen():
            if message["type"] == "message":
                data = json.loads(message["data"])
                event = PipelineEvent.from_dict(data)
                if not event_types or event.type in event_types:
                    yield event

    # ============ SQLite 实现 ============
    def _init_sqlite(self):
        """初始化 SQLite 数据库"""
        os.makedirs(Path(self._sqlite_path).parent, exist_ok=True)
        self._sqlite_conn = sqlite3.connect(
            self._sqlite_path,
            check_same_thread=False,
            timeout=10.0  # 等待锁超时 10 秒
        )
        self._sqlite_lock = threading.Lock()

        # 启用 WAL 模式（Write-Ahead Logging）提高并发性能
        cursor = self._sqlite_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")  # 平衡性能和安全性
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                data TEXT NOT NULL,
                source TEXT DEFAULT 'pipeline',
                event_id TEXT UNIQUE,
                processed INTEGER DEFAULT 0
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command TEXT NOT NULL,
                args TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL,
                command_id TEXT UNIQUE
            )
        """)
        self._sqlite_conn.commit()

    def _sqlite_publish(self, event: PipelineEvent):
        """通过 SQLite 发布事件（带重试）"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with self._sqlite_lock:
                    cursor = self._sqlite_conn.cursor()
                    cursor.execute(
                        "INSERT INTO events (type, timestamp, data, source, event_id) VALUES (?, ?, ?, ?, ?)",
                        (event.type.value, event.timestamp, json.dumps(event.data), event.source, event.event_id)
                    )
                    self._sqlite_conn.commit()
                    # 返回插入的行 ID 作为事件 ID
                    return cursor.lastrowid
            except sqlite3.OperationalError as e:
                if "locked" in str(e) and attempt < max_retries - 1:
                    # 数据库锁定，等待后重试
                    time.sleep(0.1 * (attempt + 1))
                else:
                    print(f"[ERROR] SQLite publish failed after {attempt + 1} attempts: {e}")
                    raise

    def _sqlite_poll_events(self, event_types: List[EventType], limit: int = 100) -> List[PipelineEvent]:
        """轮询 SQLite 事件"""
        with self._sqlite_lock:
            cursor = self._sqlite_conn.cursor()

            if event_types:
                type_conditions = " OR ".join([f"type = ?" for _ in event_types])
                query = f"SELECT id, type, timestamp, data, source, event_id FROM events WHERE ({type_conditions}) AND processed = 0 ORDER BY id LIMIT ?"
                params = [et.value for et in event_types] + [limit]
            else:
                query = "SELECT id, type, timestamp, data, source, event_id FROM events WHERE processed = 0 ORDER BY id LIMIT ?"
                params = [limit]

            cursor.execute(query, params)
            rows = cursor.fetchall()

            events = []
            for row in rows:
                event = PipelineEvent(
                    type=EventType(row[1]),
                    timestamp=row[2],
                    data=json.loads(row[3]),
                    source=row[4],
                    event_id=row[5]
                )
                events.append(event)

                # 标记为已处理
                cursor.execute("UPDATE events SET processed = 1 WHERE id = ?", (row[0],))

            self._sqlite_conn.commit()
            return events

    def _sqlite_send_command(self, command: AgentCommand):
        """通过 SQLite 发送命令"""
        with self._sqlite_lock:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                "INSERT INTO commands (command, args, status, created_at, command_id) VALUES (?, ?, ?, ?, ?)",
                (command.command, command.args, command.status, command.created_at, command.command_id)
            )
            self._sqlite_conn.commit()
            return cursor.lastrowid

    def _sqlite_poll_commands(self, limit: int = 10) -> List[AgentCommand]:
        """轮询 SQLite 命令"""
        with self._sqlite_lock:
            cursor = self._sqlite_conn.cursor()
            cursor.execute(
                "SELECT id, command, args, status, created_at, command_id FROM commands WHERE status = 'pending' ORDER BY id LIMIT ?",
                (limit,)
            )
            rows = cursor.fetchall()

            commands = []
            for row in rows:
                cmd = AgentCommand(
                    command=row[1],
                    args=row[2] or "",
                    status=row[3],
                    created_at=row[4],
                    command_id=row[5]
                )
                commands.append(cmd)

            return commands

    def _sqlite_mark_command_processed(self, command_id: str):
        """标记命令已处理"""
        with self._sqlite_lock:
            cursor = self._sqlite_conn.cursor()
            cursor.execute("UPDATE commands SET status = 'processed' WHERE command_id = ?", (command_id,))
            self._sqlite_conn.commit()

    # ============ 统一接口 ============
    def publish(self, event: PipelineEvent) -> bool:
        """发布事件"""
        try:
            if self.backend == "redis":
                self._redis_publish(event)
            else:
                self._sqlite_publish(event)
            return True
        except Exception as e:
            print(f"[ERROR] Failed to publish event: {e}")
            return False

    def emit(self, event_type: EventType, data: dict, source: str = "pipeline") -> bool:
        """便捷方法：直接发射事件"""
        event = PipelineEvent(
            type=event_type,
            timestamp=datetime.now().isoformat(),
            data=data,
            source=source,
        )
        return self.publish(event)

    def subscribe(self, event_types: List[EventType] = None) -> Generator[PipelineEvent, None, None]:
        """
        订阅事件（仅 Redis 模式）

        SQLite 模式下请使用 poll_events()
        """
        if self.backend == "redis":
            yield from self._redis_subscribe(event_types or [])
        else:
            # SQLite 模式不支持订阅，直接返回
            return

    def poll_events(self, event_types: List[EventType] = None, timeout: int = 5, limit: int = 100) -> List[PipelineEvent]:
        """
        轮询事件（SQLite 模式）

        Args:
            event_types: 要监听的事件类型，None 表示所有
            timeout: 轮询超时（秒）
            limit: 每次最多返回事件数

        Returns:
            事件列表
        """
        if self.backend == "redis":
            # Redis 模式下poll无效，返回空
            return []
        else:
            start = time.time()
            while time.time() - start < timeout:
                events = self._sqlite_poll_events(event_types, limit)
                if events:
                    return events
                time.sleep(0.1)
            return []

    def send_command(self, command: str, args: str = "") -> bool:
        """发送命令给 Agent"""
        try:
            cmd = AgentCommand(command=command, args=args)
            if self.backend == "redis":
                # Redis 模式下也存到 SQLite 保持一致性
                self._sqlite_send_command(cmd)
            else:
                self._sqlite_send_command(cmd)
            return True
        except Exception as e:
            print(f"[ERROR] Failed to send command: {e}")
            return False

    def poll_commands(self, limit: int = 10) -> List[AgentCommand]:
        """轮询命令"""
        if self.backend == "redis":
            return self._sqlite_poll_commands(limit)
        else:
            return self._sqlite_poll_commands(limit)

    def mark_command_processed(self, command_id: str):
        """标记命令已处理"""
        if self.backend == "redis":
            self._sqlite_mark_command_processed(command_id)
        else:
            self._sqlite_mark_command_processed(command_id)

    def close(self):
        """关闭连接"""
        if self._redis_client:
            self._redis_client.close()
        if self._sqlite_conn:
            self._sqlite_conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
