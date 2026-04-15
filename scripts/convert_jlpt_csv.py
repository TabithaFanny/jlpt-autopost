#!/usr/bin/env python3
"""
JLPT Vocabulary CSV to JSON Converter

Downloads JLPT vocabulary from open-anki-jlpt-decks GitHub repo
and converts to the format expected by jlpt_vocab_db.json

Features:
- Theme auto-categorization based on meaning keywords
- POS tag inference from meaning patterns
- Deduplication with existing vocabulary
- Merge mode for incremental updates
- Statistics reporting

Usage:
    python3 scripts/convert_jlpt_csv.py [--levels N5,N4,N3,N2,N1] [--output data/jlpt_vocab_db.json]
    python3 scripts/convert_jlpt_csv.py --merge  # Merge with existing file
    python3 scripts/convert_jlpt_csv.py --stats  # Show statistics only
"""

import csv
import json
import re
import argparse
from pathlib import Path
from typing import Optional
from collections import Counter
import urllib.request


GITHUB_BASE = "https://raw.githubusercontent.com/jamsinclair/open-anki-jlpt-decks/main/src"
LEVELS = ["N5", "N4", "N3", "N2", "N1"]

# Theme keywords mapping - order matters (first match wins)
THEME_KEYWORDS = {
    # Colors
    "color": [
        "red", "blue", "green", "yellow", "white", "black", "orange", "purple",
        "pink", "brown", "gray", "grey", "bright", "dark", "light (color)",
        "color", "colour",
        "赤", "青", "緑", "黄", "白", "黒", "橙", "紫", "ピンク", "茶色"
    ],
    "food": [
        "food", "rice", "bread", "meat", "fish", "vegetable", "fruit", "egg",
        "milk", "butter", "salt", "sugar", "coffee", "tea", "wine", "beer",
        "eat", "drink", "cook", "meal", "breakfast", "lunch", "dinner",
        "restaurant", "kitchen", "dish", "soup", "salad", "dessert", "flavor",
        "taste", "delicious", "hungry", "thirsty", "menu", "chef",
        "口味", "食物", "吃饭", "喝", "料理", "餐厅", "厨房", "菜", "肉", "鱼",
        "蔬菜", "水果", "米饭", "面包", "早餐", "午餐", "晚餐", "汤", "味道"
    ],
    "travel": [
        "travel", "trip", "tour", "hotel", "airport", "station", "train",
        "bus", "taxi", "map", "ticket", "passport", "baggage", "luggage",
        "reserve", "reservation", "check-in", "check-out", "departure",
        "arrival", "schedule", "itinerary", "sightseeing", "tourist",
        "出国", "旅行", "旅游", "酒店", "机场", "车站", "火车", "公交",
        "地图", "票", "护照", "行李", "预约", "入住", "出发", "到达"
    ],
    "study": [
        "study", "learn", "school", "university", "college", "class", "teacher",
        "student", "exam", "test", "homework", "textbook", "book", "read",
        "write", "listen", "speak", "grammar", "vocabulary", "lesson", "course",
        "education", "lecture", "seminar", "degree", "research", "library",
        "学习", "学校", "大学", "老师", "学生", "考试", "作业", "课本",
        "读书", "写字", "听力", "口语", "语法", "词汇", "课程", "教育"
    ],
    "work": [
        "work", "job", "office", "company", "business", "meeting", "project",
        "deadline", "report", "document", "phone", "email", "client", "customer",
        "employee", "boss", "colleague", "salary", "promotion", "career",
        "employment", "profession", "industry", "enterprise", "corporate",
        "工作", "上班", "公司", "业务", "会议", "项目", "报告", "文件",
        "电话", "邮件", "客户", "同事", "工资", "辞职", "职业"
    ],
    "shopping": [
        "shop", "store", "buy", "sell", "price", "cheap", "expensive", "discount",
        "pay", "cash", "credit card", "receipt", "mall", "supermarket",
        "market", "product", "goods", "clothing", "shoes", "bag", "brand",
        "order", "deliver", "installment",
        "商店", "购物", "买", "卖", "价格", "便宜", "贵", "打折", "付款",
        "现金", "信用卡", "收据", "超市", "市场", "产品", "衣服", "鞋", "包"
    ],
    "health": [
        "hospital", "doctor", "medicine", "health", "sick", "illness", "cold",
        "headache", "stomachache", "toothache", "fever", "cough", "pharmacy",
        "symptom", "treatment", "injection", "blood", "body", "pain", "patient",
        "surgery", "examination", "clinic", "insurance", "cure",
        "医院", "医生", "药", "健康", "生病", "感冒", "头疼", "发烧",
        "咳嗽", "药店", "症状", "治疗", "打针", "血液", "身体", "疼痛"
    ],
    "nature": [
        "mountain", "river", "sea", "ocean", "lake", "forest", "tree", "flower",
        "animal", "bird", "fish", "insect", "weather", "rain", "snow", "wind",
        "sun", "moon", "star", "sky", "cloud", "climate", "season", "spring",
        "summer", "autumn", "winter", "hot", "cold", "warm", "cool", "temperature",
        "environment", "ecology", "earth", "world", "planet",
        "山", "河", "海", "湖", "森林", "树", "花", "动物", "鸟", "鱼",
        "昆虫", "天气", "雨", "雪", "风", "太阳", "月亮", "星星", "季节", "地球"
    ],
    "emotion": [
        "happy", "sad", "angry", "fear", "scared", "surprise", "excited",
        "bored", "tired", "sleepy", "love", "like", "hate", "dislike",
        "joy", "pleasure", "pain", "suffer", "worry", "anxious", "nervous",
        "smile", "laugh", "cry", "regret", "hope", "despair",
        "高兴", "悲伤", "生气", "害怕", "惊讶", "兴奋", "无聊", "累",
        "困", "爱", "喜欢", "讨厌", "痛苦", "担心", "紧张", "笑", "哭"
    ],
    "social": [
        "family", "friend", "father", "mother", "brother", "sister", "son",
        "daughter", "husband", "wife", "parent", "child", "baby", "elderly",
        "people", "person", "man", "woman", "mr", "mrs", "miss", "name",
        "relative", "neighbor", "guest", "host", "party", "ceremony",
        "wedding", "funeral", "celebration",
        "家人", "朋友", "父亲", "母亲", "兄弟", "姐妹", "儿子", "女儿",
        "丈夫", "妻子", "父母", "孩子", "婴儿", "老人", "人们", "名字",
        "亲戚", "邻居", "客人", "婚礼", "葬礼"
    ],
    "time": [
        "year", "month", "week", "day", "hour", "minute", "second", "today",
        "tomorrow", "yesterday", "morning", "afternoon", "evening", "night",
        "midnight", "now", "then", "before", "after", "always", "never",
        "sometimes", "often", "usually", "early", "late", "clock", "date",
        "era", "century", "decade", "quarter", "weekend", "weekday",
        "年", "月", "周", "日", "时", "分", "秒", "今天", "明天", "昨天",
        "早上", "下午", "晚上", "午夜", "现在", "以前", "之后", "总是", "时代"
    ],
    "location": [
        "house", "home", "room", "bathroom", "bedroom", "kitchen", "door",
        "window", "floor", "wall", "roof", "street", "road", "city", "town",
        "village", "country", "region", "area", "place", "location", "left",
        "right", "front", "back", "up", "down", "inside", "outside", "between",
        "capital", "metropolitan", "suburb", "downtown", "border", "boundary",
        "房子", "家", "房间", "浴室", "卧室", "门", "窗", "地板", "墙",
        "屋顶", "街道", "路", "城市", "镇", "村", "国家", "左边", "右边", "首都"
    ],
    "communication": [
        "speak", "talk", "say", "tell", "ask", "answer", "call", "phone",
        "letter", "mail", "message", "word", "language", "Japanese", "English",
        "Chinese", "meaning", "explain", "describe", "introduce", "greet",
        "interview", "discussion", "dialogue", "conversation", "statement",
        "说话", "说", "告诉", "问", "答", "打电话", "信", "邮件", "消息",
        "语言", "日语", "英语", "中文", "意思", "解释", "介绍", "打招呼"
    ],
    "money": [
        "money", "yen", "dollar", "cent", "price", "cost", "pay", "receive",
        "borrow", "lend", "owe", "rich", "poor", "cheap", "expensive",
        "bank", "account", "deposit", "withdraw", "transfer", "transaction",
        "investment", "stock", "bond", "profit", "loss", "tax", "insurance",
        "円", "美元", "分", "价格", "费用", "支付", "收款", "借", "贷",
        "欠", "富裕", "贫穷", "銀行", "口座", "税金"
    ],
    "movement": [
        "walk", "run", "jump", "sit", "stand", "lie", "fall", "rise",
        "come", "go", "leave", "enter", "exit", "move", "stop", "turn",
        "carry", "hold", "push", "pull", "throw", "catch", "kick", "hit",
        "drop", "lift", "raise", "lower", "bend", "stretch", "shake",
        "走", "跑", "跳", "坐", "站", "躺", "跌倒", "起来", "来", "去",
        "离开", "进入", "出去", "移动", "停止", "转向", "拿", "持", "推"
    ],
    "opinion": [
        "think", "believe", "know", "understand", "remember", "forget",
        "opinion", "idea", "thought", "feel", "sense", "guess", "suppose",
        "consider", "doubt", "certain", "sure", "possible", "impossible",
        "agree", "disagree", "approve", "reject", "accept", "refuse",
        "想", "认为", "相信", "知道", "理解", "记得", "忘记", "意见",
        "想法", "感觉", "猜测", "假定", "考虑", "怀疑", "确定", "可能",
        "同意", "不同意", "赞成", "反对"
    ],
    # New themes for abstract/concrete nouns
    "society": [
        "society", "nation", "government", "politics", "law", "policy",
        "election", "vote", "citizen", "public", "private", "civil",
        "organization", "association", "community", "international",
        "社会", "国家", "政府", "政治", "法律", "政策", "选举", "市民", "公共"
    ],
    "culture": [
        "art", "culture", "history", "tradition", "religion", "temple",
        "shrine", "festival", "ceremony", "custom", "ritual", "belief",
        "music", "movie", "film", "theater", "novel", "magazine", "newspaper",
        "文化", "芸術", "歴史", "伝統", "宗教", "お寺", "神社", "祭り", "音楽"
    ],
    "science": [
        "science", "technology", "research", "experiment", "theory", "law",
        "physics", "chemistry", "biology", "mathematics", "engineer",
        "computer", "internet", "software", "data", "analysis", "development",
        "科学", "技術", "研究", "実験", "理論", "物理", "化学", "生物", "数学", "工学"
    ],
    "abstract": [
        "concept", "principle", "rule", "system", "method", "way", "means",
        "reason", "cause", "effect", "result", "purpose", "goal", "target",
        "condition", "situation", "state", "status", "quality", "attribute",
        "価値", "概念", "原理", "原則", "規則", "方法", "手段", "理由", "原因", "結果"
    ],
    "material": [
        "gold", "silver", "copper", "iron", "steel", "wood", "stone", "glass",
        "plastic", "rubber", "paper", "cloth", "cotton", "silk", "leather",
        "material", "product", "goods", "equipment", "instrument", "tool",
        "金", "銀", "銅", "鉄", "鋼", "木", "石", "ガラス", "プラスチック", "紙"
    ],
    "quantity": [
        "number", "amount", "quantity", "total", "sum", "average", "percent",
        "percentage", "rate", "ratio", "degree", "level", "scale", "size",
        "few", "several", "many", "much", "all", "every", "each",
        "数", "量", "総計", "平均", "割合", "率", "程度", "レベル", "サイズ"
    ],
    "attribute": [
        "size", "weight", "length", "height", "width", "depth", "distance",
        "speed", "age", "shape", "form", "style", "type", "kind", "sort",
        "quality", "characteristic", "feature", "nature", "character",
        " big", "small", "large", "tiny", "huge", "long", "short", "thick", "thin",
        "大", "小", "長", "短", "太高", "太低", "重い", "軽い", "広い", "狭い"
    ],
    "event": [
        "event", "incident", "accident", "disaster", "earthquake", "fire",
        "flood", "storm", "war", "battle", "conflict", "problem", "issue",
        "matter", "case", "occurrence", "phenomenon",
        "事件", "事故", "災害", "地震", "火事", "洪水", "嵐", "戦争", "問題"
    ],
    "relationship": [
        "relation", "relationship", "connection", "link", "contact", "network",
        "communication", "cooperation", "competition", "negotiation",
        "friend", "enemy", "ally", "partner", "colleague", "rival",
        "関係", "連絡", "ネットワーク", "協力", "競争", "交渉", "味方", "敵"
    ],
}

