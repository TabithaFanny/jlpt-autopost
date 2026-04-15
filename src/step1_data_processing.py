"""
US-002: 词库加载与去重抽样
US-003: AI 生成闪卡 JSON（含 visual_prompt_en）
"""

import json
import os
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from anthropic import Anthropic
from anthropic.types import TextBlock


# Theme keywords for auto-detection (shared with converter)
THEME_KEYWORDS = {
    "color": ["red", "blue", "green", "yellow", "white", "black", "orange", "purple", "pink", "brown", "color"],
    "food": ["food", "rice", "bread", "meat", "fish", "vegetable", "fruit", "eat", "drink", "cook", "meal", "restaurant", "kitchen", "dish", "taste", "delicious", "hungry"],
    "travel": ["travel", "trip", "hotel", "airport", "station", "train", "bus", "taxi", "map", "ticket", "passport", "reserve", "departure", "arrival"],
    "study": ["study", "learn", "school", "university", "class", "teacher", "student", "exam", "homework", "textbook", "book", "read", "write", "listen", "grammar", "vocabulary", "lesson"],
    "work": ["work", "job", "office", "company", "business", "meeting", "project", "deadline", "report", "document", "employee", "boss", "salary", "career"],
    "health": ["hospital", "doctor", "medicine", "health", "sick", "illness", "cold", "fever", "symptom", "treatment", "patient", "body"],
    "nature": ["mountain", "river", "sea", "ocean", "lake", "forest", "tree", "flower", "animal", "bird", "weather", "rain", "snow", "wind", "sun", "moon", "star", "season"],
    "emotion": ["happy", "sad", "angry", "fear", "surprise", "love", "like", "hate", "smile", "laugh", "cry", "hope", "joy"],
    "social": ["family", "friend", "father", "mother", "brother", "sister", "son", "daughter", "husband", "wife", "people", "party", "wedding"],
    "time": ["year", "month", "week", "day", "hour", "minute", "today", "tomorrow", "yesterday", "morning", "afternoon", "evening", "night", "season"],
    "location": ["house", "home", "room", "door", "window", "floor", "wall", "street", "city", "town", "village", "country", "region", "left", "right", "front", "back"],
    "movement": ["walk", "run", "jump", "sit", "stand", "lie", "fall", "come", "go", "leave", "enter", "exit", "move", "stop", "turn", "carry"],
    "abstract": ["idea", "concept", "principle", "theory", "method", "system", "rule", "law", "policy", "reason", "cause", "effect", "quality", "truth"],
    "society": ["society", "nation", "government", "politics", "law", "election", "citizen", "public", "organization"],
    "culture": ["art", "culture", "history", "tradition", "religion", "temple", "festival", "music", "movie", "novel"],
    "science": ["science", "technology", "research", "experiment", "theory", "computer", "internet", "data", "analysis"],
    "event": ["event", "incident", "accident", "disaster", "earthquake", "fire", "war", "problem"],
    "money": ["money", "yen", "dollar", "price", "cost", "pay", "receive", "bank", "rich", "poor", "cheap", "expensive"],
    "shopping": ["shop", "store", "buy", "sell", "price", "discount", "pay", "cash", "market", "product", "clothing"],
}


