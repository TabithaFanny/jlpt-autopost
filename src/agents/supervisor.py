"""
Supervisor (Leader) Agent - 任务分配与协调

负责：
1. 理解用户自然语言输入
2. 解析意图并生成查询条件
3. 分配任务给各 Agent
4. 审核每步输出（不通过则打回重做）
5. 汇总结果返回给用户
"""

import re
import json
from datetime import datetime
from typing import Optional, TypedDict

from .base_agent import Agent
from .query_agent import QueryAgent
from .image_agent import ImageAgent
from .copy_agent import CopyAgent


class QueryCondition(TypedDict, total=False):
    """查询条件"""
    category: Optional[str]
    level: Optional[str]
    limit: int
    random: bool


class ReviewResult(TypedDict):
    """审核结果"""
    passed: bool
    reason: str
    retry_count: int


class Supervisor(Agent):
    """
    Supervisor (Leader) Agent

    统一协调工作流，审核输出
    """

    role = "Supervisor (Leader)"
    goal = "统一协调工作流，审核各 Agent 输出"

    # 支持的分类
    CATEGORIES = {
        "cooking": ["做饭", "料理", "厨房", "cooking"],
        "sports": ["运动", "体育", "sports"],
        "study": ["学习", "Study", "study"],
        "daily_life": ["日常", "生活", "daily"],
        "emotions": ["情感", "情绪", "emotions"],
        "business": ["商务", " business"],
        "travel": ["旅行", "旅游", "travel"],
    }

    # 支持的级别
    LEVELS = {
        "N1": ["N1", "n1"],
        "N2": ["N2", "n2"],
        "N3": ["N3", "n3"],
        "N4": ["N4", "n4"],
        "N5": ["N5", "n5"],
    }

    # 最大重试次数
    MAX_RETRIES = 3

    def __init__(self, vocab_path: str = "data/jlpt_vocab_db.json"):
        self.query_agent = QueryAgent(vocab_path=vocab_path)
        self.image_agent = ImageAgent()
        self.copy_agent = CopyAgent()

        # 执行状态
        self.current_task: str = ""
        self.query_condition: QueryCondition = {}
        self.query_result: list[dict] = []
        self.image_paths: list[str] = []
        self.copy_result: dict = {}
        self.retry_counts: dict[str, int] = {}

        # 审核日志
        self.review_logs: list[dict] = []

    def execute(self, user_input: str) -> dict:
        """
        执行完整工作流

        Args:
            user_input: 用户自然语言输入（如 "做饭动词，N3"、"随便来6个"）

        Returns:
            执行结果字典
        """
        self.current_task = user_input
        print(f"\n{'='*60}")
        print(f"[Supervisor] Received task: {user_input}")
        print(f"{'='*60}\n")

        # Step 1: 解析用户意图
        if not self._parse_intent(user_input):
            return self._error_result("Failed to parse user intent")

        # Step 2: 查询词汇
        if not self._execute_query():
            return self._error_result("Query failed")

        # Step 3: 生成图片
        if not self._execute_image_generation():
            return self._error_result("Image generation failed")

        # Step 4: 生成文案
        if not self._execute_copy_generation():
            return self._error_result("Copy generation failed")

        # Step 5: 汇总结果
        return self._summarize_results()

    def _parse_intent(self, user_input: str) -> bool:
        """
        解析用户意图，生成查询条件

        Args:
            user_input: 用户自然语言输入

        Returns:
            是否解析成功
        """
        print(f"[Supervisor] Parsing intent: {user_input}")

        condition: QueryCondition = {
            "category": None,
            "level": None,
            "limit": 6,
            "random": False,
        }

        text = user_input.strip()

        # 解析分类
        for category, keywords in self.CATEGORIES.items():
            for keyword in keywords:
                if keyword in text:
                    condition["category"] = category
                    break
            if condition["category"]:
                break

        # 解析级别
        for level, keywords in self.LEVELS.items():
            for keyword in keywords:
                if keyword in text:
                    condition["level"] = level
                    break
            if condition["level"]:
                break

        # 解析数量
        numbers = re.findall(r"(\d+)", text)
        if numbers:
            condition["limit"] = min(int(numbers[0]), 20)  # 最多20个

        # 解析随机
        if any(kw in text for kw in ["随机", "随便", "random"]):
            condition["random"] = True

        # 如果没有任何条件，使用随机默认
        if not any([condition["category"], condition["level"], condition["random"]]):
            condition["random"] = True

        self.query_condition = condition
        print(f"[Supervisor] Parsed condition: {self.query_condition}")

        # 记录审核日志
        self._log_review("parse_intent", True, f"Parsed: {condition}")
        return True

    def _execute_query(self) -> bool:
        """
        执行查询（带审核和重试）

        Returns:
            是否成功
        """
        retry_key = "query"
        self.retry_counts[retry_key] = 0

        while self.retry_counts[retry_key] < self.MAX_RETRIES:
            print(f"\n[Supervisor] Executing query (attempt {self.retry_counts[retry_key] + 1}/{self.MAX_RETRIES})")

            # 执行查询
            self.query_result = self.query_agent.execute(
                category=self.query_condition.get("category"),
                level=self.query_condition.get("level"),
                limit=self.query_condition.get("limit", 6),
                random=self.query_condition.get("random", False),
            )

            # 审核
            review = self._review_query_result()

            if review["passed"]:
                self._log_review("query", True, review["reason"])
                print(f"[Supervisor] Query passed: {len(self.query_result)} words")
                return True

            # 打回重做
            self.retry_counts[retry_key] += 1
            self._log_review("query", False, f"Retry {self.retry_counts[retry_key]}: {review['reason']}")
            print(f"[Supervisor] Query rejected, retrying... ({self.retry_counts[retry_key]}/{self.MAX_RETRIES})")

        self._log_review("query", False, "Max retries exceeded")
        return False

    def _review_query_result(self) -> ReviewResult:
        """
        审核查询结果

        Returns:
            审核结果
        """
        if not self.query_result:
            return ReviewResult(passed=False, reason="No results returned", retry_count=0)

        # 调用 Query Agent 的审核
        if self.query_agent.review():
            return ReviewResult(
                passed=True,
                reason=f"Found {len(self.query_result)} valid words",
                retry_count=self.retry_counts.get("query", 0),
            )

        return ReviewResult(
            passed=False,
            reason="Query agent review failed",
            retry_count=self.retry_counts.get("query", 0),
        )

    def _execute_image_generation(self) -> bool:
        """
        执行图片生成（带审核和重试）

        Returns:
            是否成功
        """
        retry_key = "image"
        self.retry_counts[retry_key] = 0

        while self.retry_counts[retry_key] < self.MAX_RETRIES:
            print(f"\n[Supervisor] Generating images (attempt {self.retry_counts[retry_key] + 1}/{self.MAX_RETRIES})")

            # 执行图片生成
            self.image_paths = self.image_agent.execute(
                words=self.query_result,
                style="kawaii_cute",
            )

            # 审核
            review = self._review_image_result()

            if review["passed"]:
                self._log_review("image", True, review["reason"])
                print(f"[Supervisor] Image generation passed: {len(self.image_paths)} images")
                return True

            # 打回重做
            self.retry_counts[retry_key] += 1
            self._log_review("image", False, f"Retry {self.retry_counts[retry_key]}: {review['reason']}")
            print(f"[Supervisor] Image rejected, retrying... ({self.retry_counts[retry_key]}/{self.MAX_RETRIES})")

        self._log_review("image", False, "Max retries exceeded")
        return False

    def _review_image_result(self) -> ReviewResult:
        """
        审核图片结果

        Returns:
            审核结果
        """
        if not self.image_paths:
            return ReviewResult(passed=False, reason="No images generated", retry_count=0)

        # 调用 Image Agent 的审核
        if self.image_agent.review():
            return ReviewResult(
                passed=True,
                reason=f"Generated {len(self.image_paths)} valid images",
                retry_count=self.retry_counts.get("image", 0),
            )

        return ReviewResult(
            passed=False,
            reason="Image agent review failed",
            retry_count=self.retry_counts.get("image", 0),
        )

    def _execute_copy_generation(self) -> bool:
        """
        执行文案生成（带审核和重试）

        Returns:
            是否成功
        """
        retry_key = "copy"
        self.retry_counts[retry_key] = 0

        while self.retry_counts[retry_key] < self.MAX_RETRIES:
            print(f"\n[Supervisor] Generating copy (attempt {self.retry_counts[retry_key] + 1}/{self.MAX_RETRIES})")

            # 执行文案生成
            self.copy_result = self.copy_agent.execute(
                words=self.query_result,
                category=self.query_condition.get("category"),
                level=self.query_condition.get("level"),
            )

            # 审核
            review = self._review_copy_result()

            if review["passed"]:
                self._log_review("copy", True, review["reason"])
                print(f"[Supervisor] Copy generation passed")
                return True

            # 打回重做
            self.retry_counts[retry_key] += 1
            self._log_review("copy", False, f"Retry {self.retry_counts[retry_key]}: {review['reason']}")
            print(f"[Supervisor] Copy rejected, retrying... ({self.retry_counts[retry_key]}/{self.MAX_RETRIES})")

        self._log_review("copy", False, "Max retries exceeded")
        return False

    def _review_copy_result(self) -> ReviewResult:
        """
        审核文案结果

        Returns:
            审核结果
        """
        if not self.copy_result:
            return ReviewResult(passed=False, reason="No copy generated", retry_count=0)

        # 调用 Copy Agent 的审核
        if self.copy_agent.review():
            return ReviewResult(
                passed=True,
                reason="Copy passed all checks",
                retry_count=self.retry_counts.get("copy", 0),
            )

        return ReviewResult(
            passed=False,
            reason="Copy agent review failed",
            retry_count=self.retry_counts.get("copy", 0),
        )

    def _log_review(self, step: str, passed: bool, reason: str):
        """记录审核日志"""
        self.review_logs.append({
            "timestamp": datetime.now().isoformat(),
            "step": step,
            "passed": passed,
            "reason": reason,
        })

    def _summarize_results(self) -> dict:
        """
        汇总结果

        Returns:
            最终结果字典
        """
        print(f"\n{'='*60}")
        print("[Supervisor] Task completed successfully!")
        print(f"{'='*60}")

        result = {
            "status": "success",
            "task": self.current_task,
            "query_condition": self.query_condition,
            "words": self.query_result,
            "images": self.image_paths,
            "copy": self.copy_result,
            "review_logs": self.review_logs,
            "retry_counts": self.retry_counts,
        }

        print(f"\nSummary:")
        print(f"  - Words: {len(self.query_result)}")
        print(f"  - Images: {len(self.image_paths)}")
        print(f"  - Copy: {self.copy_result.get('title', 'N/A')}")

        return result

    def _error_result(self, error_msg: str) -> dict:
        """
        生成错误结果

        Args:
            error_msg: 错误信息

        Returns:
            错误结果字典
        """
        print(f"\n[Supervisor] ERROR: {error_msg}")

        return {
            "status": "error",
            "error": error_msg,
            "task": self.current_task,
            "review_logs": self.review_logs,
        }

    def review(self) -> bool:
        """
        审核 Supervisor 自身的输出

        对于 Supervisor，审核意味着检查是否有任何步骤失败
        """
        # 检查是否有步骤超过最大重试次数
        for step, count in self.retry_counts.items():
            if count >= self.MAX_RETRIES:
                print(f"[Supervisor] Review FAILED: {step} exceeded max retries")
                return False

        print("[Supervisor] Review PASSED")
        return True

    def get_review_logs(self) -> list[dict]:
        """获取审核日志"""
        return self.review_logs

    def save_review_logs(self, path: str):
        """保存审核日志到文件"""
        with open(path, "w", encoding="utf-8") as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "task": self.current_task,
                "logs": self.review_logs,
            }, f, ensure_ascii=False, indent=2)


def run_supervisor():
    """Supervisor 便捷入口"""
    import argparse

    parser = argparse.ArgumentParser(description="JLPT Supervisor Agent")
    parser.add_argument("task", help="自然语言任务描述")
    parser.add_argument("--vocab-path", default="data/jlpt_vocab_db.json", help="词库路径")

    args = parser.parse_args()

    supervisor = Supervisor(vocab_path=args.vocab_path)
    result = supervisor.execute(args.task)

    print("\n" + "=" * 60)
    print("Final Result:")
    print("=" * 60)
    print(json.dumps(result, ensure_ascii=False, indent=2))

    # 保存审核日志
    supervisor.save_review_logs(f"logs/review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")


if __name__ == "__main__":
    run_supervisor()