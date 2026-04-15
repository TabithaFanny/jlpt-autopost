"""
i18n Package - 多语言文案支持

PRD Section 6.3.9 / US-022

当前支持：zh-CN (简体中文)
计划支持：en-US, ja-JP, ko-KR
"""

from .base import I18nCopyGenerator, PLATFORM_LOCALE_REQUIREMENTS

__all__ = [
    "I18nCopyGenerator",
    "PLATFORM_LOCALE_REQUIREMENTS",
]
