#!/usr/bin/env python3
"""
测试两步式工作流：Claude 生成详细 prompt → 图片生成
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from step1_data_processing import VocabLoader
from step2_card_generation import ThematicCardGenerator


def test_two_step_workflow():
    """测试两步式工作流"""
    print("=" * 60)
    print("🧪 Testing Two-Step Workflow")
    print("=" * 60)

    # 检查 API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\n❌ ANTHROPIC_API_KEY not set")
        return

    # 加载词库
    print("\n📚 Step 1: Loading vocabulary...")
    try:
        loader = VocabLoader()
        vocab = loader.load_vocab()
        words = loader.sample_words(vocab, n=6)
        print(f"✅ Loaded {len(words)} words")
    except Exception as e:
        print(f"❌ Failed: {e}")
        return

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

    print(f"📝 Words: {', '.join([c['word'] for c in cards_data])}")

    # 测试 1: 只生成 prompt
    print(f"\n{'='*60}")
    print("🎯 Test 1: Generate Prompt Only")
    print(f"{'='*60}")

    try:
        generator = ThematicCardGenerator(use_detailed_prompt=True)
        prompt = generator.generate_prompt_only(
            cards_data,
            style="kawaii_cute",
            theme="cooking",
            save_to_file=True
        )

        print(f"\n✅ Prompt generated successfully!")
        print(f"   Length: {len(prompt)} chars")
        print(f"\n📄 Preview:")
        print("=" * 60)
        print(prompt[:500] + "...")
        print("=" * 60)

    except Exception as e:
        print(f"❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # 测试 2: 完整两步式工作流
    print(f"\n{'='*60}")
    print("🎯 Test 2: Full Two-Step Workflow")
    print(f"{'='*60}")

    try:
        generator = ThematicCardGenerator(use_detailed_prompt=True)
        output_path = generator.generate_card(
            cards_data,
            style="kawaii_cute",
            theme="cooking",
            date="2026-04-01"
        )

        file_size = output_path.stat().st_size / 1024
        print(f"\n✅ Card generated successfully!")
        print(f"   Path: {output_path}")
        print(f"   Size: {file_size:.1f} KB")

    except Exception as e:
        print(f"❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # 测试 3: 对比旧工作流（不使用详细 prompt）
    print(f"\n{'='*60}")
    print("🎯 Test 3: Old Workflow (Template Prompt)")
    print(f"{'='*60}")

    try:
        generator_old = ThematicCardGenerator(use_detailed_prompt=False)
        output_path_old = generator_old.generate_card(
            cards_data,
            style="kawaii_cute",
            theme="cooking",
            date="2026-04-01"
        )

        file_size_old = output_path_old.stat().st_size / 1024
        print(f"\n✅ Card generated successfully!")
        print(f"   Path: {output_path_old}")
        print(f"   Size: {file_size_old:.1f} KB")

    except Exception as e:
        print(f"❌ Failed: {e}")

    print(f"\n{'='*60}")
    print("✅ All tests completed!")
    print(f"{'='*60}")


if __name__ == "__main__":
    test_two_step_workflow()
