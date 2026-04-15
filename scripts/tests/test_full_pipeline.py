#!/usr/bin/env python3
"""
完整流程测试：Step 1 → Step 2 → Step 2.5 (Recheck) → Step 3
"""

import sys
import os
import json
import random
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from step2_card_generation import ThematicCardGenerator
from step3_content_optimization import ContentOptimizer


def test_full_pipeline():
    """完整流程测试"""
    print("\n" + "="*60)
    print("JLPT 自动化发布系统 - 完整流程测试")
    print("="*60 + "\n")

    # ============ Step 1: 数据处理 ============
    print("[Step 1] 数据处理 - 从测试数据库提取单词")
    print("-" * 60)

    # 加载测试数据库
    with open("data/test_vocabulary.json", "r", encoding="utf-8") as f:
        db = json.load(f)

    # 提取烹饪主题的单词
    cooking_words = [w for w in db['vocabulary'] if w['category'] == 'cooking']

    # 随机选择 6 个
    selected_words = random.sample(cooking_words, 6)

    print(f"\n[OK] 提取单词:")
    print(f"  分类: cooking")
    print(f"  单词数: {len(selected_words)}")
    print(f"  单词列表:")
    for w in selected_words:
        print(f"    - {w['word']} ({w['kana']}) - {w['chinese']}")

    # 转换为 cards_data 格式
    cards_data = selected_words

    # ============ Step 2: 卡片生成 ============
    print(f"\n[Step 2] 卡片生成 - 使用 NanoBanana API")
    print("-" * 60)

    card_generator = ThematicCardGenerator(
        service="nanobanana",
        use_detailed_prompt=False  # 使用简单模板
    )

    image_path = card_generator.generate_card(
        cards_data=cards_data,
        style="kawaii_cute",
        theme="cooking"
    )

    print(f"\n[OK] 生成卡片: {image_path}")

    # ============ Step 2.5: 质量检查 (Recheck) ============
    print(f"\n[Step 2.5] 质量检查 (Recheck)")
    print("-" * 60)

    # 简化版 Recheck
    recheck_result = simple_recheck(image_path, cards_data)

    if not recheck_result['passed']:
        print(f"[ERROR] 质量检查失败:")
        for issue in recheck_result['issues']:
            print(f"  - {issue}")
        print(f"\n[INFO] 需要重新生成")
        return False

    print(f"[OK] 质量检查通过")
    for check in recheck_result['checks']:
        print(f"  ✓ {check}")

    # ============ Step 3: 内容优化 ============
    print(f"\n[Step 3] 内容优化 - Logo 叠加")
    print("-" * 60)

    optimizer = ContentOptimizer(
        logo_path="assets/logo.png",
        output_dir="output/optimized"
    )

    optimized_path = optimizer.overlay_logo(
        card_path=image_path,
        position="bottom-right",
        logo_size=(100, 100),
        opacity=0.9,
        margin=30
    )

    print(f"\n[OK] 优化完成: {optimized_path}")

    # ============ 总结 ============
    print("\n" + "="*60)
    print("✅ 完整流程测试成功！")
    print("="*60)
    print(f"\n生成的文件:")
    print(f"  1. 原始卡片: {image_path}")
    print(f"  2. 优化卡片: {optimized_path}")

    return True


def simple_recheck(image_path: Path, cards_data: list[dict]) -> dict:
    """
    简化版质量检查

    检查项：
    1. 文件存在
    2. 文件大小合理（> 100KB）
    3. 图片尺寸正确（1080x1350）
    4. 单词数量正确（6-9个）
    """
    from PIL import Image

    issues = []
    checks = []

    # 1. 检查文件存在
    if not Path(image_path).exists():
        issues.append("图片文件不存在")
    else:
        checks.append("文件存在")

    # 2. 检查文件大小
    file_size = Path(image_path).stat().st_size
    if file_size < 100 * 1024:  # 小于 100KB
        issues.append(f"文件过小: {file_size / 1024:.1f}KB")
    else:
        checks.append(f"文件大小正常: {file_size / 1024:.1f}KB")

    # 3. 检查图片尺寸
    try:
        img = Image.open(image_path)
        width, height = img.size
        if width != 1080 or height != 1350:
            issues.append(f"尺寸错误: {width}x{height} (期望 1080x1350)")
        else:
            checks.append(f"尺寸正确: {width}x{height}")
    except Exception as e:
        issues.append(f"无法读取图片: {e}")

    # 4. 检查单词数量
    word_count = len(cards_data)
    if word_count < 6 or word_count > 9:
        issues.append(f"单词数量异常: {word_count} (期望 6-9)")
    else:
        checks.append(f"单词数量正确: {word_count}")

    # 5. 检查是否有重复单词
    words = [w['word'] for w in cards_data]
    if len(words) != len(set(words)):
        duplicates = [w for w in words if words.count(w) > 1]
        issues.append(f"发现重复单词: {', '.join(set(duplicates))}")
    else:
        checks.append("无重复单词")

    return {
        'passed': len(issues) == 0,
        'issues': issues,
        'checks': checks
    }


if __name__ == "__main__":
    # 设置 API key
    os.environ["NANOBANANA_API_KEY"] = "x-B6HlLahuyAXAZWKnxQdPbaNVBRcfRpvF7E9ldeHkB8lhokEO"

    test_full_pipeline()
