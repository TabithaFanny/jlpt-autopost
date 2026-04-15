#!/usr/bin/env python3
"""
测试 Logo 叠加在真实生成的卡片上
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from step3_content_optimization import ContentOptimizer


def test_logo_on_real_cards():
    """在真实生成的卡片上测试 Logo 叠加"""
    print("\n" + "="*60)
    print("Logo 叠加集成测试（真实卡片）")
    print("="*60 + "\n")

    # 1. 查找生成的卡片
    cards_dir = Path("output/thematic_cards")
    card_files = sorted(cards_dir.glob("thematic_*.png"))

    if not card_files:
        print("[ERROR] No cards found in output/thematic_cards/")
        return

    print(f"[INFO] Found {len(card_files)} cards:")
    for card in card_files:
        print(f"  - {card.name}")

    # 2. 创建优化器
    optimizer = ContentOptimizer(
        logo_path="assets/logo.png",
        output_dir="output/optimized"
    )

    # 3. 测试不同位置（使用第一张卡片）
    test_card = card_files[0]
    print(f"\n[TEST 1] Testing different positions on: {test_card.name}")

    positions = ["top-left", "top-right", "bottom-left", "bottom-right"]
    for pos in positions:
        output_path = Path(f"output/optimized/{test_card.stem}_logo_{pos}.png")
        optimizer.overlay_logo(
            card_path=test_card,
            output_path=output_path,
            position=pos,
            logo_size=(100, 100),
            opacity=0.9,
            margin=30
        )
        print(f"  ✓ {pos}: {output_path.name}")

    # 4. 测试不同透明度（使用第二张卡片，右下角）
    if len(card_files) > 1:
        test_card = card_files[1]
        print(f"\n[TEST 2] Testing different opacities on: {test_card.name}")

        for opacity in [0.3, 0.6, 0.9]:
            output_path = Path(f"output/optimized/{test_card.stem}_logo_opacity_{int(opacity*10)}.png")
            optimizer.overlay_logo(
                card_path=test_card,
                output_path=output_path,
                position="bottom-right",
                logo_size=(100, 100),
                opacity=opacity,
                margin=30
            )
            print(f"  ✓ Opacity {opacity}: {output_path.name}")

    # 5. 批量处理所有卡片（默认配置：右下角，90% 不透明度）
    print(f"\n[TEST 3] Batch processing all cards with default settings")

    for card in card_files:
        output_path = Path(f"output/optimized/{card.stem}_with_logo.png")
        optimizer.overlay_logo(
            card_path=card,
            output_path=output_path,
            position="bottom-right",
            logo_size=(100, 100),
            opacity=0.9,
            margin=30
        )
        print(f"  ✓ {card.name} → {output_path.name}")

    print("\n" + "="*60)
    print("✅ Logo 叠加集成测试完成！")
    print("="*60)
    print(f"\n生成的文件位于: output/optimized/")
    print(f"共生成: {len(positions) + 3 + len(card_files)} 张图片")


if __name__ == "__main__":
    test_logo_on_real_cards()
