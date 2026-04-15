"""
Supervisor (Leader) Agent - PRD Section 6.1 / 6.2

任务分配与协调
- 理解用户自然语言输入
- 解析意图并生成查询条件
- 分配任务给各 Agent
- 审核每步输出（不通过则打回重做）
- 汇总结果返回给用户
"""

import os
import json
from typing import Any, Optional
from datetime import datetime

from .base import Agent, AgentResult, AgentStatus, TaskContext, ReviewCriteria


class Supervisor:
    """
    Supervisor (Leader Agent) 协调所有 sub-agents

    PRD Section 6.2 层级协调流程：
    1. 解析用户意图
    2. Query Agent 查询数据库
    3. Leader 审核查询结果
    4. Image Agent 生成图片
    5. Leader 审核图片质量
    6. Copy Agent 生成文案
    7. Leader 审核文案
    8. Publish Agent 发布
    9. 返回用户
    """

    name = "Supervisor"
    description = "Leader Agent - 任务分配与协调"

    def __init__(
        self,
        api_key: str = None,
        enable_review: bool = True,
        enable_human_review: bool = False,
        review_interface=None,
    ):
        """
        Args:
            api_key: Anthropic API Key
            enable_review: 是否启用 AI 审核
            enable_human_review: 是否启用人工审核（需要 review_interface）
            review_interface: Human-in-the-Loop 审核接口
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not set")

        self.enable_review = enable_review
        self.enable_human_review = enable_human_review
        self.review_interface = review_interface

        # Agents
        self._agents: dict[str, Agent] = {}
        self._context: Optional[TaskContext] = None

    def register_agent(self, name: str, agent: Agent) -> None:
        """注册 Agent"""
        self._agents[name] = agent

    def _get_agent(self, name: str) -> Agent:
        """获取 Agent"""
        if name not in self._agents:
            raise ValueError(f"Agent not registered: {name}")
        return self._agents[name]

    def parse_intent(self, user_input: str) -> dict:
        """
        解析用户自然语言意图

        PRD Section 6.2:
        - 解析 category
        - 解析 level
        - 解析 limit

        Returns:
            {category, level, limit, original_query}
        """
        print(f"\n[SUPERVISOR] Parsing intent: {user_input}")

        # 简单的规则解析（可升级为 AI 解析）
        import re

        condition = {
            "category": None,
            "level": None,
            "limit": 6,
            "original_query": user_input,
        }

        text = user_input.strip()

        # 解析分类关键词
        category_keywords = {
            "cooking": ["做饭", "料理", "厨房", "烹饪", "cooking"],
            "sports": ["运动", "体育", "sports"],
            "study": ["学习", "study"],
            "daily_life": ["日常", "生活", "daily"],
            "emotions": ["情感", "情绪", "emotions"],
            "business": ["商务", "business"],
            "travel": ["旅行", "旅游", "travel"],
        }

        for category, keywords in category_keywords.items():
            if any(kw in text for kw in keywords):
                condition["category"] = category
                break

        # 解析级别
        level_keywords = {
            "N1": ["N1", "n1"],
            "N2": ["N2", "n2"],
            "N3": ["N3", "n3"],
            "N4": ["N4", "n4"],
            "N5": ["N5", "n5"],
        }

        for level, keywords in level_keywords.items():
            if any(kw in text for kw in keywords):
                condition["level"] = level
                break

        # 解析数量
        numbers = re.findall(r"(\d+)", text)
        if numbers:
            condition["limit"] = min(int(numbers[0]), 20)

        # 随机
        if any(kw in text for kw in ["随机", "随便", "random"]):
            condition["random"] = True

        print(f"[SUPERVISOR] Parsed: category={condition['category']}, level={condition['level']}, limit={condition['limit']}")

        return condition

    async def _review_with_human(
        self,
        stage: str,
        data: Any,
        criteria: list[str]
    ) -> tuple[bool, str]:
        """
        人工审核

        Args:
            stage: 审核阶段
            data: 待审核数据
            criteria: 审核标准

        Returns:
            (passed, reason)
        """
        if not self.enable_human_review or not self.review_interface:
            return True, "Human review disabled"

        try:
            result = await self.review_interface.send_for_review(stage, data, criteria)

            if result == "approve":
                return True, "Human approved"
            elif result == "reject":
                return False, "Human rejected"
            elif result == "modify":
                return False, "Human requested modification"
            else:
                return False, f"Human review timeout: {result}"

        except Exception as e:
            print(f"[SUPERVISOR] Human review error: {e}")
            return True, "Human review error, proceeding"

    def review_result(
        self,
        stage: str,
        data: Any,
        criteria: list[str] = None
    ) -> tuple[bool, str]:
        """
        审核 Agent 输出

        PRD Section 6.3.4:
        - 使用 ReviewCriteria 进行标准化审核
        - 可选使用 AI 辅助审核

        Returns:
            (passed, reason)
        """
        criteria = criteria or ReviewCriteria.get_criteria(stage)

        print(f"\n[SUPERVISOR] Reviewing {stage}...")

        # 使用 Agent 的内置审核
        agent_name = stage  # 通常 stage 名和 agent 名相同
        if agent_name in self._agents:
            agent = self._agents[agent_name]
            if hasattr(agent, "review"):
                return agent.review(data, criteria)

        # 默认审核逻辑
        if stage == "query":
            return self._review_query(data, criteria)
        elif stage == "image":
            return self._review_image(data, criteria)
        elif stage == "copy":
            return self._review_copy(data, criteria)
        elif stage == "publish":
            return self._review_publish(data, criteria)

        return True, "No review criteria defined"

    def _review_query(self, data: dict, criteria: list[str]) -> tuple[bool, str]:
        """审核查询结果"""
        words = data.get("words", [])
        limit = data.get("limit", 6)

        if not words:
            return False, "No words returned"

        if len(words) < limit:
            return False, f"Expected {limit} words, got {len(words)}"

        return True, f"Query passed: {len(words)} words"

    def _review_image(self, data: dict, criteria: list[str]) -> tuple[bool, str]:
        """审核图片结果"""
        card_images = data.get("card_images", [])
        lead_image = data.get("lead_image")

        if len(card_images) < 6:
            return False, f"Expected 6 cards, got {len(card_images)}"

        if not lead_image:
            return False, "Lead image not generated"

        return True, f"Image passed: {len(card_images)} cards + lead"

    def _review_copy(self, data: dict, criteria: list[str]) -> tuple[bool, str]:
        """审核文案结果"""
        title = data.get("title", "")
        body = data.get("body", "")
        hashtags = data.get("hashtags", [])

        if len(title) > 20:
            return False, f"Title too long: {len(title)} chars"

        body_len = len(body.replace("\n", ""))
        if not (200 <= body_len <= 300):
            return False, f"Body length out of range: {body_len}"

        if not (15 <= len(hashtags) <= 20):
            return False, f"Hashtag count out of range: {len(hashtags)}"

        return True, "Copy passed review"

    def _review_publish(self, data: dict, criteria: list[str]) -> tuple[bool, str]:
        """审核发布结果"""
        results = data.get("results", [])

        if not results:
            return False, "No publish results"

        success_count = sum(1 for r in results if r.get("status") == "success")
        success_rate = success_count / len(results)

        if success_rate < 0.9:
            return False, f"Success rate {success_rate:.1%} below 90%"

        return True, f"Publish passed: {success_count}/{len(results)} successful"

    async def execute(self, user_input: str) -> dict:
        """
        执行完整工作流

        Args:
            user_input: 用户自然语言输入

        Returns:
            执行结果字典
        """
        print(f"\n{'#'*60}")
        print(f"# Supervisor Pipeline Starting")
        print(f"# Input: {user_input}")
        print(f"# Time: {datetime.now().isoformat()}")
        print(f"{'#'*60}")

        pipeline_result = {
            "status": "failed",
            "stages_completed": [],
            "context": None,
            "error": None,
        }

        try:
            # 初始化 Context
            self._context = TaskContext()
            self._context.original_query = user_input

            # Stage 1: 解析意图
            parsed = self.parse_intent(user_input)
            self._context.category = parsed.get("category")
            self._context.level = parsed.get("level")
            self._context.limit = parsed.get("limit", 6)
            pipeline_result["stages_completed"].append("intent_parsing")

            # Stage 2: Query Agent
            print(f"\n>> STAGE 2: Query Agent")
            query_agent = self._get_agent("query")
            query_result = query_agent.run(
                input_data={
                    "category": self._context.category,
                    "level": self._context.level,
                    "limit": self._context.limit,
                },
                context=self._context.__dict__
            )

            if query_result.status != AgentStatus.SUCCESS:
                pipeline_result["error"] = f"Query failed: {query_result.error}"
                return pipeline_result

            self._context.words = query_result.data.get("words", [])
            pipeline_result["stages_completed"].append("query")

            # 审核 Query 结果
            if self.enable_review:
                passed, reason = self.review_result("query", {
                    "words": self._context.words,
                    "limit": self._context.limit,
                    "level": self._context.level,
                    "category": self._context.category,
                })
                if not passed:
                    pipeline_result["error"] = f"Query review failed: {reason}"
                    return pipeline_result
                pipeline_result["stages_completed"].append("query_review")

            # Stage 3: Flashcard 生成（AI 扩展词汇数据）
            print(f"\n>> STAGE 3: Flashcard Generation")
            from ..src.step1_data_processing import generate_flashcard_json
            self._context.flashcards = generate_flashcard_json(
                self._context.words,
                level=self._context.level or "N3"
            )
            pipeline_result["stages_completed"].append("flashcard_generation")

            # Stage 4: Image Agent
            print(f"\n>> STAGE 4: Image Agent")
            image_agent = self._get_agent("image")
            image_result = image_agent.run(
                input_data={"flashcards": self._context.flashcards},
                context=self._context.__dict__
            )

            if image_result.status != AgentStatus.SUCCESS:
                pipeline_result["error"] = f"Image generation failed: {image_result.error}"
                return pipeline_result

            self._context.card_images = image_result.data.get("card_images", [])
            self._context.lead_image = image_result.data.get("lead_image")
            pipeline_result["stages_completed"].append("image_generation")

            # 审核 Image 结果
            if self.enable_review:
                passed, reason = self.review_result("image", {
                    "card_images": self._context.card_images,
                    "lead_image": self._context.lead_image,
                })
                if not passed:
                    pipeline_result["error"] = f"Image review failed: {reason}"
                    return pipeline_result
                pipeline_result["stages_completed"].append("image_review")

            # Stage 5: Copy Agent
            print(f"\n>> STAGE 5: Copy Agent")
            copy_agent = self._get_agent("copy")
            copy_result = copy_agent.run(
                input_data={
                    "flashcards": self._context.flashcards,
                    "level": self._context.level,
                    "category": self._context.category,
                },
                context=self._context.__dict__
            )

            if copy_result.status != AgentStatus.SUCCESS:
                pipeline_result["error"] = f"Copy generation failed: {copy_result.error}"
                return pipeline_result

            self._context.copy_data = copy_result.data
            pipeline_result["stages_completed"].append("copy_generation")

            # 审核 Copy 结果
            if self.enable_review:
                passed, reason = self.review_result("copy", self._context.copy_data)
                if not passed:
                    pipeline_result["error"] = f"Copy review failed: {reason}"
                    return pipeline_result
                pipeline_result["stages_completed"].append("copy_review")

            # Stage 6: Publish Agent
            print(f"\n>> STAGE 6: Publish Agent")
            publish_agent = self._get_agent("publish")
            publish_result = publish_agent.run(
                input_data={
                    "card_images": self._context.card_images,
                    "lead_image": self._context.lead_image,
                    "copy": self._context.copy_data,
                },
                context=self._context.__dict__
            )

            self._context.publish_results = publish_result.data.get("results", [])
            self._context.review_flags = publish_result.metadata

            if publish_result.status != AgentStatus.SUCCESS:
                pipeline_result["error"] = f"Publish had issues: {publish_result.error}"
                # 发布部分失败不算整体失败，记录但继续

            pipeline_result["stages_completed"].append("publishing")

            # 审核发布结果
            if self.enable_review:
                passed, reason = self.review_result("publish", {
                    "results": self._context.publish_results
                })
                if not passed:
                    pipeline_result["error"] = f"Publish review failed: {reason}"
                    # 发布审核失败可能需要人工介入

            pipeline_result["status"] = "success"
            pipeline_result["context"] = self._context.to_dict()

        except Exception as e:
            pipeline_result["error"] = str(e)
            print(f"\n[FATAL] Pipeline error: {e}")

        print(f"\n{'#'*60}")
        print(f"# Pipeline Complete")
        print(f"# Status: {pipeline_result['status']}")
        print(f"# Stages: {', '.join(pipeline_result['stages_completed'])}")
        print(f"{'#'*60}")

        return pipeline_result

    def run(self, user_input: str) -> dict:
        """同步入口（内部调用 async execute）"""
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        return loop.run_until_complete(self.execute(user_input))


# 便捷入口
def run_supervisor(user_input: str, **kwargs) -> dict:
    """
    运行 Supervisor

    Args:
        user_input: 自然语言输入
        **kwargs: Supervisor 配置参数

    Returns:
        执行结果
    """
    supervisor = Supervisor(**kwargs)

    # 注册默认 Agents
    supervisor.register_agent("query", QueryAgent())
    supervisor.register_agent("image", ImageAgent())
    supervisor.register_agent("copy", CopyAgent())
    supervisor.register_agent("publish", AsyncPublishAgent())

    return supervisor.run(user_input)
