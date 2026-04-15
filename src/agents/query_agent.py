"""
Query Agent - 精确查询词汇
"""

import json
from typing import Optional
from .base_agent import Agent


class QueryAgent(Agent):
    """查询专家 - 根据 category 和 level 查询词汇"""

    role = "Query Agent"
    goal = "精确查询 JLPT 词汇"

    def __init__(self, vocab_path: str = "data/jlpt_vocab_db.json"):
        self.vocab_path = vocab_path
        self.vocab_data = []
        self.query_result = []
        self.last_query = {}

    def load_vocab(self):
        """加载词库"""
        try:
            with open(self.vocab_path, "r", encoding="utf-8") as f:
                self.vocab_data = json.load(f)
            return True
        except Exception as e:
            print(f"[ERROR] Failed to load vocab: {e}")
            return False

    def execute(
        self,
        category: Optional[str] = None,
        level: Optional[str] = None,
        limit: int = 6,
        random: bool = False
    ) -> list[dict]:
        """
        执行查询

        Args:
            category: 分类 (cooking/sports/study/daily_life/emotions/business/travel)
            level: 级别 (N1/N2/N3/N4/N5)
            limit: 返回数量
            random: 是否随机

        Returns:
            词汇列表
        """
        self.last_query = {
            "category": category,
            "level": level,
            "limit": limit,
            "random": random
        }

        # 加载词库
        if not self.vocab_data:
            self.load_vocab()

        # 过滤
        filtered = self.vocab_data

        if category:
            filtered = [w for w in filtered if w.get("category") == category]

        if level:
            filtered = [w for w in filtered if w.get("level") == level]

        # 返回结果
        if random:
            import random as rnd
            self.query_result = rnd.sample(filtered, min(limit, len(filtered)))
        else:
            self.query_result = filtered[:limit]

        print(f"[Query Agent] Found {len(self.query_result)} words")
        return self.query_result

    def review(self) -> bool:
        """
        审核查询结果

        Returns:
            True 如果结果符合要求
        """
        if not self.query_result:
            print("[Query Agent] Review FAILED: No results")
            return False

        # 检查数量
        if len(self.query_result) == 0:
            print("[Query Agent] Review FAILED: Empty result")
            return False

        # 检查重复
        word_ids = [w.get("id") for w in self.query_result]
        if len(word_ids) != len(set(word_ids)):
            print("[Query Agent] Review FAILED: Duplicate words found")
            return False

        # 检查字段
        for word in self.query_result:
            required_fields = ["word", "kana", "level"]
            for field in required_fields:
                if field not in word:
                    print(f"[Query Agent] Review FAILED: Missing field '{field}'")
                    return False

        print(f"[Query Agent] Review PASSED: {len(self.query_result)} words")
        return True

    def get_last_result(self) -> list[dict]:
        """获取上次查询结果"""
        return self.query_result

    def get_last_query(self) -> dict:
        """获取上次查询条件"""
        return self.last_query
