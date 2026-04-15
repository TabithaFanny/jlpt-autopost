#!/usr/bin/env python3
"""
测试 Logo 叠加功能
"""

import sys
import os
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from step3_content_optimization import ContentOptimizer
from PIL import Image, ImageDraw


def create_sample_logo():
    """创建一个示例 Logo（如果不存在）"""
    logo_path = Path("assets/logo.png")

    if logo_path.exists():
        print(f"[INFO] Logo already exists: {logo_path}")
        return logo_path

    # 创建一个简单的圆形 Logo（带透明背景）
    size = 200
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 绘制圆形
    draw.ellipse([10, 10, size-10, size-10], fill=(74, 144, 226, 255), outline=(255, 255, 255, 255), width=5)

    # 添加文字 "JLPT"
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 60)
    except:
        font = ImageFont.load_default()

    text = "JLPT"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    text_x = (size - text_w) // 2
    text_y = (size - text_h) // 2

    draw.text((text_x, text_y), text, fill=(255, 255, 255, 255), font=font)

    img.save(logo_path, "PNG")
    print(f"[OK] Created sample logo: {logo_path}")
    return logo_path


def create_sample_card():
    """创建一个示例卡片用于测试"""
    card_path = Path("output/test_card.png")
    card_path.parent.mkdir(parents=True, exist_ok=True)

    # 创建 1080x1350 的渐变背景卡片
    width, height = 1080, 1350
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)

    # 渐变背景
    for y in range(height):
        ratio = y / height
        r = int(232 + (180 - 232) * ratio)
        g = int(244 + (200 - 244) * ratio)
        b = int(253 + (220 - 253) * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # 添加一些示例文字
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 80)
    except:
        font = ImageFont.load_default()

    text = "Sample JLPT Card"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_x = (width - text_w) // 2
    draw.text((text_x, 600), text, fill=(50, 50, 50), font=font)

    img.save(card_path, "PNG")
    print(f"[OK] Created sample card: {card_path}")
    return card_path


def test_all_positions():
    """测试所有位置的 Logo 叠加"""
    print("\n" + "="*60)
    print("测试 Logo 叠加功能")
    print("="*60 + "\n")

    # 1. 创建示例 Logo 和卡片
    logo_path = create_sample_logo()
    card_path = create_sample_card()

    # 2. 创建优化器
    optimizer = ContentOptimizer()

    # 3. 测试所有位置
    positions = ["top-left", "top-right", "bottom-left", "bottom-right"]

    for pos in positions:
        print(f"\n[TEST] Testing position: {pos}")
        output_path = Path(f"output/optimized/test_card_{pos}.png")

        optimizer.overlay_logo(
            card_path=card_path,
            output_path=output_path,
            position=pos,
            logo_size=(120, 120),
            opacity=0.9,
            margin=30
        )

        print(f"  ✓ Generated: {output_path}")

    # 4. 测试不同透明度
    print(f"\n[TEST] Testing different opacities")
    for opacity in [0.3, 0.6, 0.9]:
        output_path = Path(f"output/optimized/test_card_opacity_{int(opacity*10)}.png")

        optimizer.overlay_logo(
            card_path=card_path,
            output_path=output_path,
            position="bottom-right",
            logo_size=(120, 120),
            opacity=opacity,
            margin=30
        )

        print(f"  ✓ Opacity {opacity}: {output_path}")

    # 5. 测试不同尺寸
    print(f"\n[TEST] Testing different sizes")
    for size in [80, 120, 160]:
        output_path = Path(f"output/optimized/test_card_size_{size}.png")

        optimizer.overlay_logo(
            card_path=card_path,
            output_path=output_path,
            position="bottom-right",
            logo_size=(size, size),
            opacity=0.9,
            margin=30
        )

        print(f"  ✓ Size {size}x{size}: {output_path}")

    print("\n" + "="*60)
    print("✅ 所有测试完成！")
    print("="*60)
    print(f"\n生成的测试图片位于: output/optimized/")
    print(f"示例 Logo 位于: {logo_path}")


if __name__ == "__main__":
    test_all_positions()