# POS inference patterns (meaning keywords)
POS_PATTERNS = [
    (["to ", "to be "], ["verb", "intransitive"]),
    ([" to ", " to "], ["verb"]),
    ([" -ury"], ["noun"]),
    (["person who", "someone who", "one who"], ["noun"]),
]


def isKatakana(text: str) -> bool:
    """Check if text is katakana (excluding small kana like ァ)"""
    return bool(re.match(r'^[\u30A0-\u30FF]+$', text))


def infer_pos(meaning: str) -> list[str]:
    """
    Infer part-of-speech and add granular tags from meaning text.

    Returns a list of tags like:
    - Base POS: noun, verb, adjective, adverb, counter, suru-verb
    - Verb subtypes: action, mental, communication, movement, perception, emotion, creation, change
    - Noun subtypes: abstract, concrete, proper, collective, temporal, spatial
    - Adjective types: quality, shape, age, color, size
    """
    meaning_lower = meaning.lower()

    tags = []

    # ===== SURU-VERB =====
    if "suru" in meaning_lower or ("to " in meaning_lower and "do" in meaning_lower):
        tags.append("suru-verb")
        # Try to add subtype
        if any(w in meaning_lower for w in ["think", "consider", "believe"]):
            tags.append("mental")
        elif any(w in meaning_lower for w in ["say", "speak", "talk", "tell"]):
            tags.append("communication")
        elif any(w in meaning_lower for w in ["make", "create", "do", "perform"]):
            tags.append("creation")
        return tags if tags else ["unknown"]

    # ===== VERB =====
    if meaning_lower.startswith("to "):
        tags.append("verb")

        # Subtype detection
        verb_subtypes = {
            "mental": ["think", "believe", "know", "understand", "remember", "forget", "feel", "sense", "guess", "suppose", "consider", "doubt", "hope", "wish", "want", "desire"],
            "communication": ["say", "speak", "talk", "tell", "ask", "answer", "explain", "describe", "introduce", "greet", "call", "announce", "report", "discuss", "argue"],
            "movement": ["come", "go", "walk", "run", "jump", "fly", "fall", "rise", "move", "turn", "stop", "enter", "exit", "arrive", "leave", "return"],
            "perception": ["see", "look", "watch", "hear", "listen", "smell", "taste", "feel", "notice", "observe", "find"],
            "emotion": ["love", "like", "hate", "fear", "worry", "happy", "sad", "angry", "excited", "surprise"],
            "creation": ["make", "create", "build", "write", "draw", "paint", "compose", "produce", "generate", "prepare", "cook"],
            "consumption": ["eat", "drink", "take", "consume", "smoke"],
            "change": ["become", "get", "grow", "turn", "change", "increase", "decrease", "rise", "fall", "improve", "develop", "transform"],
            "possession": ["have", "own", "possess", "get", "receive", "give", "lend", "borrow", "buy", "sell", "pay"],
            "social": ["meet", "marry", "invite", "visit", "help", "support", "follow", "join", "separate"],
        }

        for subtype, keywords in verb_subtypes.items():
            if any(kw in meaning_lower for kw in keywords):
                tags.append(subtype)
                break

        # Transitivity
        transitive_patterns = [
            "someone", "something", "to someone", "to something",
            "a person", "a thing", "an object", "one another",
            "place", "time", "it to", "them to", "from", "into", "with", "onto"
        ]
        intransitive_patterns = [
            "to become", "to get", "to grow", "occur", "happen", "take place",
            "to be able to", "to try to", "to begin to", "to continue to",
            "to seem", "to look", "to appear", "to turn into", "about to"
        ]

        for pattern in intransitive_patterns:
            if pattern in meaning_lower:
                tags.append("intransitive")
                return tags

        for pattern in transitive_patterns:
            if pattern in meaning_lower:
                tags.append("transitive")
                return tags

        # Default transitivity
        words = meaning_lower.split()
        if len(words) <= 3:
            tags.append("intransitive")
        else:
            tags.append("transitive")

        return tags

    # ===== ADJECTIVE =====
    if meaning_lower.startswith("is ") and len(meaning_lower.split()) <= 5:
        if "state of" not in meaning_lower:
            tags.append("adjective")

            # Adjective subtypes
            adj_subtypes = {
                "size": ["big", "small", "large", "tiny", "huge", "giant", "little", "enormous", "vast", "massive", "compact", "long", "short", "tall", "high", "low"],
                "age": ["old", "young", "new", "ancient", "modern", "fresh", "aged", "young", "elderly"],
                "color": ["red", "blue", "green", "white", "black", "yellow", "orange", "purple", "pink", "brown", "gray", "bright", "dark", "light", "colorful"],
                "quality_good": ["good", "nice", "excellent", "great", "wonderful", "beautiful", "fine", "superior", "pleasant", "delicious"],
                "quality_bad": ["bad", "terrible", "awful", "poor", "worst", "evil", "horrible", "nasty", "ugly", "difficulty", "difficult", "easy"],
                "shape": ["round", "square", "flat", "curved", "straight", "circular", "triangular"],
                "temperature": ["hot", "cold", "warm", "cool", "freezing", "boiling", "mild"],
                "emotion": ["happy", "sad", "angry", "joyful", "cheerful", "gloomy", "delightful", "pleasant", "disappointing"],
                "quantity": ["many", "much", "few", "little", "several", "all", "every", "each", "both", "none", "numerous", "scarce"],
                "time": ["early", "late", "prompt", "punctual", "temporary", "permanent", "instant"],
                "complexity": ["simple", "complex", "complicated", "plain", "intricate", "easy", "difficult", "simple"],
            }

            for subtype, keywords in adj_subtypes.items():
                if any(kw in meaning_lower for kw in keywords):
                    tags.append(subtype)
                    break

            return tags

    # ===== ADVERB =====
    if "in a way that" in meaning_lower or " manner" in meaning_lower or meaning_lower.endswith("ly"):
        tags.append("adverb")
        return tags

    # ===== COUNTER =====
    if re.search(r'\bcounter\b|\bcount\b', meaning_lower):
        tags.append("counter")
        return tags

    # ===== NOUN (default) =====
    tags.append("noun")

    # Noun subtypes
    noun_subtypes = {
        "temporal": ["year", "month", "week", "day", "hour", "minute", "second", "morning", "afternoon", "evening", "night", "today", "tomorrow", "yesterday", "era", "century", "decade", "season", "spring", "summer", "autumn", "winter"],
        "spatial": ["place", "area", "region", "location", "space", "position", "direction", "left", "right", "front", "back", "up", "down", "inside", "outside", "above", "below", "center", "middle"],
        "abstract": ["idea", "concept", "principle", "theory", "method", "system", "rule", "law", "policy", "strategy", "purpose", "goal", "target", "reason", "cause", "effect", "result", "condition", "situation", "state", "quality", "ability", "knowledge", "wisdom", "truth", "justice", "freedom", "peace", "happiness", "beauty"],
        "proper": ["japan", "america", "china", "europe", "asia", "tokyo", "osaka", "america", "britain", "germany", "france", "russia", "china", "korea"],
        "collective": ["group", "team", "family", "class", "society", "organization", "committee", "council", "assembly", "crowd", "population", "public", "community"],
        "human": ["person", "man", "woman", "child", "people", "folk", "person", "someone", "anyone", "everyone", "nobody", "mr", "mrs", "miss", "father", "mother", "brother", "sister", "son", "daughter", "family", "friend", "teacher", "student", "doctor", "nurse", "police", "lawyer", "engineer"],
        "concrete": ["table", "chair", "book", "car", "house", "building", "street", "city", "mountain", "river", "ocean", "tree", "flower", "animal", "dog", "cat", "bird", "fish", "food", "water", "air", "fire", "earth", "stone", "metal", "gold", "silver", "wood"],
        "institutional": ["company", "office", "school", "university", "hospital", "hotel", "restaurant", "bank", "store", "shop", "factory", "church", "temple", "shrine", "museum", "library", "station", "airport"],
        "communication": ["word", "language", "sentence", "text", "book", "letter", "mail", "phone", "message", "news", "information", "knowledge", "story", "novel", "poem", "song"],
        "event": ["event", "incident", "accident", "disaster", "earthquake", "flood", "war", "battle", "meeting", "party", "ceremony", "wedding", "funeral", "festival", "game", "match"],
        "measure": ["meter", "centimeter", "kilometer", "gram", "kilogram", "liter", "percent", "percentage", "rate", "ratio", "degree", "level", "scale", "size", "amount", "quantity", "number", "total", "sum"],
        "food": ["rice", "bread", "meat", "fish", "vegetable", "fruit", "egg", "milk", "butter", "salt", "sugar", "coffee", "tea", "wine", "beer", "soup", "salad", "dessert", "oil", "water", "juice"],
        "money": ["yen", "dollar", "cent", "pound", "euro", "money", "cash", "coin", "bill", "price", "cost", "fee", "tax", "salary", "wage", "profit", "loss", "debt", "bank"],
        "body": ["head", "eye", "face", "mouth", "hand", "arm", "leg", "foot", "heart", "liver", "kidney", "blood", "skin", "hair", "bone"],
        "disease": ["cold", "fever", "flu", "cancer", "diabetes", "headache", "stomachache", "pain", "illness", "disease", "symptom", "injury", "wound"],
    }

    for subtype, keywords in noun_subtypes.items():
        if any(kw in meaning_lower for kw in keywords):
            tags.append(subtype)
            break

    # Person/Someone
    if any(pattern in meaning_lower for pattern in ["person who", "someone who", "one who", "the person", "someone", "anyone", "everyone"]):
        if "human" not in tags:
            tags.append("human")

    return tags if tags else ["unknown"]


