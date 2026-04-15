"""
Query Agent - 词汇查询专家

支持：
- Level 过滤：N1/N2/N3/N4/N5
- Theme 过滤：cooking/study/travel/daily_life/emotions/business
- Tags 过滤：动词/名词/形容词/副词/他动词/自动词/敬语/简体
- Usage 过滤：某种用法

输出：
- 12 个词（同一主题，供 2 张图使用）
"""

from typing import Any, Optional
from .base import Agent, AgentResult, AgentStatus, ReviewCriteria


class QueryAgent(Agent):
    """
    查询专家 - 根据主题、级别、标签查询词汇

    输入: {theme, level, tags, usage, limit}
    输出: {words: [...]}  # 12个词
    """

    name = "QueryAgent"
    description = "根据主题和标签查询 JLPT 词汇"

    # 支持的主题
    THEMES = {
        "cooking": ["料理", "做饭", "厨房", "烹饪"],
        "study": ["学习", "上学", "学校", "勉強"],
        "travel": ["旅行", "旅游", "交通"],
        "daily_life": ["日常", "生活", "家", "生活"],
        "emotions": ["情感", "情绪", "心情"],
        "business": ["商务", "工作", "会社"],
        "sports": ["运动", "体育"],
        "nature": ["自然", "天气", "季节"],
        "food": ["食物", "饮食", "餐厅"],
        "shopping": ["购物", "买东西"],
    }

    # 支持的标签
    TAGS = {
        "verb": ["动词", "verb"],
        "noun": ["名词", "noun"],
        "adj": ["形容词", "adjective"],
        "adv": ["副词", "adverb"],
        "transitive": ["他动词"],
        "intransitive": ["自动词"],
        "keigo": ["敬語", "敬语"],
        "casual": ["简体", "普通"],
    }

    def __init__(self, max_retries: int = 3, log_dir: str = "logs"):
        super().__init__(max_retries=max_retries, log_dir=log_dir)
        self._db = None

    def _get_db(self):
        """懒加载数据库连接"""
        if self._db is None:
            from .tools import get_database
            self._db = get_database()
        return self._db

    def execute(self, input_data: Any, context: dict) -> AgentResult:
        """
        执行词汇查询

        Args:
            input_data: {
                theme: "cooking" | "study" | ...,
                level: "N1" | "N2" | "N3" | "N4" | "N5",
                tags: ["verb", "transitive"],  # 可选
                usage: "...",  # 可选，某种特定用法
                limit: 12  # 默认 12 个词
            }

        Returns:
            AgentResult with {words: [...]}  # 12 个词
        """
        theme = input_data.get("theme")
        level = input_data.get("level")
        tags = input_data.get("tags", [])
        usage = input_data.get("usage")
        limit = input_data.get("limit", 12)

        self._logger.info(
            "Querying vocabulary",
            theme=theme,
            level=level,
            tags=tags,
            usage=usage,
            limit=limit
        )

        try:
            db = self._get_db()

            # 获取最近发布的 ID（排除）
            exclude_ids = db.get_recent_published_ids(days=30)

            # 执行查询
            words = db.query(
                theme=theme,
                level=level,
                tags=tags,
                usage=usage,
                limit=limit,
                exclude_ids=exclude_ids,
            )

            if not words:
                self._logger.warn("No words found matching criteria")
                return AgentResult(
                    status=AgentStatus.FAILED,
                    error="No words found matching criteria",
                    metadata={"theme": theme, "level": level}
                )

            self._logger.info(
                "Query successful",
                words_found=len(words)
            )

            return AgentResult(
                status=AgentStatus.SUCCESS,
                data={"words": words},
                metadata={
                    "theme": theme,
                    "level": level,
                    "tags": tags,
                    "count": len(words)
                }
            )

        except Exception as e:
            self._logger.error(f"Query failed: {str(e)}")
            return AgentResult(
                status=AgentStatus.FAILED,
                error=f"Query failed: {str(e)}"
            )

    def _match_theme(self, word: dict, theme: str) -> bool:
        """检查词汇是否匹配主题"""
        if not theme:
            return True

        theme_keywords = self.THEMES.get(theme, [])
        word_text = " ".join([
            str(word.get("word", "")),
            str(word.get("meaning", "")),
            str(word.get("category", "")),
            " ".join(word.get("tags", []))
        ])

        return any(kw in word_text for kw in theme_keywords)

    def _match_tags(self, word: dict, tags: list) -> bool:
        """检查词汇是否匹配所有标签"""
        if not tags:
            return True

        word_tags = set(word.get("tags", []))
        required_tags = set(tags)

        return required_tags.issubset(word_tags)

    def _match_usage(self, word: dict, usage: str) -> bool:
        """检查词汇是否匹配特定用法"""
        if not usage:
            return True

        word_text = " ".join([
            str(word.get("meaning", "")),
            str(word.get("usage", "")),
            " ".join(word.get("examples", []))
        ])

        return usage.lower() in word_text.lower()

    def review(self, data: dict, criteria: list[str] = None) -> tuple[bool, str]:
        """
        审核查询结果

        要求：
        - 12 个词
        - 同一主题
        - 无重复
        """
        words = data.get("words", [])
        expected = data.get("limit", 12)

        if len(words) < expected:
            return False, f"Expected {expected} words, got {len(words)}"

        # 检查重复
        word_ids = [w.get("id") or w.get("word") for w in words]
        if len(word_ids) != len(set(word_ids)):
            return False, "Duplicate words found"

        return True, f"All {len(words)} words passed review"


# 便捷函数
def query_words(
    theme: str = None,
    level: str = None,
    tags: list = None,
    usage: str = None,
    limit: int = 12,
) -> list[dict]:
    """便捷入口：直接查询词汇"""
    agent = QueryAgent()
    result = agent.run(
        input_data={
            "theme": theme,
            "level": level,
            "tags": tags,
            "usage": usage,
            "limit": limit
        },
        context={}
    )
    if result.status == AgentStatus.SUCCESS:
        return result.data.get("words", [])
    return []