# ============ US-002: 词库加载 ============
class VocabLoader:
    """词库加载器"""

    def __init__(self, vocab_path: str = "data/jlpt_vocab_db.json", history_path: str = "data/publish_history.json"):
        self.vocab_path = Path(vocab_path)
        self.history_path = Path(history_path)

    def load_vocab(self) -> list[dict]:
        """加载词库"""
        if not self.vocab_path.exists():
            raise FileNotFoundError(f"Vocab file not found: {self.vocab_path}")

        with open(self.vocab_path, "r", encoding="utf-8") as f:
            vocab = json.load(f)

        print(f"[OK] Loaded {len(vocab)} words from vocab db")
        return vocab

    def load_history(self) -> list[dict]:
        """加载发布历史"""
        if not self.history_path.exists():
            return []

        with open(self.history_path, "r", encoding="utf-8") as f:
            history = json.load(f)

        print(f"[OK] Loaded {len(history)} history records")
        return history

    def filter_recent(self, vocab: list[dict], days: int = 30) -> list[dict]:
        """过滤掉最近 days 天已发布的单词"""
        history = self.load_history()
        if not history:
            return vocab

        cutoff = datetime.now() - timedelta(days=days)
        recent_ids = set()

        for record in history:
            try:
                publish_date = datetime.fromisoformat(record.get("publish_date", "2020-01-01"))
                if publish_date >= cutoff:
                    # 统一使用 word_id 字段
                    recent_ids.add(record.get("word_id") or record.get("id"))
            except Exception:
                continue

        # 过滤时同时检查 word_id 和 id 字段
        filtered = [w for w in vocab if (w.get("word_id") or w.get("id")) not in recent_ids]
        print(f"[INFO] Filtered {len(vocab) - len(filtered)} recently published words")
        return filtered

    def sample_words(self, vocab: list[dict], n: int = 6, level: Optional[str] = None) -> list[dict]:
        """
        随机抽取 n 个单词

        Args:
            vocab: 词库
            n: 抽取数量
            level: 可选，按 JLPT 级别筛选

        Returns:
            单词列表
        """
        if level:
            filtered = [w for w in vocab if w.get("level") == level]
            print(f"[INFO] Filtering by level {level}: {len(filtered)} words")
        else:
            filtered = vocab

        if len(filtered) < n:
            raise ValueError(f"Not enough words: need {n}, have {len(filtered)}")

        sampled = random.sample(filtered, n)
        print(f"[OK] Sampled {n} words")
        for w in sampled:
            print(f"  - {w.get('word')} ({w.get('kana')}) [{w.get('level')}] [{w.get('theme', 'general')}]")
            print(f"    tags: {w.get('tags', [])}")

        return sampled

    def sample_by_theme(self, vocab: list[dict], n: int = 6, theme: str = None, level: Optional[str] = None) -> list[dict]:
        """
        按主题抽样单词

        Args:
            vocab: 词库
            n: 每主题抽取数量
            theme: 主题名称（可选，不指定则自动选择多个主题）
            level: JLPT 级别筛选

        Returns:
            单词列表
        """
        # 按主题分组
        theme_groups = {}
        for w in vocab:
            w_theme = w.get("theme", "general")
            if w_theme not in theme_groups:
                theme_groups[w_theme] = []
            theme_groups[w_theme].append(w)

        # 按级别过滤
        if level:
            for theme in theme_groups:
                theme_groups[theme] = [w for w in theme_groups[theme] if w.get("level") == level]

        # 确定要抽取的主题
        if theme:
            target_themes = [theme] if theme in theme_groups else []
        else:
            # 选择最丰富的主题（排除 general）
            non_general = {k: v for k, v in theme_groups.items() if k != "general" and len(v) >= n}
            if non_general:
                # 优先选择有多个词的主题
                sorted_themes = sorted(non_general.items(), key=lambda x: len(x[1]), reverse=True)
                target_themes = [t[0] for t in sorted_themes[:3]]  # 最多 3 个主题
            else:
                target_themes = []

        sampled = []
        if target_themes:
            for t in target_themes:
                words_in_theme = theme_groups[t]
                if len(words_in_theme) >= n:
                    sampled.extend(random.sample(words_in_theme, n))
                else:
                    sampled.extend(words_in_theme)
            print(f"[OK] Sampled {len(sampled)} words from themes: {target_themes}")
        else:
            # Fallback to random sampling
            sampled = self.sample_words(vocab, n, level)
            return sampled

        # Shuffle to mix themes
        random.shuffle(sampled)

        print(f"\n[INFO] Sampled {len(sampled)} words by theme:")
        for w in sampled:
            print(f"  - {w.get('word')} ({w.get('kana')}) [{w.get('theme')}]")

        return sampled

    def sample_balanced(self, vocab: list[dict], n: int = 6, level: Optional[str] = None, diversity: str = "theme") -> list[dict]:
        """
        平衡抽样 - 确保抽取的词在不同主题/POS/类型间分布均匀

        Args:
            vocab: 词库
            n: 抽取数量
            level: JLPT 级别筛选
            diversity: 分布类型 ("theme" | "pos" | "mixed")

        Returns:
            单词列表
        """
        # 按级别过滤
        filtered = [w for w in vocab if w.get("level") == level] if level else vocab

        if len(filtered) < n:
            raise ValueError(f"Not enough words: need {n}, have {len(filtered)}")

        if diversity == "theme":
            # 按主题分布
            groups = {}
            for w in filtered:
                theme = w.get("theme", "general")
                if theme not in groups:
                    groups[theme] = []
                groups[theme].append(w)

            # 从每个主题抽取，直到填满 n
            sampled = []
            themes = list(groups.keys())
            random.shuffle(themes)

            for theme in themes:
                if len(sampled) >= n:
                    break
                words = groups[theme]
                need = min(n - len(sampled), len(words))
                sampled.extend(random.sample(words, need))

            # 如果还不够，随机补充
            if len(sampled) < n:
                remaining = [w for w in filtered if w not in sampled]
                sampled.extend(random.sample(remaining, n - len(sampled)))

        elif diversity == "pos":
            # 按 POS 分布
            groups = {}
            for w in filtered:
                tags = w.get("tags", ["unknown"])
                primary_tag = tags[0] if tags else "unknown"
                if primary_tag not in groups:
                    groups[primary_tag] = []
                groups[primary_tag].append(w)

            sampled = []
            pos_types = list(groups.keys())
            random.shuffle(pos_types)

            for pos in pos_types:
                if len(sampled) >= n:
                    break
                words = groups[pos]
                need = min(n - len(sampled), len(words))
                sampled.extend(random.sample(words, need))

            if len(sampled) < n:
                remaining = [w for w in filtered if w not in sampled]
                sampled.extend(random.sample(remaining, n - len(sampled)))

        else:  # mixed
            # 混合策略：先按主题分配 60%，再按 POS 分配 40%
            n_theme = int(n * 0.6) or n
            n_pos = n - n_theme

            # 主题内抽取
            theme_sampled = self.sample_by_theme(filtered, n_theme, level=level) if n_theme > 0 else []

            # POS 抽取（排除已选的）
            remaining = [w for w in filtered if w not in theme_sampled]
            pos_groups = {}
            for w in remaining:
                tags = w.get("tags", ["unknown"])
                primary_tag = tags[0] if tags else "unknown"
                if primary_tag not in pos_groups:
                    pos_groups[primary_tag] = []
                pos_groups[primary_tag].append(w)

            pos_sampled = []
            pos_types = list(pos_groups.keys())
            random.shuffle(pos_types)

            for pos in pos_types:
                if len(pos_sampled) >= n_pos:
                    break
                words = pos_groups[pos]
                need = min(n_pos - len(pos_sampled), len(words))
                pos_sampled.extend(random.sample(words, need))

            sampled = theme_sampled + pos_sampled

        random.shuffle(sampled)
        print(f"[OK] Balanced sampling: {len(sampled)} words with {diversity} diversity")
        for w in sampled:
            theme = w.get('theme', 'general')
            tags = w.get('tags', [])
            print(f"  - {w.get('word')} ({w.get('kana')}) [{theme}] {tags[:2]}")

        return sampled

    def get_new_words(self, n: int = 6, level: Optional[str] = None, strategy: str = "random", **kwargs) -> list[dict]:
        """
        便捷入口：获取待发布的新词

        Args:
            n: 抽取数量
            level: JLPT 级别
            strategy: 抽样策略 ("random" | "theme" | "balanced")
            **kwargs: 传递给具体策略的参数
        """
        vocab = self.load_vocab()
        recent_filtered = self.filter_recent(vocab, days=30)

        if strategy == "theme":
            return self.sample_by_theme(recent_filtered, n=n, level=level, **kwargs)
        elif strategy == "balanced":
            return self.sample_balanced(recent_filtered, n=n, level=level, **kwargs)
        else:
            return self.sample_words(recent_filtered, n=n, level=level)


