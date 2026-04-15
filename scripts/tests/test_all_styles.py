#!/usr/bin/env python3
"""
测试所有 4 种风格的主题卡片生成
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from step1_data_processing import VocabLoader
from step2_card_generation import ThematicCardGenerator, STYLE_TEMPLATES


def main():
    print("=" * 60)
    print("🎨 Testing All 4 Styles")
    print("=" * 60)

    # 检查 API key
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\n❌ ANTHROPIC_API_KEY not set")
        print("   Set it with: export ANTHROPIC_API_KEY='your-key'")
        return

    # 加载词库
    print("\n📚 Loading vocabulary...")
    try:
        loader = VocabLoader()
        vocab = loader.load_vocab()
        words = loader.sample_words(vocab, n=6)
        print(f"✅ Loaded {len(words)} words")
    except Exception as e:
        print(f"❌ Failed to load vocabulary: {e}")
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

    print(f"\n📝 Words: {', '.join([c['word'] for c in cards_data])}")

    # 初始化生成器
    generator = ThematicCardGenerator()

    # 测试所有风格
    results = {}
    for style_key, style_config in STYLE_TEMPLATES.items():
        print(f"\n{'='*60}")
        print(f"🎨 Testing Style: {style_config['name']}")
        print(f"{'='*60}")

        try:
            output_path = generator.generate_card(
                cards_data,
                style=style_key,
                theme="general",
                date="2026-04-01"
            )

            file_size = output_path.stat().st_size / 1024
            results[style_key] = {
                "status": "success",
                "path": output_path,
                "size_kb": file_size
            }

            print(f"✅ Success!")
            print(f"   Path: {output_path}")
            print(f"   Size: {file_size:.1f} KB")

        except Exception as e:
            results[style_key] = {
                "status": "failed",
                "error": str(e)
            }
            print(f"❌ Failed: {e}")

    # 总结
    print(f"\n{'='*60}")
    print("📊 Summary")
    print(f"{'='*60}")

    success_count = sum(1 for r in results.values() if r["status"] == "success")
    total_count = len(results)

    print(f"\n✅ Success: {success_count}/{total_count}")

    for style_key, result in results.items():
        style_name = STYLE_TEMPLATES[style_key]["name"]
        if result["status"] == "success":
            print(f"   ✅ {style_name}: {result['size_kb']:.1f} KB")
        else:
            print(f"   ❌ {style_name}: {result['error'][:50]}...")

    print(f"\n{'='*60}")
    print("✅ All tests completed!")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
