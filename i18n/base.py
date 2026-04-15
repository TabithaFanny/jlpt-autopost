"""
I18n Copy Generator - 多语言文案生成器

PRD Section 6.3.9 / US-022

设计：
- I18nCopyGenerator 基类
- 当前支持 zh-CN
- 预留 en-US, ja-JP, ko-KR 接口
"""

import json
import logging
from pathlib import Path
from typing import Any, Optional
from dataclasses import dataclass


# PRD Section 6.3.9 平台-语言映射
PLATFORM_LOCALE_REQUIREMENTS: dict[str, str] = {
    "xiaohongshu": "zh-CN",
    "instagram": "en-US",       # Instagram 国际版
    "instagram_jp": "ja-JP",   # Instagram 日本版
    "wechat_video": "zh-CN",
}

SUPPORTED_LOCALES = ["zh-CN", "en-US", "ja-JP", "ko-KR"]


@dataclass
class CopyTemplate:
    """文案模板"""
    title_template: str
    body_template: str
    hashtag_template: list[str]

    @classmethod
    def from_dict(cls, data: dict) -> "CopyTemplate":
        return cls(
            title_template=data.get("title_template", ""),
            body_template=data.get("body_template", ""),
            hashtag_template=data.get("hashtag_template", [])
        )


class I18nCopyGenerator:
    """
    多语言文案生成器

    PRD Section 6.3.9:
    - 当前支持 zh-CN（简体中文）
    - 预留 en-US, ja-JP, ko-KR 接口

    使用方式：
    ```python
    generator = I18nCopyGenerator(locale="zh-CN")
    copy = generator.generate(flashcards, platform="xiaohongshu")
    ```
    """

    def __init__(
        self,
        locale: str = "zh-CN",
        prompts_dir: str = "i18n/prompts"
    ):
        """
        Args:
            locale: 语言代码 (zh-CN, en-US, ja-JP, ko-KR)
            prompts_dir: Prompt 模板目录
        """
        self.locale = locale
        self.prompts_dir = Path(prompts_dir)
        self._prompts: Optional[CopyTemplate] = None
        self._logger = logging.getLogger(f"I18nCopyGenerator.{locale}")

        if locale not in SUPPORTED_LOCALES:
            self._logger.warning(
                f"Locale {locale} not fully supported, using zh-CN fallback"
            )

    def _load_prompts(self, locale: str) -> CopyTemplate:
        """
        加载对应语言的 Prompt 模板

        Args:
            locale: 语言代码

        Returns:
            CopyTemplate 实例
        """
        # 尝试加载对应语言的模板
        possible_paths = [
            self.prompts_dir / f"{locale}.json",
            self.prompts_dir / f"{locale}.txt",
            # Fallback 到 zh-CN
            self.prompts_dir / "zh-CN.json",
            self.prompts_dir / "zh-CN.txt",
        ]

        for path in possible_paths:
            if path.exists():
                if path.suffix == ".json":
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    return CopyTemplate.from_dict(data)
                else:
                    # TXT 格式：简单按行分割
                    with open(path, "r", encoding="utf-8") as f:
                        lines = [l.strip() for l in f if l.strip()]
                    return CopyTemplate(
                        title_template=lines[0] if len(lines) > 0 else "",
                        body_template="\n".join(lines[1:]) if len(lines) > 1 else "",
                        hashtag_template=[]
                    )

        # 完全找不到，使用默认模板
        self._logger.warning(f"No prompt file found, using defaults")
        return self._get_default_template()

    def _get_default_template(self) -> CopyTemplate:
        """获取默认模板（zh-CN）"""
        return CopyTemplate(
            title_template="{emoji} {level}词汇学习｜{theme}",
            body_template="""姐妹们！今天学习 {count} 个{theme}词汇！

学会这些词，看日剧、听日语歌再也不怕听不懂啦～

{word_list}

每天积累一点点，日语进步看得见！💪

加油！一起打卡学习吧～🌸

关注我，每天学习实用日语～""",
            hashtag_template=[
                "#JLPT",
                "#日语学习",
                "#日本語",
                "#{theme}",
                "#学日语",
                "#日语入门",
                "#语言学习",
                "#日本",
                "#jlpt_prep",
                "#studyjapanese",
            ]
        )

    @property
    def prompts(self) -> CopyTemplate:
        """获取当前语言的模板（懒加载）"""
        if self._prompts is None:
            self._prompts = self._load_prompts(self.locale)
        return self._prompts

    def generate(
        self,
        flashcards: list[dict],
        platform: str = "xiaohongshu",
        **kwargs
    ) -> dict:
        """
        生成多语言文案

        Args:
            flashcards: 闪卡数据列表
            platform: 平台名称
            **kwargs: 其他参数（theme, level 等）

        Returns:
            {
                "locale": "zh-CN",
                "title": "...",
                "body": "...",
                "hashtags": [...],
            }
        """
        # 确定语言
        locale = kwargs.get("locale", self.locale)

        # 如果指定了平台，根据映射确定语言
        if platform in PLATFORM_LOCALE_REQUIREMENTS:
            locale = PLATFORM_LOCALE_REQUIREMENTS[platform]

        # 重新加载对应语言的模板
        if locale != self.locale:
            self._prompts = self._load_prompts(locale)
            self.locale = locale

        # 准备数据
        word_list = "、".join([
            f"{c.get('word', '')}（{c.get('kana', '')}）"
            for c in flashcards
        ])

        theme = kwargs.get("theme", flashcards[0].get("category", "日语") if flashcards else "日语")
        level = kwargs.get("level", flashcards[0].get("level", "N3") if flashcards else "N3")
        count = len(flashcards)

        # 填充模板
        title = self.prompts.title_template.format(
            emoji=self._get_emoji_for_theme(theme),
            level=level,
            theme=theme
        )

        body = self.prompts.body_template.format(
            count=count,
            theme=theme,
            word_list=word_list,
            level=level
        )

        # 生成 hashtags
        hashtags = [
            h.replace("{theme}", theme) if "{theme}" in h else h
            for h in self.prompts.hashtag_template
        ]

        return {
            "locale": self.locale,
            "title": title,
            "body": body,
            "hashtags": hashtags,
            "platform": platform,
            "flashcard_count": count,
        }

    def _get_emoji_for_theme(self, theme: str) -> str:
        """根据主题返回 emoji"""
        emoji_map = {
            "cooking": "🍳",
            "food": "🍜",
            "sports": "⚽",
            "study": "📚",
            "daily_life": "🏠",
            "emotions": "💕",
            "business": "💼",
            "travel": "✈️",
            "nature": "🌸",
        }
        return emoji_map.get(theme, "📚")

    def get_supported_locales(self) -> list[str]:
        """获取支持的语言列表"""
        return SUPPORTED_LOCALES.copy()

    def is_locale_supported(self, locale: str) -> bool:
        """检查语言是否支持"""
        return locale in SUPPORTED_LOCALES


# 便捷函数
def generate_i18n_copy(
    flashcards: list[dict],
    locale: str = "zh-CN",
    platform: str = "xiaohongshu",
    **kwargs
) -> dict:
    """
    生成多语言文案

    Args:
        flashcards: 闪卡数据
        locale: 语言
        platform: 平台
        **kwargs: 其他参数

    Returns:
        文案字典
    """
    generator = I18nCopyGenerator(locale=locale)
    return generator.generate(flashcards, platform, **kwargs)
