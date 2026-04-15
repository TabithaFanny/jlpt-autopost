#!/usr/bin/env python3
"""
按主题生成完整内容（图片 + 文案）
文件结构：output/4.01/{主题（单词）}/
"""

import sys
import os
import json
import random
from pathlib import Path
from datetime import datetime

# 获取项目根目录（jlpt-autopost）
_project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.insert(0, os.path.join(_project_root, "src"))

from image_generator_service import NanoBananaImageGenerator

# ============ API Keys ============
NANOBANANA_API_KEY = "x-B6HlLahuyAXAZWKnxQdPbaNVBRcfRpvF7E9ldeHkB8lhokEO"

# ============ Prompt 模板（4种风格）============
PROMPT_TEMPLATES = {
    "flat_minimal": """Create a complete Japanese vocabulary learning card in portrait format (1080x1350px).

Theme: {theme_cn} ({theme_en})

Layout:
- Clean white or light pastel background
- Simple geometric border
- Title at top: "{theme_cn}"
- 6 vocabulary items in 2x3 grid
- Each item: Japanese word, romaji, English, flat icon illustration
- Bottom: "@hellowords.japanese"

Vocabulary items:
{vocab_list}

Style:
- Flat design with simple geometric shapes
- 3-4 colors maximum per illustration
- Modern Japanese minimalism
- Clean typography
- Uncluttered, breathing room

Colors: soft pastels, clean and modern""",

    "anime_line_art": """Create a complete Japanese vocabulary learning card in portrait format (1080x1350px).

Theme: {theme_cn}

Layout:
- Light blue gradient background
- 6 vocabulary items in vertical list (3 items per column, 2 columns)
- Each item contains: Japanese word (large), romaji, English translation, illustration on right
- Bottom: brand name "HelloWords Japanese"

Vocabulary items:
{vocab_list}

Style:
- Japanese manga/anime line art style
- Black and white illustrations with simple shading
- Clean, modern, minimalist
- Clear action poses
- Professional educational design

Colors: light blue background, black line art, minimal gray shading""",

    "hand_drawn_warm": """Create a complete Japanese vocabulary learning card in portrait format (1080x1350px).

Theme: {theme_cn} ({theme_en})

Layout:
- Decorative border with leaves, stars, and related icons
- Title banner at top: "{theme_cn} ({theme_en})"
- 6 vocabulary items in 2x3 grid layout
- Each item contains: number, Japanese word, romaji, English translation, and illustration
- Bottom: account name "@hellowords.japanese"

Vocabulary items:
{vocab_list}

Style:
- Warm hand-drawn illustrations with soft colors
- Cream/beige background
- Cozy, inviting Japanese aesthetic
- Educational and friendly
- Similar to Japanese textbook illustrations

Colors: warm beige, soft brown, gentle green, light orange""",

    "kawaii_cute": """A kawaii Japanese vocabulary learning card design in portrait format 1080x1350px with soft pastel colors. Light cream background with subtle polka dot pattern and floating decorative elements like tiny stars and hearts in pink, mint and lavender. Title section at top: large rounded pink text "{theme_cn}" with English subtitle "{theme_en}" below, decorative icons flanking. A cute decorative border runs beneath the title. Below, a 2x3 grid of vocabulary cards with rounded corners, each card featuring a soft pastel color scheme (pink, mint, lavender, peach, light blue, pale yellow). {vocab_cards_detailed}. Bottom section: "@hellowords.japanese" in cute rounded font with small heart decorations. Overall aesthetic: adorable, educational, Instagram-worthy, Japanese kawaii culture, soft lighting, cheerful and motivating."""
}

# ============ 主题配置 ============
THEMES = {
    "cooking": {
        "cn": "料理の動詞",
        "en": "Cooking Verbs",
        "category": "cooking"
    },
    "sports": {
        "cn": "運動の動詞",
        "en": "Sports Verbs",
        "category": "sports"
    },
    "study": {
        "cn": "学習の動詞",
        "en": "Study Verbs",
        "category": "study"
    },
    "daily_life": {
        "cn": "日常の動詞",
        "en": "Daily Life Verbs",
        "category": "daily_life"
    },
    "marine": {
        "cn": "海の生物",
        "en": "Marine Creatures",
        "category": "marine"
    },
    "convenience_store": {
        "cn": "コンビニ商品",
        "en": "Convenience Store",
        "category": "convenience_store"
    }
}


def load_vocabulary(theme_key: str, count: int = 6) -> list[dict]:
    """从数据库加载指定主题的单词"""
    with open("data/test_vocabulary.json", "r", encoding="utf-8") as f:
        db = json.load(f)

    theme_config = THEMES[theme_key]
    category = theme_config["category"]

    # 筛选该主题的单词
    words = [w for w in db['vocabulary'] if w['category'] == category]

    if len(words) < count:
        print(f"[WARN] Only {len(words)} words available for {theme_key}, need {count}")
        return words

    # 随机选择
    selected = random.sample(words, count)
    return selected


def format_vocab_list(words: list[dict]) -> str:
    """格式化单词列表（用于 prompt）"""
    lines = []
    for i, w in enumerate(words, 1):
        lines.append(f"{i}. {w['word']} ({w['kana']}) - {w['english']}")
    return "\n".join(lines)


def format_vocab_cards_detailed(words: list[dict]) -> str:
    """格式化详细的单词卡片描述（用于 kawaii 风格）"""
    descriptions = []
    for i, w in enumerate(words, 1):
        desc = f"Card {i}: \"{w['word']}\" with romaji \"{w['kana']}\" and English \"{w['english']}\" featuring a cute illustration"
        descriptions.append(desc)
    return ". ".join(descriptions)