# ============ US-003: AI 生成闪卡 JSON (增强版) ============

# Theme-specific visual prompts
THEME_VISUAL_STYLES = {
    "food": "kitchen scene, cooking ingredients, Japanese dishes",
    "travel": "Japanese landmarks, transportation, hotels, maps",
    "study": "textbooks, notebooks, libraries, classrooms",
    "work": "offices, meetings, business attire, computers",
    "nature": "Japanese scenery, mountains, rivers, seasons",
    "emotion": "expressions, feelings, heart symbols",
    "social": "people, families, friends, celebrations",
    "health": "medicine, hospitals, exercise, wellness",
    "shopping": "stores, products, money, bags",
    "money": "coins, bills, banks, calculators",
    "time": "clocks, calendars, seasons, day/night",
    "location": "buildings, directions, maps, signs",
    "movement": "action poses, arrows, motion lines",
    "communication": "speech bubbles, phones, books",
    "abstract": "lightbulbs, thought clouds, concept icons",
    "society": "government buildings, crowds, policies",
    "culture": "temples, festivals, art, music",
    "science": "experiments, computers, data, formulas",
    "event": "calendar marks, exclamation points, news",
    "general": "Japanese daily life items, study materials"
}

# POS-based memory tips
POS_MEMORY_TIPS = {
    "verb": "联想动作画面：看字形，想动作场景",
    "transitive": "记住：主语→宾语，施加动作的词",
    "intransitive": "记住：自动发生，主语自身状态变化",
    "suru-verb": "する前接名词，如：勉強する = 勉強 + する",
    "noun": "联想具体物品：看汉字，想实物",
    "adjective": "记住：い形容词的い和る很像；な形容词的な像连接符号",
    "adverb": "记住：修饰动词，说明怎么动",
    "counter": "记住：后面接数字，如：一つ、二つ",
    "mental": "心理活动：想、感觉、判断",
    "emotion": "情感表达：喜怒哀乐的心理词",
    "movement": "移动词：来、去、走、跑",
    "creation": "创造词：做、写、画、制造",
    "consumption": "消费词：吃、喝、使用",
    "change": "变化词：变好、变坏、变成",
}

