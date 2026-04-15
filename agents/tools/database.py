"""
Database Tool - Vocabulary query interface
Supports JSON (current) and SQLite (future) backends

支持：
- Level 过滤：N1/N2/N3/N4/N5
- Theme 过滤：cooking/study/travel/daily_life/emotions/business
- Tags 过滤：动词/名词/形容词/副词/他动词/自动词/敬语
- Usage 过滤：特定用法
"""

import json
import os
import random
from pathlib import Path
from typing import Optional


class DatabaseTool:
    """
    Unified database interface for vocabulary queries.
    """

    # Theme 关键词映射
    THEME_KEYWORDS = {
        "cooking": ["料理", "做饭", "厨房", "烹饪", "food", "cooking"],
        "study": ["学习", "上学", "学校", "勉強", "study", "class"],
        "travel": ["旅行", "旅游", "交通", "travel", "trip"],
        "daily_life": ["日常", "生活", "家", "生活", "daily", "home"],
        "emotions": ["情感", "情绪", "心情", "emotions", "feelings"],
        "business": ["商务", "工作", "会社", "business", "work"],
        "sports": ["运动", "体育", "sports", "exercise"],
        "nature": ["自然", "天气", "季节", "nature", "weather"],
        "food": ["食物", "饮食", "餐厅", "food", "eat"],
        "shopping": ["购物", "买东西", "shop", "buy"],
    }

    def __init__(
        self,
        vocab_path: str = "data/jlpt_vocab_db.json",
        history_path: str = "data/publish_history.json",
    ):
        self.vocab_path = Path(vocab_path)
        self.history_path = Path(history_path)
        self._vocab_cache: Optional[list[dict]] = None
        self._history_cache: Optional[list[dict]] = None

    def load_vocab(self) -> list[dict]:
        """Load vocabulary from JSON file"""
        if self._vocab_cache is not None:
            return self._vocab_cache

        if not self.vocab_path.exists():
            raise FileNotFoundError(f"Vocabulary file not found: {self.vocab_path}")

        with open(self.vocab_path, "r", encoding="utf-8") as f:
            self._vocab_cache = json.load(f)

        return self._vocab_cache

    def load_history(self) -> list[dict]:
        """Load publish history from JSON file"""
        if self._history_cache is not None:
            return self._history_cache

        if not self.history_path.exists():
            self._history_cache = []
            return self._history_cache

        with open(self.history_path, "r", encoding="utf-8") as f:
            self._history_cache = json.load(f)

        return self._history_cache

    def query(
        self,
        theme: Optional[str] = None,
        level: Optional[str] = None,
        tags: Optional[list[str]] = None,
        usage: Optional[str] = None,
        limit: int = 12,
        exclude_ids: Optional[set[str]] = None,
    ) -> list[dict]:
        """
        Query vocabulary with multiple filters.

        Args:
            theme: Theme filter (cooking/study/travel/daily_life/emotions/business/sports/nature/food/shopping)
            level: JLPT level filter (N1/N2/N3/N4/N5)
            tags: List of tags to match (verb/noun/adj/adv/transitive/intransitive/keigo/casual)
            usage: Specific usage pattern to match
            limit: Maximum number of words to return (default 12)
            exclude_ids: Word IDs to exclude (e.g., recently published)

        Returns:
            List of vocabulary entries
        """
        vocab = self.load_vocab()

        # Apply theme filter
        if theme:
            vocab = [v for v in vocab if self._match_theme(v, theme)]

        # Apply level filter
        if level:
            vocab = [v for v in vocab if v.get("level") == level]

        # Apply tags filter (word must have ALL specified tags)
        if tags:
            vocab = [v for v in vocab if self._match_tags(v, tags)]

        # Apply usage filter
        if usage:
            vocab = [v for v in vocab if self._match_usage(v, usage)]

        # Apply exclusion filter (recently published)
        if exclude_ids:
            vocab = [v for v in vocab if v.get("id") not in exclude_ids]

        # Shuffle and limit
        random.seed()
        random.shuffle(vocab)
        return vocab[:limit]

    def _match_theme(self, word: dict, theme: str) -> bool:
        """Check if word matches theme"""
        keywords = self.THEME_KEYWORDS.get(theme, [])

        # 检查多个字段
        search_text = " ".join([
            str(word.get("word", "")),
            str(word.get("meaning", "")),
            str(word.get("category", "")),
            str(word.get("theme", "")),
            " ".join(word.get("tags", [])),
        ]).lower()

        return any(kw.lower() in search_text for kw in keywords)

    def _match_tags(self, word: dict, tags: list) -> bool:
        """Check if word has all specified tags"""
        word_tags = set(word.get("tags", []))
        required_tags = set(tags)

        return required_tags.issubset(word_tags)

    def _match_usage(self, word: dict, usage: str) -> bool:
        """Check if word matches usage pattern"""
        search_text = " ".join([
            str(word.get("meaning", "")),
            str(word.get("usage", "")),
            " ".join(word.get("examples", [])),
        ]).lower()

        return usage.lower() in search_text

    def get_recent_published_ids(self, days: int = 30) -> set[str]:
        """
        Get IDs of words published in the last N days.

        Args:
            days: Number of days to look back

        Returns:
            Set of word IDs to exclude
        """
        from datetime import datetime, timedelta

        history = self.load_history()
        cutoff = datetime.now() - timedelta(days=days)
        cutoff_ts = cutoff.timestamp()

        recent_ids = set()
        for entry in history:
            if entry.get("timestamp", 0) >= cutoff_ts:
                recent_ids.add(entry.get("word_id"))

        return recent_ids

    def get_available_themes(self) -> list[str]:
        """Get list of available themes"""
        return list(self.THEME_KEYWORDS.keys())

    def get_available_tags(self) -> list[str]:
        """Get list of available tags"""
        return ["verb", "noun", "adj", "adv", "transitive", "intransitive", "keigo", "casual"]


# Singleton instance for convenience
_db_instance: Optional[DatabaseTool] = None


def get_database() -> DatabaseTool:
    """Get or create database tool singleton"""
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseTool()
    return _db_instance


def query_vocabulary(
    theme: Optional[str] = None,
    level: Optional[str] = None,
    tags: Optional[list[str]] = None,
    usage: Optional[str] = None,
    limit: int = 12,
    exclude_recent: bool = True,
    days: int = 30,
) -> list[dict]:
    """
    Convenience function for vocabulary queries.

    Args:
        theme: Theme filter
        level: JLPT level filter
        tags: List of tags
        usage: Usage pattern
        limit: Number of words to return
        exclude_recent: Whether to exclude recently published
        days: Days to look back for recent publishes

    Returns:
        List of vocabulary entries
    """
    db = get_database()
    exclude_ids = db.get_recent_published_ids(days) if exclude_recent else None
    return db.query(
        theme=theme,
        level=level,
        tags=tags,
        usage=usage,
        limit=limit,
        exclude_ids=exclude_ids
    )
