"""
Base Agent Class for JLPT AutoPost
Provides common interface for all agents with structured logging
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
from datetime import datetime
import json
import logging
from pathlib import Path


class AgentStatus(Enum):
    """Agent execution status"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    REVIEWING = "reviewing"  # Awaiting human review
    RETRYING = "retrying"    # Currently retrying


@dataclass
class AgentResult:
    """Standard result from agent execution"""
    status: AgentStatus
    data: Any = None
    error: Optional[str] = None
    metadata: dict = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return {
            "status": self.status.value,
            "data": self.data,
            "error": self.error,
            "metadata": self.metadata,
            "timestamp": self.timestamp
        }

    def __str__(self) -> str:
        if self.status == AgentStatus.SUCCESS:
            return f"[OK] {self.data}"
        elif self.status == AgentStatus.FAILED:
            return f"[FAIL] {self.error}"
        else:
            return f"[{self.status.value.upper()}]"


@dataclass
class TaskContext:
    """
    Shared context passed between Supervisor and agents.

    PRD Section 6.3.5 定义的状态结构
    """
    # 请求参数
    date: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    level: Optional[str] = None
    category: Optional[str] = None
    limit: int = 6
    original_query: str = ""

    # 各阶段输出
    words: list[dict] = field(default_factory=list)           # Query Agent 输出
    flashcards: list[dict] = field(default_factory=list)        # Flashcard JSON（含 visual_prompt_en）
    card_images: list[str] = field(default_factory=list)      # Image Agent 输出（文件路径）
    lead_image: Optional[str] = None                          # 引流图路径
    copy_data: dict = field(default_factory=dict)            # Copy Agent 输出 {title, body, hashtags}
    publish_results: list[dict] = field(default_factory=list) # Publish Agent 输出

    # 审核状态
    review_flags: dict = field(default_factory=dict)         # {stage: {"passed": bool, "reason": str, "retries": int}}

    def to_dict(self) -> dict:
        return {
            "date": self.date,
            "level": self.level,
            "category": self.category,
            "limit": self.limit,
            "original_query": self.original_query,
            "words_count": len(self.words),
            "flashcards_count": len(self.flashcards),
            "card_images_count": len(self.card_images),
            "has_lead_image": self.lead_image is not None,
            "has_copy": bool(self.copy_data),
            "publish_results_count": len(self.publish_results),
            "review_flags": self.review_flags,
        }


class AgentLogger:
    """
    统一日志记录器

    PRD Section 6.3.6 日志规范：
    [{timestamp}] [{level}] [{agent_name}] {message} | {extra_key}: {extra_value}
    """

    def __init__(self, agent_name: str, log_dir: str = "logs"):
        self.agent_name = agent_name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(agent_name)
        self.logger.setLevel(logging.INFO)

        # 文件 handler
        log_file = self.log_dir / f"{datetime.now().strftime('%Y%m%d')}_{agent_name}.log"
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setLevel(logging.DEBUG)

        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)

        # 格式化
        fmt = "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s"
        formatter = logging.Formatter(fmt, datefmt="%Y-%m-%dT%H:%M:%S")
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)

        self.logger.addHandler(fh)
        self.logger.addHandler(ch)

    def info(self, message: str, **kwargs):
        extra = " | ".join(f"{k}: {v}" for k, v in kwargs.items()) if kwargs else ""
        self.logger.info(f"{message} | {extra}" if extra else message)

    def warn(self, message: str, **kwargs):
        extra = " | ".join(f"{k}: {v}" for k, v in kwargs.items()) if kwargs else ""
        self.logger.warning(f"{message} | {extra}" if extra else message)

    def error(self, message: str, **kwargs):
        extra = " | ".join(f"{k}: {v}" for k, v in kwargs.items()) if kwargs else ""
        self.logger.error(f"{message} | {extra}" if extra else message)

    def debug(self, message: str, **kwargs):
        extra = " | ".join(f"{k}: {v}" for k, v in kwargs.items()) if kwargs else ""
        self.logger.debug(f"{message} | {extra}" if extra else message)


