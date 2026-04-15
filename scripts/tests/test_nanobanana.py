#!/usr/bin/env python3
"""
测试 NanoBanana 图片生成（完整两步式工作流）
"""

import sys
import os
from pathlib import Path

# 设置环境变量
os.environ["ANTHROPIC_API_KEY"] = "sk-cp-TFbxFMWieKaaCmPYBK3TJF3RMKVCu8JlEz6dynRhKxYMJHSgl-rGGjvoGA0gwLLioOfGYOMO7NqIZP8IScQNC-lR8OAgixjDlEiD0AjXrL7bEVYRoq-u1WY"
os.environ["ANTHROPIC_BASE_URL"] = "https://api.minimaxi.com/anthropic"
os.environ["NANOBANANA_API_KEY"] = "x-B6HlLahuyAXAZWKnxQdPbaNVBRcfRpvF7E9ldeHkB8lhokEO"

sys.path.insert(0, str(Path(__file__).parent / "src"))

from step2_card_generation import ThematicCardGenerator

def main():
    print("=" * 60)
    print("🧪 测试 NanoBanana 图片生成（两步式工作流）")
    print("=" * 60)

    # 测试数据：6 个料理动词
    test_cards = [
        {"word": "切る", "kana": "きる", "english": "cut", "chinese": "切"},
        {"word": "煮る", "kana": "にる", "english": "boil", "chinese": "煮"},
        {"word": "焼く", "kana": "やく", "english": "grill", "chinese": "烤"},
        {"word": "混ぜる", "kana": "まぜる", "english": "mix", "chinese": "混合"},
        {"word": "洗う", "kana": "あらう", "english": "wash", "chinese": "洗"},
        {"word": "盛る", "kana": "もる", "english": "serve", "chinese": "盛"},
    ]

    print(f"\n📝 测试单词: {', '.join([c['word'] for c in test_cards])}")
    print(f"🎨 风格: kawaii_cute")
    print(f"🏷️  主题: cooking")

    try:
        # 创建生成器（默认使用 nanobanana）
        print("\n[1/3] 初始化生成器...")
        generator = ThematicCardGenerator(
            service="nanobanana",
            use_detailed_prompt=True
        )
        print("✅ 生成器初始化成功")

        # 生成卡片
        print("\n[2/3] 开始生成卡片...")
        print("  - Step 2a: Claude 生成详细 prompt")
        print("  - Step 2b: NanoBanana 生成图片")

        output_path = generator.generate_card(
            test_cards,
            style="kawaii_cute",
            theme="cooking",
            date="2026-04-01"
        )

        # 检查结果
        print("\n[3/3] 检查生成结果...")
        if output_path.exists():
            file_size = output_path.stat().st_size / 1024
            print(f"✅ 图片生成成功！")
            print(f"   📁 路径: {output_path}")
            print(f"   📊 大小: {file_size:.1f} KB")

            # 尝试读取图片信息
            try:
                from PIL import Image
                img = Image.open(output_path)
                print(f"   🖼️  尺寸: {img.size[0]}x{img.size[1]}")
                print(f"   🎨 格式: {img.format}")
            except Exception as e:
                print(f"   ⚠️  无法读取图片信息: {e}")
        else:
            print(f"❌ 图片文件不存在: {output_path}")

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1

    print("\n" + "=" * 60)
    print("✅ 测试完成！")
    print("=" * 60)
    return 0

if __name__ == "__main__":
    sys.exit(main())