def categorize_theme(meaning: str, word: str) -> str:
    """Auto-categorize word into theme based on meaning keywords (word boundary matching)"""
    import re
    text = (meaning + " " + word).lower()

    for theme, keywords in THEME_KEYWORDS.items():
        for keyword in keywords:
            # Use word boundary to avoid substring matching
            # e.g., "eat" should not match "backspace", "meat", "sheet"
            pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
            if re.search(pattern, text):
                return theme

    return "general"


def extract_jlpt_level(tags: str) -> Optional[str]:
    """Extract JLPT level from tags string like 'JLPT JLPT_3 JLPT_5 JLPT_N5'"""
    for level in LEVELS:
        if f"JLPT_{level}" in tags or level in tags:
            return level
    return None


def download_csv(level: str) -> str:
    """Download CSV file for a given level"""
    url = f"{GITHUB_BASE}/{level.lower()}.csv"
    print(f"  Downloading {level} from {url}")

    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode('utf-8')


def parse_csv(content: str, level: str) -> list[dict]:
    """Parse CSV content into vocabulary list"""
    reader = csv.DictReader(content.splitlines())
    vocab_list = []

    for idx, row in enumerate(reader, start=1):
        word = row.get('expression', '').strip()
        kana = row.get('reading', '').strip()
        meaning = row.get('meaning', '').strip()
        tags = row.get('tags', '')

        if not word:
            continue

        # Skip if reading is missing (usually indicates non-Japanese content)
        if not kana:
            kana = word

        # Create ID
        entry_id = f"{level.lower()}_{idx:04d}"

        # Infer POS from meaning
        pos_tags = infer_pos(meaning)

        # Auto-categorize theme
        theme = categorize_theme(meaning, word)

        entry = {
            "id": entry_id,
            "word": word,
            "kana": kana,
            "meaning": meaning,
            "level": level,
            "theme": theme,
            "tags": pos_tags,
            "sources": extract_sources(tags)
        }

        vocab_list.append(entry)

    return vocab_list