class Agent(ABC):
    """
    Base class for all agents in the JLPT AutoPost system.

    PRD Section 6.3.1 Agent IO Contract:
    - 每个 Agent 有明确的 input/output 定义
    - 返回 AgentResult
    - 支持重试
    """

    name: str = "BaseAgent"
    description: str = "Abstract base agent"

    def __init__(self, max_retries: int = 3, log_dir: str = "logs"):
        self.max_retries = max_retries
        self._last_result: Optional[AgentResult] = None
        self._logger = AgentLogger(self.name, log_dir)
        self._retry_count = 0

    @abstractmethod
    def execute(self, input_data: Any, context: dict) -> AgentResult:
        """
        Execute the agent's task.

        Args:
            input_data: Input data for the agent (per IO Contract)
            context: Shared context across agents (contains state from previous steps)

        Returns:
            AgentResult with status, data, and optional error
        """
        pass

    def run(self, input_data: Any, context: dict) -> AgentResult:
        """
        Run the agent with retry logic.

        Args:
            input_data: Input data for the agent
            context: Shared context across agents

        Returns:
            AgentResult from final attempt
        """
        self._retry_count = 0

        for attempt in range(1, self.max_retries + 1):
            self._retry_count = attempt - 1

            try:
                self._logger.info(f"Executing attempt {attempt}/{self.max_retries}")

                result = self.execute(input_data, context)
                self._last_result = result

                if result.status == AgentStatus.SUCCESS:
                    self._logger.info(
                        "Agent completed successfully",
                        attempt=attempt,
                        status=result.status.value
                    )
                    return result

                elif result.status == AgentStatus.FAILED:
                    if attempt < self.max_retries:
                        self._logger.warn(
                            "Agent failed, will retry",
                            attempt=attempt,
                            error=result.error
                        )
                        continue
                    self._logger.error(
                        "Agent failed after all retries",
                        attempts=self.max_retries,
                        error=result.error
                    )
                    return result

                elif result.status == AgentStatus.REVIEWING:
                    # 不重试，等待人工审核
                    self._logger.info("Agent awaiting review")
                    return result

            except Exception as e:
                error_msg = f"{self.name} exception: {str(e)}"
                self._logger.error(f"Agent exception: {str(e)}", exception_type=type(e).__name__)
                self._last_result = AgentResult(
                    status=AgentStatus.FAILED,
                    error=error_msg
                )

                if attempt < self.max_retries:
                    self._logger.warn(f"Retrying after exception", attempt=attempt)
                    continue

                return self._last_result

        return self._last_result or AgentResult(
            status=AgentStatus.FAILED,
            error=f"{self.name} failed after {self.max_retries} attempts"
        )

    @property
    def last_result(self) -> Optional[AgentResult]:
        return self._last_result

    @property
    def retry_count(self) -> int:
        return self._retry_count

    def validate_input(self, input_data: Any, expected_type: type) -> bool:
        """Validate input data type"""
        if not isinstance(input_data, expected_type):
            self._logger.warn(
                f"Input type mismatch",
                expected=str(expected_type),
                got=str(type(input_data))
            )
            return False
        return True


class ReviewCriteria:
    """
    PRD Section 6.3.3 定义的审核标准

    各 Stage 的通过标准：
    - Query: len(words) == limit 且全部匹配条件
    - Image: len(card_images) == 6 且 lead_image 存在，尺寸 1080x1350
    - Copy: len(title) <= 20, 200 <= len(body) <= 300, 15 <= len(hashtags) <= 20
    - Publish: success_rate >= 90%
    """

    QUERY_CRITERIA = [
        "len(words) == limit",
        "all words match requested level",
        "all words match requested category (if specified)",
        "no duplicate words",
        "all words have required fields (word, kana, level)",
    ]

    IMAGE_CRITERIA = [
        "len(card_images) == 6",
        "lead_image exists",
        "all images are valid PNG files",
        "image dimensions should be 1080x1350",
    ]

    COPY_CRITERIA = [
        "len(title) <= 20",
        "200 <= len(body) <= 300",
        "15 <= len(hashtags) <= 20",
        "title contains emoji",
        "body contains multiple paragraphs with emoji",
    ]

    PUBLISH_CRITERIA = [
        "success_rate >= 0.9",
        "no platform has 100% failure",
        "all failures are logged with reasons",
    ]

    @classmethod
    def get_criteria(cls, stage: str) -> list[str]:
        """Get criteria for a specific stage"""
        criteria_map = {
            "query": cls.QUERY_CRITERIA,
            "image": cls.IMAGE_CRITERIA,
            "copy": cls.COPY_CRITERIA,
            "publish": cls.PUBLISH_CRITERIA,
        }
        return criteria_map.get(stage, [])
