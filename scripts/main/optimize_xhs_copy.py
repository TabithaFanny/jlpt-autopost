#!/usr/bin/env python3
"""
使用 xiaohongshu-skills 指南优化文案
"""

import json
from pathlib import Path


def optimize_copy_with_xhs_skills(theme_name: str, words: list[dict]) -> dict:
    """
    根据 xiaohongshu-skills 指南优化文案

    应用的技巧：
    1. title-writing: 数字+承诺框架，20字以内，力量词
    2. copywriting-skills: Hook开场，对话式语气，清晰结构，emoji
    3. seeding-copywriting: 真实性，具体细节，情感连接
    """

    # 主题配置
    theme_configs = {
        "料理の動詞": {
            "category": "料理",
            "hook": "姐妹们！学日语的时候最头疼的就是动词变形了吧？",
            "context": "今天给大家整理了6个超实用的料理动词，都是日常生活中高频使用的～",
            "value": "掌握这些动词，你就能看懂日剧里的料理节目，还能和日本朋友聊做饭啦！",
            "emotion": "我当时学这些词的时候，每次做饭都会默念一遍，现在已经完全记住了💪",
            "cta": "关注我，每天学习实用日语～一起加油吧！🌸"
        },
        "運動の動詞": {
            "category": "运动",
            "hook": "想用日语聊运动健身？这6个动词必须掌握！",
            "context": "无论是看日本体育节目，还是和日本朋友约运动，这些词都超级实用～",
            "value": "从游泳到跑步，从踢球到跳跃，这些基础动词让你的日语表达更地道！",
            "emotion": "我在日本健身房的时候，就是靠这些词和教练交流的，真的太实用了！",
            "cta": "收藏起来慢慢学～有问题评论区见！💪"
        },
        "学習の動詞": {
            "category": "学习",
            "hook": "学日语必备！这6个学习动词你都会了吗？",
            "context": "从理解到记忆，从阅读到写作，这些都是JLPT考试的高频词汇～",
            "value": "掌握这些动词，你的日语学习效率能提升一大截！",
            "emotion": "我备考N2的时候，这些词几乎每天都要用到，现在闭着眼睛都能说出来😂",
            "cta": "点赞收藏，下次容易找～关注@HelloWords 每天进步一点点！✨"
        }
    }

    config = theme_configs.get(theme_name, theme_configs["料理の動詞"])

    # 构建单词列表（带emoji和详细说明）
    words_content = []
    emojis = ["✅", "💡", "⭐", "🌟", "✨", "🎯"]

    for i, w in enumerate(words):
        emoji = emojis[i % len(emojis)]
        # 添加具体细节：罗马音、中文、例句
        word_line = f"{emoji} {w['word']}（{w['kana']}）- {w['chinese']}"
        if 'example' in w and w['example']:
            word_line += f"\n   例：{w['example']}"
        words_content.append(word_line)

    words_text = "\n\n".join(words_content)

    # 应用 title-writing 框架：数字+承诺+力量词
    # 保持在20字以内，使用"必看"、"必备"等力量词
    title_templates = {
        "料理の動詞": "📚 6个料理动词｜日语学习必备✨",
        "運動の動詞": "💪 6个运动动词｜JLPT高频词汇",
        "学習の動詞": "✏️ 6个学习动词｜备考必看干货"
    }

    title = title_templates.get(theme_name, f"📚 6个{config['category']}动词｜JLPT必考")

    # 应用 copywriting-skills 结构：
    # Hook → Context → Value → Words → Emotion → CTA
    body = f"""{config['hook']}

{config['context']}

{words_text}

💡 {config['value']}

{config['emotion']}

{config['cta']}"""

    # 应用 seeding-copywriting 的标签策略
    # 混合通用标签和具体标签，增加曝光
    hashtags = [
        "#JLPT", "#日语学习", "#日本語", "#日语单词",
        f"#{config['category']}动词", "#学日语", "#日语入门",
        "#日语考试", "#日本留学", "#日语打卡", "#每日一词",
        "#语言学习", "#自学日语", "#日语笔记", "#HelloWords",
        "#学习打卡", "#日语小白", "#日语干货", "#日语教学",
        f"#{config['category']}"
    ]

    return {
        "title": title,
        "body": body,
        "hashtags": hashtags,
        "optimization_notes": {
            "title_framework": "数字+承诺（title-writing）",
            "body_structure": "Hook→Context→Value→Emotion→CTA（copywriting-skills）",
            "authenticity": "添加个人经验和情感连接（seeding-copywriting）",
            "engagement": "使用emoji、对话式语气、具体细节"
        }
    }


def main():
    """优化所有主题的文案"""
    print("\n" + "="*60)
    print("使用 xiaohongshu-skills 优化文案")
    print("="*60)

    base_dir = Path("output/04.01")
    themes = ["料理の動詞（单词）", "運動の動詞（单词）", "学習の動詞（单词）"]

    for theme_dir_name in themes:
        theme_dir = base_dir / theme_dir_name

        if not theme_dir.exists():
            print(f"\n[WARN] {theme_dir} not found, skipping")
            continue

        print(f"\n{'='*60}")
        print(f"优化主题：{theme_dir_name}")
        print(f"{'='*60}")

        # 读取单词数据
        words_file = theme_dir / "words.json"
        with open(words_file, "r", encoding="utf-8") as f:
            words = json.load(f)

        # 提取主题名称（去掉"（单词）"）
        theme_name = theme_dir_name.replace("（单词）", "")

        # 优化文案
        optimized_copy = optimize_copy_with_xhs_skills(theme_name, words)

        # 保存优化后的文案
        copy_file = theme_dir / "copy_optimized.json"
        with open(copy_file, "w", encoding="utf-8") as f:
            json.dump(optimized_copy, f, ensure_ascii=False, indent=2)

        print(f"\n[OK] 优化完成: {copy_file}")
        print(f"\n标题: {optimized_copy['title']}")
        print(f"正文预览: {optimized_copy['body'][:150]}...")
        print(f"标签数: {len(optimized_copy['hashtags'])}")
        print(f"\n优化技巧:")
        for key, value in optimized_copy['optimization_notes'].items():
            print(f"  - {key}: {value}")

    print("\n" + "="*60)
    print("✅ 所有文案优化完成")
    print("="*60)
    print("\n应用的 xiaohongshu-skills 技巧:")
    print("  1. title-writing: 数字+承诺框架，20字以内")
    print("  2. copywriting-skills: Hook开场，对话式语气，清晰结构")
    print("  3. seeding-copywriting: 真实性，个人经验，情感连接")


if __name__ == "__main__":
    main()