FLASH_CARD_SYSTEM_PROMPT = """你是一个精通视觉转化的日语专家。你需要为每个日语单词生成包含丰富语义信息的闪卡JSON。

## 核心任务
1. 为每个单词构思一个具体、微观、日常的视觉画面 → visual_prompt_en
2. 根据词性生成针对性助记法 → memory_tip
3. 结合主题和词性优化所有输出

## 视觉画面生成规则

### 1. 具象词（名词/动词）
直接描述动作或物体：
- 切る → 'hands cutting carrots on a wooden board'
- 猫 → 'a cute orange cat sitting on a tatami mat'

### 2. 抽象词（形容词/副词/概念）
必须转化为具体的日常物件或行为：
- 努力 → 'a stack of thick books with a glowing lamp beside them'
- 哲学 → 'a hand holding a magnifying glass over an old book'
- 绝对不要使用抽象概念词汇！

### 3. Theme-Specific 画面
根据主题选择合适场景：
- food → 厨房、食材、日式料理
- travel → 日本景点、交通、酒店
- nature → 山川、季节、天空
- emotion → 表情、心情、爱心符号

## memory_tip 助记法规则

根据词性选择记忆策略：
- verb/transitive: "主语→宾语，施加动作"
- intransitive: "自动发生，自己变化"
- suru-verb: "する前接名词"
- noun: "看汉字想实物"
- adjective: "描述物品性质的状态词"
- 特殊词性（mental/emotion/movement等）：结合词性记忆

## 输出格式
每个单词输出一个 JSON 对象：
- word_id: 单词ID
- word: 日语单词
- kana: 假名
- english: 英语释义
- chinese: 中文释义
- example_jp: 日语例句（用【】标注单词）
- example_cn: 中文例句
- level: JLPT 级别
- theme: 主题分类（从输入继承或推断）
- tags: 词性标签（从输入继承或推断）
- memory_tip: 助记法（针对词性优化）
- visual_prompt_en: 英文视觉描述（不超过10个词）

## 重要
- 仅输出 JSON 数组，不要其他内容
- memory_tip 要结合输入的 tags 和 theme 生成
- visual_prompt_en 要根据 theme 选择合适的场景背景"""

