#!/usr/bin/env python3
"""
测试多词主题卡片生成器
"""

import sys
import os
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from step1_data_processing import VocabLoader
from step2_card_generation import (
    ThematicCardGenerator,
    STYLE_TEMPLATES,
    ACCOUNT_STYLE_MAP,
    generate_thematic_card,
    generate_for_account
)


def test_style_templates():
    """测试风格模板"""
    print("=" * 60)
    print("📋 Available Styles:")
    print("=" * 60)

    for style_key, config in STYLE_TEMPLATES.items():
        print(f"\n🎨 {style_key}")
        print(f"   名称: {config['name']}")
        print(f"   描述: {config['description']}")
        print(f"   账号: {', '.join(config['accounts'])}")


def test_account_mapping():
    """测试账号映射"""
    print("\n" + "=" * 60)
    print("🔗 Account → Style Mapping:")
    print("=" * 60)

    for account, style in ACCOUNT_STYLE_MAP.items():
        style_name = STYLE_TEMPLATES[style]['name']
        print(f"   {account:20s} → {style:20s} ({style_name})")


def test_vocab_loading():
    """测试词库加载"""
    print("\n" + "=" * 60)
    print("📚 Testing Vocabulary Loading:")
    print("=" * 60)

    try:
        loader = VocabLoader()
        vocab = loader.load_vocab()
        words = loader.sample_words(vocab, n=6)

        print(f"\n✅ Loaded {len(vocab)} words from database")
        print(f"✅ Sampled {len(words)} words:")

        for w in words:
            print(f"   - {w.get('word')} ({w.get('kana')}) - {w.get('meaning')}")

        return words

    except Exception as e:
        print(f"\n❌ Vocab loading failed: {e}")
        return None


def test_card_generation(words: list[dict], style: str = "hand_drawn_warm"):
    """测试卡片生成"""
    print("\n" + "=" * 60)
    print(f"🎨 Testing Card Generation (Style: {style}):")
    print("=" * 60)

    # 检查 API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\n⚠️  ANTHROPIC_API_KEY not set, skipping generation test")
        print("   Set it with: export ANTHROPIC_API_KEY='your-key'")
        return

    try:
        # 准备数据（需要转换格式）
        cards_data = []
        for w in words:
            cards_data.append({
                "word": w.get("word", ""),
                "kana": w.get("kana", ""),
                "english": w.get("meaning", "").split("、")[0],  # 取第一个释义
                "chinese": w.get("meaning", ""),
                "level": w.get("level", "N3")
            })

        generator = ThematicCardGenerator()

        print(f"\n🔄 Generating card with {len(cards_data)} words...")
        print(f"   Style: {STYLE_TEMPLATES[style]['name']}")

        output_path = generator.generate_card(
            cards_data,
            style=style,
            theme="general",
            date="2026-04-01"
        )

        print(f"\n✅ Card generated successfully!")
        print(f"   Path: {output_path}")
        print(f"   Size: {output_path.stat().st_size / 1024:.1f} KB")

        return output_path

    except Exception as e:
        print(f"\n❌ Card generation failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_account_generation(words: list[dict], account: str = "hellowords_main"):
    """测试账号自动选择风格"""
    print("\n" + "=" * 60)
    print(f"🏢 Testing Account-Based Generation (Account: {account}):")
    print("=" * 60)

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\n⚠️  ANTHROPIC_API_KEY not set, skipping test")
        return

    try:
        # 准备数据
        cards_data = []
        for w in words:
            cards_data.append({
                "word": w.get("word", ""),
                "kana": w.get("kana", ""),
                "english": w.get("meaning", "").split("、")[0],
                "chinese": w.get("meaning", ""),
                "level": w.get("level", "N3")
            })

        print(f"\n🔄 Generating card for account: {account}")

        output_path = generate_for_account(
            cards_data,
            account_name=account,
            theme="general",
            date="2026-04-01"
        )

        print(f"\n✅ Card generated successfully!")
        print(f"   Path: {output_path}")

        return output_path

    except Exception as e:
        print(f"\n❌ Generation failed: {e}")
        return None


def main():
    """主测试流程"""
    print("\n" + "=" * 60)
    print("🧪 JLPT Thematic Card Generator - Test Suite")
    print("=" * 60)

    # 1. 测试风格模板
    test_style_templates()

    # 2. 测试账号映射
    test_account_mapping()

    # 3. 测试词库加载
    words = test_vocab_loading()

    if not words:
        print("\n❌ Cannot continue without vocabulary data")
        return

    # 4. 测试卡片生成（可选，需要 API key）
    api_key = os.environ.get("ANTHROPIC_API_KEY")

    if api_key:
        print("\n" + "=" * 60)
        print("🎯 API Key detected, running generation tests...")
        print("=" * 60)

        # 测试单个风格
        test_card_generation(words, style="hand_drawn_warm")

        # 测试账号自动选择
        # test_account_generation(words, account="hellowords_main")
    else:
        print("\n" + "=" * 60)
        print("ℹ️  Skipping generation tests (no API key)")
        print("   To test generation, set ANTHROPIC_API_KEY")
        print("=" * 60)

    print("\n" + "=" * 60)
    print("✅ Test suite completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
