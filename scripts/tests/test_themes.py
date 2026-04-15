#!/usr/bin/env python3
"""
测试不同主题的多词卡生成
主题：烹饪、运动、学习
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from step2_card_generation import ThematicCardGenerator


# ============ 测试数据 ============

# 主题1: 烹饪动词（已测试）
COOKING_WORDS = [
    {"word": "切る", "kana": "きる", "english": "cut", "chinese": "切、切割"},
    {"word": "焼く", "kana": "やく", "english": "grill", "chinese": "烤、烧"},
    {"word": "煮る", "kana": "にる", "english": "boil", "chinese": "煮"},
    {"word": "炒める", "kana": "いためる", "english": "stir-fry", "chinese": "炒"},
    {"word": "揚げる", "kana": "あげる", "english": "deep-fry", "chinese": "炸"},
    {"word": "蒸す", "kana": "むす", "english": "steam", "chinese": "蒸"},
]

# 主题2: 运动动词
SPORTS_WORDS = [
    {"word": "走る", "kana": "はしる", "english": "run", "chinese": "跑"},
    {"word": "泳ぐ", "kana": "およぐ", "english": "swim", "chinese": "游泳"},
    {"word": "投げる", "kana": "なげる", "english": "throw", "chinese": "投、扔"},
    {"word": "蹴る", "kana": "ける", "english": "kick", "chinese": "踢"},
    {"word": "跳ぶ", "kana": "とぶ", "english": "jump", "chinese": "跳"},
    {"word": "登る", "kana": "のぼる", "english": "climb", "chinese": "攀登"},
]

# 主题3: 学习动词
STUDY_WORDS = [
    {"word": "読む", "kana": "よむ", "english": "read", "chinese": "读"},
    {"word": "書く", "kana": "かく", "english": "write", "chinese": "写"},
    {"word": "覚える", "kana": "おぼえる", "english": "memorize", "chinese": "记住"},
    {"word": "調べる", "kana": "しらべる", "english": "investigate", "chinese": "查、调查"},
    {"word": "考える", "kana": "かんがえる", "english": "think", "chinese": "思考"},
    {"word": "理解する", "kana": "りかいする", "english": "understand", "chinese": "理解"},
]


def test_theme(theme_name: str, words: list[dict], style: str = "kawaii_cute"):
    """
    测试单个主题的图片生成

    Args:
        theme_name: 主题名称（用于文件命名）
        words: 单词列表
        style: 视觉风格
    """
    print(f"\n{'='*60}")
    print(f"测试主题: {theme_name} | 风格: {style}")
    print(f"{'='*60}\n")

    # 创建生成器（禁用详细 prompt 生成，使用简单模板）
    generator = ThematicCardGenerator(
        service="nanobanana",
        use_detailed_prompt=False  # 暂时禁用 Claude prompt 生成
    )

    # 生成卡片
    try:
        image_path = generator.generate_card(
            cards_data=words,
            style=style,
            theme=theme_name
        )

        print(f"\n✅ 生成成功: {image_path}")
        print(f"   主题: {theme_name}")
        print(f"   风格: {style}")
        print(f"   单词数: {len(words)}")

        return image_path

    except Exception as e:
        print(f"\n❌ 生成失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_all_themes():
    """测试所有主题"""
    print("\n" + "="*60)
    print("多主题卡片生成测试")
    print("="*60)

    themes = [
        ("cooking", COOKING_WORDS, "烹饪动词"),
        ("sports", SPORTS_WORDS, "运动动词"),
        ("study", STUDY_WORDS, "学习动词"),
    ]

    # 默认使用 kawaii_cute 风格
    style = "kawaii_cute"

    results = []

    for theme_id, words, theme_cn in themes:
        print(f"\n[{len(results)+1}/{len(themes)}] 正在生成: {theme_cn}")

        result = test_theme(theme_id, words, style)
        results.append({
            "theme": theme_cn,
            "theme_id": theme_id,
            "path": result,
            "success": result is not None
        })

    # 打印总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60 + "\n")

    success_count = sum(1 for r in results if r["success"])

    for i, r in enumerate(results, 1):
        status = "✅" if r["success"] else "❌"
        print(f"{i}. {status} {r['theme']}")
        if r["success"]:
            print(f"   路径: {r['path']}")

    print(f"\n成功率: {success_count}/{len(results)}")

    if success_count == len(results):
        print("\n🎉 所有主题测试通过！")
    else:
        print(f"\n⚠️  {len(results) - success_count} 个主题生成失败")


def test_different_styles():
    """测试不同风格（使用运动主题）"""
    print("\n" + "="*60)
    print("多风格测试（运动主题）")
    print("="*60)

    styles = [
        "hand_drawn_warm",
        "anime_line_art",
        "flat_minimal",
        "kawaii_cute"
    ]

    results = []

    for style in styles:
        print(f"\n[{len(results)+1}/{len(styles)}] 正在生成: {style}")

        result = test_theme("sports", SPORTS_WORDS, style)
        results.append({
            "style": style,
            "path": result,
            "success": result is not None
        })

    # 打印总结
    print("\n" + "="*60)
    print("风格测试总结")
    print("="*60 + "\n")

    success_count = sum(1 for r in results if r["success"])

    for i, r in enumerate(results, 1):
        status = "✅" if r["success"] else "❌"
        print(f"{i}. {status} {r['style']}")
        if r["success"]:
            print(f"   路径: {r['path']}")

    print(f"\n成功率: {success_count}/{len(results)}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="测试不同主题的卡片生成")
    parser.add_argument(
        "--mode",
        choices=["themes", "styles", "all"],
        default="themes",
        help="测试模式: themes=测试不同主题, styles=测试不同风格, all=全部测试"
    )

    args = parser.parse_args()

    if args.mode == "themes":
        test_all_themes()
    elif args.mode == "styles":
        test_different_styles()
    elif args.mode == "all":
        test_all_themes()
        print("\n\n")
        test_different_styles()
