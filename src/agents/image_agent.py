"""
Image Agent - 生成闪卡图片
"""

from typing import Optional
from .base_agent import Agent


class ImageAgent(Agent):
    """图片专家 - 生成闪卡图片"""

    role = "Image Agent"
    goal = "生成分层合成的闪卡图片"

    def __init__(self, output_dir: str = "output/cards"):
        self.output_dir = output_dir
        self.generated_images = []
        self.last_input = {}

    def execute(self, words: list[dict], style: str = "kawaii_cute") -> list[str]:
        """
        执行图片生成

        Args:
            words: 词汇列表
            style: 风格 (kawaii_cute/anime_line_art/flat_minimal/hand_drawn_warm)

        Returns:
            图片路径列表
        """
        self.last_input = {
            "words": words,
            "style": style,
            "count": len(words)
        }

        # TODO: 调用实际的图片生成 API
        # 目前是 mock
        print(f"[Image Agent] Generating {len(words)} images in {style} style...")

        # 生成 mock 路径
        self.generated_images = [
            f"{self.output_dir}/word_{i+1}.png"
            for i in range(len(words))
        ]

        print(f"[Image Agent] Generated {len(self.generated_images)} images")
        return self.generated_images

    def review(self) -> bool:
        """
        审核图片

        Returns:
            True 如果图片符合要求
        """
        if not self.generated_images:
            print("[Image Agent] Review FAILED: No images generated")
            return False

        # 检查数量
        if len(self.generated_images) != self.last_input.get("count"):
            print("[Image Agent] Review FAILED: Image count mismatch")
            return False

        # TODO: 实际检查图片质量

        print(f"[Image Agent] Review PASSED: {len(self.generated_images)} images")
        return True

    def get_last_images(self) -> list[str]:
        """获取上次生成的图片"""
        return self.generated_images