def extract_sources(tags: str) -> list[str]:
    """Extract textbook sources from tags"""
    sources = []
    tag_list = tags.split()
    for tag in tag_list:
        if tag.startswith("JLPT"):
            continue
        if tag.startswith("Genki"):
            sources.append("Genki")
        elif tag.startswith("Intermediate"):
            sources.append("Intermediate Japanese")
    return list(set(sources)) if sources else []


def load_existing_vocab(path: str) -> tuple[list[dict], set]:
    """Load existing vocabulary and return (vocab_list, word_set)"""
    existing_path = Path(path)
    if not existing_path.exists():
        return [], set()

    with open(existing_path, 'r', encoding='utf-8') as f:
        vocab = json.load(f)

    word_set = set()
    for entry in vocab:
        word_set.add(entry.get('word', ''))
        word_set.add(entry.get('kana', ''))

    print(f"  Loaded {len(vocab)} existing entries")
    return vocab, word_set


def deduplicate(new_vocab: list[dict], existing: list[dict], word_set: set) -> tuple[list[dict], dict]:
    """Remove duplicates and return (unique_entries, stats)"""
    stats = {"new": 0, "duplicate_word": 0, "duplicate_kana": 0, "updated": 0}
    unique = []

    for entry in new_vocab:
        word = entry.get('word', '')
        kana = entry.get('kana', '')

        if word in word_set or kana in word_set:
            if word in word_set:
                stats["duplicate_word"] += 1
            if kana in word_set:
                stats["duplicate_kana"] += 1
            continue

        unique.append(entry)
        word_set.add(word)
        word_set.add(kana)
        stats["new"] += 1

    return unique, stats


