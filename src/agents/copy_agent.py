"""
Copy Agent - 生成小红书文案
"""

from typing import Optional
from .base_agent import Agent


class CopyAgent(Agent):
    """文案专家 - 生成小红书爆款文案"""

    role = "Copy Agent"
    goal = "生成吸引人的小红书文案"

    def __init__(self):
        self.generated_copy = {}
        self.last_input = {}

    def execute(
        self,
        words: list[dict],
        category: Optional[str] = None,
        level: Optional[str] = None
    ) -> dict:
        """
        执行文案生成

        Args:
            words: 词汇列表
            category: 分类
            level: 级别

        Returns:
            文案字典 {title, body, hashtags}
        """
        self.last_input = {
            "words": words,
            "category": category,
            "level": level
        }

        # TODO: 调用实际的文案生成 API
        # 目前是 mock
        print(f"[Copy Agent] Generating copy for {len(words)} words...")

        # 生成 mock 文案
        theme = category or "日语学习"
        self.generated_copy = {
            "title": f"📚 6个{theme}词汇｜日语学习必备✨",
            "body": f"""姐妹们！今天学习{len(words)}个{theme}词汇！

学会这些词，看日剧、听日语歌再也不怕听不懂啦～

加油！💪
关注我，每天学习实用日语～""",
            "hashtags": [
                "#JLPT",
                "#日语学习",
                "#日本語",
                f"#{theme}",
                "#学日语",
                "#日语入门",
                "#语言学习"
            ]
        }

        print("[Copy Agent] Copy generated successfully")
        return self.generated_copy

    def review(self) -> bool:
        """
        审核文案

        Returns:
            True 如果文案符合要求
        """
        if not self.generated_copy:
            print("[Copy Agent] Review FAILED: No copy generated")
            return False

        # 检查标题
        if "title" not in self.generated_copy:
            print("[Copy Agent] Review FAILED: Missing title")
            return False

        # 检查正文
        if "body" not in self.generated_copy:
            print("[Copy Agent] Review FAILED: Missing body")
            return False

        # 检查标签
        hashtags = self.generated_copy.get("hashtags", [])
        if len(hashtags) < 5:
            print(f"[Copy Agent] Review FAILED: Too few hashtags ({len(hashtags)})")
            return False

        print("[Copy Agent] Review PASSED: Copy looks good")
        return True

    def get_last_copy(self) -> dict:
        """获取上次生成的文案"""
        return self.generated_copy