FLASH_CARD_USER_TEMPLATE = """为以下 {count} 个 JLPT {level} 单词生成增强版闪卡内容：

{WORDS_JSON}

## 额外上下文（可用于优化）
- 主要主题: {primary_theme}
- 词性分布: {pos_distribution}
- 每个单词已包含 tags 和 theme 信息，请充分利用它们优化 memory_tip 和 visual_prompt_en

## 输出要求
仅输出 JSON 数组。"""


class FlashcardGenerator:
    """闪卡内容生成器（增强版）"""

    def __init__(self, api_key: str):
        self.client = Anthropic(api_key=api_key)

    def _analyze_words(self, words: list[dict]) -> tuple[str, dict]:
        """分析单词列表，获取主题和 POS 分布"""
        # 统计主题
        theme_counts = {}
        for w in words:
            theme = w.get("theme", "general")
            theme_counts[theme] = theme_counts.get(theme, 0) + 1

        # 找出主要主题
        primary_theme = max(theme_counts.items(), key=lambda x: x[1])[0] if theme_counts else "general"

        # 统计 POS
        pos_counts = {}
        for w in words:
            tags = w.get("tags", [])
            for tag in tags[:1]:  # 只取主要词性
                pos_counts[tag] = pos_counts.get(tag, 0) + 1

        return primary_theme, pos_counts

    def _enrich_word_data(self, words: list[dict]) -> list[dict]:
        """为单词数据补充 theme 和 tags 信息（如果缺失）"""
        enriched = []
        for w in words:
            # 如果没有 theme，基于 meaning 推断
            if not w.get("theme"):
                meaning = w.get("meaning", "").lower()
                for theme, keywords in THEME_KEYWORDS.items():
                    if any(kw.lower() in meaning for kw in keywords):
                        w["theme"] = theme
                        break
                if not w.get("theme"):
                    w["theme"] = "general"

            # 如果没有 tags，基于 meaning 推断
            if not w.get("tags"):
                meaning = w.get("meaning", "").lower()
                if meaning.startswith("to "):
                    if any(p in meaning for p in ["someone", "something", "to someone"]):
                        w["tags"] = ["verb", "transitive"]
                    else:
                        w["tags"] = ["verb", "intransitive"]
                elif meaning.startswith("is "):
                    w["tags"] = ["adjective"]
                else:
                    w["tags"] = ["noun"]

            enriched.append(w)

        return enriched

    def generate(self, words: list[dict], level: str = "N1") -> list[dict]:
        """生成闪卡 JSON（增强版）"""
        # 补充缺失的 theme 和 tags
        words = self._enrich_word_data(words)

        # 分析主题和 POS 分布
        primary_theme, pos_dist = self._analyze_words(words)

        count = len(words)
        words_json = json.dumps(words, ensure_ascii=False)

        # 格式化 POS 分布
        pos_str = ", ".join([f"{k}({v})" for k, v in pos_dist.items()])

        user_prompt = FLASH_CARD_USER_TEMPLATE.format(
            count=count,
            level=level,
            WORDS_JSON=words_json,
            primary_theme=primary_theme,
            pos_distribution=pos_str
        )

        model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        response = self.client.messages.create(
            model=model,
            max_tokens=4096,
            system=FLASH_CARD_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}]
        )

        # 安全地提取 TextBlock 的文本内容
        text_blocks = [block.text for block in response.content if isinstance(block, TextBlock)]
        raw_text = text_blocks[0].strip() if text_blocks else ""

        # 去除 markdown 代码块
        if raw_text.startswith("```"):
            lines = raw_text.split("\n")
            raw_text = "\n".join(lines[1:-1])

        cards = json.loads(raw_text)

        # 验证必要字段，并继承 theme/tags
        for i, card in enumerate(cards):
            required = ["word_id", "word", "kana", "english", "chinese", "visual_prompt_en"]
            for field in required:
                if field not in card:
                    raise ValueError(f"Missing required field: {field}")

            # 从原始单词继承 theme 和 tags
            if i < len(words):
                card["theme"] = words[i].get("theme", "general")
                card["tags"] = words[i].get("tags", [])

        print(f"[OK] Generated {len(cards)} flashcards with theme/POS optimization")
        print(f"     Primary theme: {primary_theme}, POS: {pos_str}")

        return cards

    def generate_with_fallback(self, words: list[dict], level: str = "N1") -> list[dict]:
        """带 fallback 的生成"""
        try:
            return self.generate(words, level)
        except Exception as e:
            print(f"[WARNING] Claude API failed: {e}")
            print(f"[INFO] Using fallback for {len(words)} words")

            fallback_cards = []
            for w in words:
                card = {
                    "word_id": w.get("id", f"{level.lower()}_unknown"),
                    "word": w.get("word", ""),
                    "kana": w.get("kana", ""),
                    "english": w.get("english", ""),
                    "chinese": w.get("chinese", ""),
                    "example_jp": f"【{w.get('word', '')}】是一个重要的{w.get('level', '')}词汇。",
                    "example_cn": f"这是一个重要的{w.get('level', '')}词汇。",
                    "level": w.get("level", level),
                    "memory_tip": f"记忆技巧：{w.get('word', '')}",
                    "visual_prompt_en": "an open Japanese textbook with a pencil"  # 兜底
                }
                fallback_cards.append(card)
            return fallback_cards