def generate_image(theme_key: str, style: str, words: list[dict], output_dir: Path) -> Path:
    """生成主题卡片图片"""
    theme_config = THEMES[theme_key]

    # 构建 prompt
    template = PROMPT_TEMPLATES[style]

    if style == "kawaii_cute":
        prompt = template.format(
            theme_cn=theme_config["cn"],
            theme_en=theme_config["en"],
            vocab_cards_detailed=format_vocab_cards_detailed(words)
        )
    else:
        prompt = template.format(
            theme_cn=theme_config["cn"],
            theme_en=theme_config["en"],
            vocab_list=format_vocab_list(words)
        )

    print(f"\n[INFO] Generating image with {style} style...")
    print(f"[INFO] Prompt length: {len(prompt)} chars")

    # 保存 prompt
    prompt_file = output_dir / f"prompt_{style}.txt"
    with open(prompt_file, "w", encoding="utf-8") as f:
        f.write(prompt)
    print(f"[OK] Prompt saved: {prompt_file}")

    # 生成图片
    generator = NanoBananaImageGenerator(api_key=NANOBANANA_API_KEY)
    image = generator.generate_image(prompt, aspect_ratio="4:5")

    # 保存图片
    image_file = output_dir / f"card_{style}.png"
    image.save(image_file, "PNG")
    print(f"[OK] Image saved: {image_file}")

    return image_file


def generate_xhs_copy_with_skill(theme_key: str, words: list[dict], output_dir: Path) -> Path:
    """使用 xiaohongshu-skills 生成文案"""
    theme_config = THEMES[theme_key]

    # 构建单词列表
    words_text = "\n".join([
        f"- {w['word']}（{w['kana']}）- {w['chinese']}"
        for w in words
    ])

    # 这里应该调用 xiaohongshu-skills，但由于我无法直接调用 skill
    # 我先生成一个基础版本的文案
    copy_data = {
        "title": f"📚 {len(words)}个{theme_config['en']}｜JLPT必考✨",
        "body": f"姐妹们！今天给大家整理了{len(words)}个超实用的日语动词～\n\n{words_text}\n\n💡 这些都是JLPT核心词汇，掌握它们就能应对日常对话啦！\n\n每天坚持学习10分钟，3个月后你会感谢现在努力的自己💪\n\n关注 @HelloWords 每天学习新单词～\n一起加油吧！🌸",
        "hashtags": [
            "#JLPT", "#日语学习", "#日本語", "#日语单词",
            f"#{theme_config['en']}", "#学日语", "#日语入门",
            "#日语考试", "#日本留学", "#日语打卡", "#每日一词",
            "#语言学习", "#自学日语", "#日语笔记", "#HelloWords",
            "#学习打卡", "#日语小白", "#日语干货"
        ],
        "note": "⚠️ 此文案需要使用 xiaohongshu-skills 或 hi-yu/xhs 优化"
    }

    # 保存文案
    copy_file = output_dir / "copy.json"
    with open(copy_file, "w", encoding="utf-8") as f:
        json.dump(copy_data, f, ensure_ascii=False, indent=2)

    print(f"[OK] Copy saved: {copy_file}")
    print(f"[WARN] 请使用 xiaohongshu-skills 或 hi-yu/xhs 优化文案")

    return copy_file


def generate_theme_content(theme_key: str, style: str = "kawaii_cute"):
    """生成指定主题的完整内容"""
    print("\n" + "="*60)
    print(f"生成主题内容：{THEMES[theme_key]['cn']}")
    print("="*60)

    # 创建输出目录
    date_str = datetime.now().strftime("%m.%d")
    theme_name = f"{THEMES[theme_key]['cn']}（单词）"
    output_dir = Path(f"output/{date_str}/{theme_name}")
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n[INFO] Output directory: {output_dir}")

    # 1. 加载单词
    words = load_vocabulary(theme_key, count=6)
    print(f"\n[INFO] Loaded {len(words)} words:")
    for w in words:
        print(f"  - {w['word']} ({w['kana']}) - {w['chinese']}")

    # 保存单词数据
    words_file = output_dir / "words.json"
    with open(words_file, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] Words saved: {words_file}")

    # 2. 生成图片
    image_file = generate_image(theme_key, style, words, output_dir)

    # 3. 生成文案
    copy_file = generate_xhs_copy_with_skill(theme_key, words, output_dir)

    # 总结
    print("\n" + "="*60)
    print(f"✅ {theme_name} 生成完成")
    print("="*60)
    print(f"\n生成的文件：")
    print(f"  📁 {output_dir}/")
    print(f"    ├── words.json")
    print(f"    ├── prompt_{style}.txt")
    print(f"    ├── card_{style}.png")
    print(f"    └── copy.json")

    return output_dir


def main():
    """主函数"""
    print("\n" + "="*60)
    print("JLPT 主题内容生成器")
    print("="*60)

    # 生成所有主题
    themes_to_generate = ["convenience_store"]
    style = "kawaii_cute"  # 默认使用 kawaii 风格

    for theme_key in themes_to_generate:
        try:
            generate_theme_content(theme_key, style)
        except Exception as e:
            print(f"\n[ERROR] Failed to generate {theme_key}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*60)
    print("✅ 所有主题生成完成")
    print("="*60)


if __name__ == "__main__":
    main()
