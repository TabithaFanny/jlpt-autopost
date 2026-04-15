"""
Fallback Strategy Tool - PRD Section 5.3

分层 Fallback 策略：
1. Level 1: 使用通用插画 prompt 重试（最多3次，轮询）
2. Level 2: 纯白插画 (Image.new)
3. Level 3: 无插画模式（仅文字层）
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from PIL import Image

# PRD Section 5.3.2 通用插画 Fallback Prompts（按主题轮询）
FALLBACK_ILLUSTRATIONS: dict[str, list[str]] = {
    "general": [
        "a cute Japanese omamori good luck charm",
        "an open Japanese textbook with a pencil",
        "a traditional Japanese torii gate at sunset",
    ],
    "food": [
        "a steaming bowl of Japanese ramen",
        "a beautiful sushi platter with chopsticks",
        "a traditional Japanese tea ceremony set",
    ],
    "nature": [
        "a cherry blossom tree in full bloom",
        "a traditional Japanese garden with koi pond",
        "mount fuji with clear blue sky",
    ],
    "daily_life": [
        "a cozy Japanese living room with tatami",
        "a traditional Japanese lantern at dusk",
        "a cute cat sleeping on a Japanese pillow",
    ],
    "抽象词": [
        "a glowing light bulb with sparkles",
        "a heart shape with gentle rays",
        "a Japanese wave pattern with soft colors",
    ],
    "emotions": [
        "a happy face with rosy cheeks",
        "a heart with sparkles and stars",
        "a gentle cloud with soft raindrops",
    ],
}

# PRD Section 5.3.3 按词性/主题的 Fallback 映射
THEME_TO_FALLBACK_CATEGORY: dict[str, str] = {
    "cooking": "food",
    "sports": "general",
    "study": "general",
    "daily_life": "daily_life",
    "emotions": "抽象词",
    "business": "general",
    "travel": "nature",
    "nature": "nature",
}

# 纯白插画兜底
FALLBACK_BLANK_ILLUSTRATION_SIZE = (600, 600)


class FallbackLogger:
    """Fallback 日志记录器"""

    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.fallback_log: list[dict] = []

    def log(
        self,
        word_id: str,
        original_prompt: str,
        fallback_level: int,
        fallback_prompt: Optional[str] = None,
        success: bool = True,
        error: Optional[str] = None,
    ):
        """记录 fallback 事件"""
        entry = {
            "word_id": word_id,
            "original_prompt": original_prompt,
            "fallback_used": True,
            "fallback_level": fallback_level,
            "fallback_prompt": fallback_prompt,
            "success": success,
            "error": error,
            "timestamp": datetime.now().isoformat(),
        }
        self.fallback_log.append(entry)

        # 实时记录到文件
        log_file = self.log_dir / f"fallback_{datetime.now().strftime('%Y%m%d')}.json"
        with open(log_file, "w", encoding="utf-8") as f:
            json.dump(self.fallback_log, f, ensure_ascii=False, indent=2)

        return entry

    def get_stats(self) -> dict:
        """获取 fallback 统计"""
        total = len(self.fallback_log)
        if total == 0:
            return {"total": 0}

        level_counts = {}
        for entry in self.fallback_log:
            level = entry.get("fallback_level", 0)
            level_counts[level] = level_counts.get(level, 0) + 1

        return {
            "total": total,
            "by_level": level_counts,
            "success_rate": sum(1 for e in self.fallback_log if e.get("success")) / total,
        }


class FallbackStrategy:
    """
    PRD Section 5.3 分层 Fallback 策略

    流程：
    1. 尝试主流程（使用 visual_prompt_en）
    2. 失败 → Fallback Level 1: 使用主题相关通用插画
    3. 再失败 → Fallback Level 2: 纯白插画
    4. 最终兜底 → Fallback Level 3: 无插画模式
    """

    def __init__(
        self,
        theme: str = "general",
        max_retries_per_level: int = 3,
        log_dir: str = "logs",
    ):
        self.theme = theme
        self.max_retries_per_level = max_retries_per_level
        self.logger = FallbackLogger(log_dir)

        # 获取主题对应的 fallback category
        self.fallback_category = THEME_TO_FALLBACK_CATEGORY.get(theme, "general")
        self.fallback_prompts = FALLBACK_ILLUSTRATIONS.get(
            self.fallback_category,
            FALLBACK_ILLUSTRATIONS["general"]
        )

        # 当前 fallback 索引
        self._current_fallback_idx = 0

    def get_next_fallback_prompt(self) -> Optional[str]:
        """获取下一个 fallback prompt（轮询）"""
        if self._current_fallback_idx >= len(self.fallback_prompts):
            return None

        prompt = self.fallback_prompts[self._current_fallback_idx]
        self._current_fallback_idx += 1
        return prompt

    def create_blank_illustration(self) -> Image.Image:
        """创建纯白插画（Fallback Level 2）"""
        return Image.new(
            "RGBA",
            FALLBACK_BLANK_ILLUSTRATION_SIZE,
            (255, 255, 255, 255)
        )

    def should_skip_illustration(self) -> bool:
        """判断是否应该跳过插画层（Fallback Level 3）"""
        # 只有当 Level 1 和 Level 2 都失败时才跳过
        return self._current_fallback_idx >= len(self.fallback_prompts)

    def execute_with_fallback(
        self,
        word_id: str,
        original_prompt: str,
        generate_func,
        *args,
        **kwargs,
    ) -> tuple[Optional[Image.Image], int, Optional[str]]:
        """
        执行带 fallback 的图片生成

        Args:
            word_id: 单词 ID（用于日志）
            original_prompt: 原始 visual_prompt_en
            generate_func: 图片生成函数
            *args, **kwargs: 传递给生成函数的参数

        Returns:
            (image, fallback_level, fallback_prompt)
            - image: 生成的图片，None 表示跳过插画层
            - fallback_level: 使用的 fallback 级别（0=成功，1=通用插画，2=纯白，3=无插画）
            - fallback_prompt: 使用的 fallback prompt
        """
        fallback_level = 0
        fallback_prompt_used = None

        # 1. 尝试主流程
        try:
            image = generate_func(original_prompt, *args, **kwargs)
            self.logger.log(word_id, original_prompt, 0, success=True)
            return image, 0, None
        except Exception as e:
            pass

        # 2. Fallback Level 1: 使用主题相关通用插画
        for i in range(self.max_retries_per_level):
            fallback_prompt = self.get_next_fallback_prompt()
            if fallback_prompt is None:
                break

            try:
                fallback_level = 1
                fallback_prompt_used = fallback_prompt
                self.logger.log(
                    word_id,
                    original_prompt,
                    fallback_level,
                    fallback_prompt,
                    success=True
                )
                image = generate_func(fallback_prompt, *args, **kwargs)
                return image, fallback_level, fallback_prompt_used
            except Exception as e:
                self.logger.log(
                    word_id,
                    original_prompt,
                    fallback_level,
                    fallback_prompt,
                    success=False,
                    error=str(e)
                )
                continue

        # 3. Fallback Level 2: 纯白插画
        try:
            fallback_level = 2
            self.logger.log(
                word_id,
                original_prompt,
                fallback_level,
                fallback_prompt="<blank>",
                success=True
            )
            return self.create_blank_illustration(), 2, None
        except Exception as e:
            self.logger.log(
                word_id,
                original_prompt,
                fallback_level,
                fallback_prompt="<blank>",
                success=False,
                error=str(e)
            )

        # 4. Fallback Level 3: 无插画模式（返回 None 表示跳过插画层）
        fallback_level = 3
        self.logger.log(
            word_id,
            original_prompt,
            fallback_level,
            fallback_prompt=None,
            success=True
        )
        return None, 3, None

    def get_fallback_stats(self) -> dict:
        """获取 fallback 统计"""
        return self.logger.get_stats()


# 便捷函数
def get_fallback_strategy(theme: str = "general") -> FallbackStrategy:
    """获取 FallbackStrategy 实例"""
    return FallbackStrategy(theme=theme)


def get_fallback_prompt_for_theme(theme: str) -> list[str]:
    """获取主题对应的 fallback prompts"""
    category = THEME_TO_FALLBACK_CATEGORY.get(theme, "general")
    return FALLBACK_ILLUSTRATIONS.get(category, FALLBACK_ILLUSTRATIONS["general"])