def merge_vocab(existing: list[dict], new: list[dict]) -> list[dict]:
    """Merge new vocabulary into existing, avoiding duplicates"""
    word_map = {}

    # Index existing by id
    for entry in existing:
        word_map[entry['id']] = entry

    # Add or update new entries
    for entry in new:
        word_map[entry['id']] = entry

    # Sort by level then id
    result = list(word_map.values())
    result.sort(key=lambda x: (x['level'], x['id']))

    return result


def print_stats(vocab: list[dict], title: str = "Vocabulary Statistics") -> None:
    """Print detailed statistics about vocabulary"""
    print(f"\n📊 {title}")
    print("=" * 50)

    # Count by level
    level_counts = Counter(e['level'] for e in vocab)
    print("\n📈 By Level:")
    for level in LEVELS:
        count = level_counts.get(level, 0)
        bar = "█" * (count // 50) + "░" * max(0, 20 - count // 50)
        print(f"  {level}: {count:4d} [{bar}]")

    # Count by theme
    theme_counts = Counter(e.get('theme', 'unknown') for e in vocab)
    print("\n📁 By Theme (top 10):")
    for theme, count in theme_counts.most_common(10):
        print(f"  {theme}: {count}")

    # Count by POS
    pos_counts = Counter()
    for entry in vocab:
        for tag in entry.get('tags', []):
            pos_counts[tag] += 1
    print("\n🏷️ By POS:")
    for pos, count in pos_counts.most_common():
        print(f"  {pos}: {count}")

    # Katakana ratio
    katakana_count = sum(1 for e in vocab if isKatakana(e.get('word', '')))
    ratio = (100 * katakana_count // len(vocab)) if vocab else 0
    print(f"\n🔤 Katakana words: {katakana_count} ({ratio}%)")

    print(f"\n📝 Total entries: {len(vocab)}")


def convert_to_json(
    levels: list[str] = None,
    output_path: str = "data/jlpt_vocab_db.json",
    merge: bool = False,
    show_stats: bool = True
) -> None:
    """Main conversion function"""
    if levels is None:
        levels = LEVELS

    all_vocab = []
    total_counts = {}
    dedup_stats = {"new": 0, "duplicate_word": 0, "duplicate_kana": 0}

    # Load existing vocabulary if merging
    existing_vocab = []
    word_set = set()
    if merge:
        print(f"\n📂 Loading existing vocabulary...")
        existing_vocab, word_set = load_existing_vocab(output_path)

    print(f"\n📥 Downloading JLPT vocabulary (levels: {', '.join(levels)})\n")

    for level in levels:
        print(f"[{level}]")
        try:
            csv_content = download_csv(level)
            vocab_list = parse_csv(csv_content, level)

            # Deduplicate against existing
            if merge and existing_vocab:
                unique, stats = deduplicate(vocab_list, existing_vocab, word_set)
                dedup_stats["new"] += stats["new"]
                dedup_stats["duplicate_word"] += stats["duplicate_word"]
                dedup_stats["duplicate_kana"] += stats["duplicate_kana"]
                vocab_list = unique

            all_vocab.extend(vocab_list)
            total_counts[level] = len(vocab_list)
            print(f"    ✓ {len(vocab_list)} words\n")
        except Exception as e:
            print(f"    ✗ Error: {e}\n")

    # Merge with existing if requested
    if merge and existing_vocab:
        all_vocab = merge_vocab(existing_vocab, all_vocab)

    # Sort by level and then by id
    all_vocab.sort(key=lambda x: (x['level'], x['id']))

    # Write output
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_vocab, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Conversion complete!")
    print(f"   Total words: {len(all_vocab)}")
    print(f"   Breakdown:")
    for level in levels:
        if level in total_counts:
            print(f"     - {level}: {total_counts[level]} words")

    if merge:
        print(f"\n🔄 Merge stats:")
        print(f"     - New entries added: {dedup_stats['new']}")
        print(f"     - Skipped (existing word): {dedup_stats['duplicate_word']}")
        print(f"     - Skipped (existing kana): {dedup_stats['duplicate_kana']}")

    print(f"\n   Output: {output_file.absolute()}")

    if show_stats:
        print_stats(all_vocab)


def show_sample_output(levels: list[str] = None, n: int = 5) -> None:
    """Show sample output without writing file"""
    if levels is None:
        levels = ["N5"]

    print(f"\n📝 Sample output (first {n} entries from {levels[0]}):\n")

    for level in levels[:1]:  # Only show first level
        try:
            csv_content = download_csv(level)
            vocab_list = parse_csv(csv_content, level)[:n]

            for entry in vocab_list:
                print(json.dumps(entry, ensure_ascii=False, indent=2))
                print()
        except Exception as e:
            print(f"  Error: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Convert JLPT CSV to JSON",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --levels N5,N4           Download N5 and N4 only
  %(prog)s --merge                   Merge with existing vocabulary
  %(prog)s --stats                   Show statistics about vocabulary
  %(prog)s --levels N1 --output custom.json  Custom output path
        """
    )
    parser.add_argument("--levels", "-l", type=str, default="N5,N4,N3,N2,N1",
                        help="Comma-separated levels to download (default: all)")
    parser.add_argument("--output", "-o", type=str, default="data/jlpt_vocab_db.json",
                        help="Output JSON file path")
    parser.add_argument("--sample", "-s", action="store_true",
                        help="Show sample output without writing file")
    parser.add_argument("--merge", "-m", action="store_true",
                        help="Merge with existing vocabulary file (deduplicate)")
    parser.add_argument("--no-stats", action="store_true",
                        help="Don't show statistics after conversion")

    args = parser.parse_args()

    levels = [l.strip().upper() for l in args.levels.split(",")]

    # Validate levels
    for level in levels:
        if level not in LEVELS:
            print(f"Invalid level: {level}. Valid options: {', '.join(LEVELS)}")
            exit(1)

    if args.sample:
        show_sample_output(levels)
    else:
        convert_to_json(
            levels,
            args.output,
            merge=args.merge,
            show_stats=not args.no_stats
        )