# ============ 主入口 ============
def load_vocab(vocab_path: str = "data/jlpt_vocab_db.json") -> list[dict]:
    """便捷入口：加载词库"""
    loader = VocabLoader(vocab_path)
    return loader.load_vocab()


def sample_new_words(vocab: list[dict], n: int = 6) -> list[dict]:
    """便捷入口：抽样新词"""
    loader = VocabLoader()
    recent_filtered = loader.filter_recent(vocab, days=30)
    return loader.sample_words(recent_filtered, n=n)


def generate_flashcard_json(words: list[dict], level: str = "N1", api_key: str = None) -> list[dict]:
    """便捷入口：生成闪卡 JSON"""
    import os
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError("ANTHROPIC_API_KEY not set")

    generator = FlashcardGenerator(key)
    return generator.generate_with_fallback(words, level)


if __name__ == "__main__":
    # 测试
    import os

    # 测试词库加载
    try:
        loader = VocabLoader()
        vocab = loader.load_vocab()
        words = loader.sample_words(vocab, n=3)
        print(json.dumps(words, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"Vocab test skipped: {e}")

    # 测试闪卡生成
    test_words = [
        {"id": "n1_0001", "word": "崩壊", "kana": "ほうかい", "english": "collapse", "chinese": "崩溃", "level": "N1"},
        {"id": "n1_0002", "word": "努力", "kana": "どりょく", "english": "effort", "chinese": "努力", "level": "N1"},
    ]

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if api_key:
        generator = FlashcardGenerator(api_key)
        cards = generator.generate(test_words, "N1")
        print(json.dumps(cards, ensure_ascii=False, indent=2))
    else:
        print("ANTHROPIC_API_KEY not set, skipping generation test")
