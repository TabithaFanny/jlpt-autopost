#!/usr/bin/env python3
"""
测试引流图生成（3种方法）+ 小红书文案生成

Option A: 使用 LeadCardGenerator（代码绘制）
Option B: 使用 NanoBanana API（直接调用）
Option C: 使用 baoyu-imagine skill（高质量 AI 生成）
"""

import sys
import os
import json
import random
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from step3_content_optimization import LeadCardGenerator, XHSCopyGenerator
from image_generator_service import NanoBananaImageGenerator, MiniMaxImageGenerator


def load_test_data():
    """加载测试数据"""
    with open("data/test_vocabulary.json", "r", encoding="utf-8") as f:
        db = json.load(f)

    # 随机选择 6 个单词
    all_words = db['vocabulary']
    selected = random.sample(all_words, 6)

    print(f"[INFO] Selected {len(selected)} words:")
    for w in selected:
        print(f"  - {w['word']} ({w['kana']}) - {w['chinese']}")

    return selected


def test_option_a(cards_data: list[dict]):
    """Option A: 使用 LeadCardGenerator（代码绘制）"""
    print("\n" + "="*60)
    print("[Option A] LeadCardGenerator（代码绘制）")
    print("="*60)

    generator = LeadCardGenerator()
    output_path = generator.generate_lead_image(cards_data, date="2026-04-01")

    print(f"\n[OK] Option A 完成: {output_path}")
    return output_path


def test_option_b(cards_data: list[dict]):
    """Option B: 使用 NanoBanana API（直接调用）"""
    print("\n" + "="*60)
    print("[Option B] NanoBanana API（直接调用）")
    print("="*60)

    # 构建引流图 prompt
    words_list = "\n".join([
        f"- {w['word']} ({w['kana']}) - {w['chinese']}"
        for w in cards_data
    ])

    prompt = f"""创建一张日语学习引流图（1080x1350）

要求：
- 渐变背景（温暖色调）
- 顶部显示 "关注 @HelloWords" 或 "Follow @jlpt_daily"
- 中间展示今日 6 个单词（网格布局）：
{words_list}
- 底部显示 "每日学习 | JLPT"
- 日系美学，简洁清新
- 适合小红书/Instagram 发布

风格：柔和色彩，清晰排版，学习氛围感"""

    print(f"\n[INFO] Prompt length: {len(prompt)} chars")
    print(f"[INFO] Calling NanoBanana API...")

    generator = NanoBananaImageGenerator()
    image = generator.generate_image(prompt, aspect_ratio="4:5")

    # 保存图片
    output_dir = Path("output/optimized")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "lead_card_option_b_2026-04-01.png"
    image.save(output_path, "PNG")

    print(f"\n[OK] Option B 完成: {output_path}")
    return output_path


def test_option_c(cards_data: list[dict]):
    """Option C: 使用 MiniMax API（高质量 AI 生成）"""
    print("\n" + "="*60)
    print("[Option C] MiniMax API（高质量 AI 生成）")
    print("="*60)

    # 构建引流图 prompt
    words_list = "\n".join([
        f"- {w['word']} ({w['kana']}) - {w['chinese']}"
        for w in cards_data
    ])

    prompt = f"""创建一张日语学习引流图（1080x1350）

要求：
- 渐变背景（温暖色调，日系美学）
- 顶部显示 "关注 @HelloWords" 或 "Follow @HelloWords"
- 中间展示今日 6 个单词（清晰网格布局）：
{words_list}
- 底部显示 "JLPT 每日学习"
- 简洁清新，适合社交媒体分享

风格：柔和色彩，清晰排版，学习氛围感，日系小清新"""

    print(f"\n[INFO] Prompt length: {len(prompt)} chars")
    print(f"[INFO] Calling MiniMax API...")

    generator = MiniMaxImageGenerator()
    image = generator.generate_image(prompt, aspect_ratio="3:4")

    # 保存图片
    output_dir = Path("output/optimized")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "lead_card_option_c_2026-04-01.png"
    image.save(output_path, "PNG")

    print(f"\n[OK] Option C 完成: {output_path}")
    return output_path


def test_xhs_copy(cards_data: list[dict]):
    """测试小红书文案生成"""
    print("\n" + "="*60)
    print("[XHS Copy] 小红书文案生成")
    print("="*60)

    # 检查 API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("[ERROR] ANTHROPIC_API_KEY not set")
        print("[INFO] 请设置环境变量：export ANTHROPIC_API_KEY=your_key")
        return None

    generator = XHSCopyGenerator(api_key)

    # 获取 level
    level = cards_data[0].get("level", "N5") if cards_data else "N5"

    print(f"\n[INFO] Generating copy for {len(cards_data)} words (Level: {level})")

    copy_data = generator.generate(cards_data, level=level)

    print(f"\n[OK] 文案生成完成:")
    print(f"  标题: {copy_data.get('title', '')}")
    print(f"  正文: {copy_data.get('body', '')[:100]}...")
    print(f"  标签数: {len(copy_data.get('hashtags', []))}")

    # 保存文案
    output_path = generator.save_copy(copy_data, date="2026-04-01")

    return output_path


def main():
    """主函数"""
    print("\n" + "="*60)
    print("引流图生成 + 小红书文案测试")
    print("="*60)

    # 加载测试数据
    cards_data = load_test_data()

    # Option A: LeadCardGenerator
    try:
        path_a = test_option_a(cards_data)
    except Exception as e:
        print(f"[ERROR] Option A failed: {e}")
        path_a = None

    # Option B: NanoBanana API
    try:
        path_b = test_option_b(cards_data)
    except Exception as e:
        print(f"[ERROR] Option B failed: {e}")
        path_b = None

    # Option C: baoyu-imagine skill
    try:
        path_c = test_option_c(cards_data)
    except Exception as e:
        print(f"[ERROR] Option C failed: {e}")
        path_c = None

    # 小红书文案生成
    try:
        copy_path = test_xhs_copy(cards_data)
    except Exception as e:
        print(f"[ERROR] XHS copy generation failed: {e}")
        copy_path = None

    # 总结
    print("\n" + "="*60)
    print("✅ 测试完成")
    print("="*60)
    print(f"\n生成的文件:")
    if path_a:
        print(f"  Option A: {path_a}")
    if path_b:
        print(f"  Option B: {path_b}")
    if path_c:
        print(f"  Option C: {path_c}")
    else:
        print(f"  Option C: 需要手动使用 /imagine 命令")
    if copy_path:
        print(f"  XHS Copy: {copy_path}")


if __name__ == "__main__":
    # 设置 API keys
    os.environ["NANOBANANA_API_KEY"] = "x-B6HlLahuyAXAZWKnxQdPbaNVBRcfRpvF7E9ldeHkB8lhokEO"

    # 如果有 ANTHROPIC_API_KEY，设置它
    # os.environ["ANTHROPIC_API_KEY"] = "your_key_here"

    main()
