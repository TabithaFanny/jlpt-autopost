"""
Step 2: 卡片生成（两步式工作流）
- Step 2a: Claude 生成详细 prompt
- Step 2b: NanoBanana/Gemini 生成图片
"""

import os
import json
from pathlib import Path
from PIL import Image
from datetime import datetime
from typing import Optional
from anthropic import Anthropic
from anthropic.types import TextBlock

# 导入图片生成服务抽象层
try:
    # 包内导入（python -m / import src.*）
    from .image_generator_service import create_image_generator
except ImportError:
    # 兼容脚本直跑（python src/step2_card_generation.py）
    from image_generator_service import create_image_generator


# ============ Prompt 生成系统提示词 ============
PROMPT_GENERATOR_SYSTEM = """你是一个专业的 AI 图片生成 prompt 工程师，擅长为日语学习卡片生成详细、精确的图片描述。

你的任务是：
1. 根据给定的单词列表和风格要求，生成一个完整的图片生成 prompt
2. Prompt 必须包含所有细节：尺寸、布局、颜色、风格、每个元素的位置
3. 为每个单词设计具体的插画描述（不能只说"illustration"，要描述具体画什么）
4. 确保 prompt 清晰、具体、可执行

输出格式：
- 直接输出完整的英文 prompt
- 不要使用 markdown 代码块
- 不要添加任何解释或注释
- **CRITICAL: Prompt 长度必须在 800-1400 字符之间（严格限制）**

关键要求：
1. 明确尺寸：1080x1350px (portrait format)
2. 详细布局：标题位置、网格排列、底部 logo
3. 具体插画：每个词都要有具体的视觉描述（但要简洁）
4. 风格统一：整体风格要一致
5. 颜色方案：明确的配色

**重要**：为了控制长度，请使用简洁的描述，避免冗余词汇。每个单词的插画描述控制在 15-20 词以内。"""


# ============ Prompt 生成用户提示词模板 ============
PROMPT_GENERATOR_USER_TEMPLATE = """Generate a detailed image generation prompt for a Japanese vocabulary learning card.

**Input Information:**

Style: {style_name}
Style Description: {style_description}
Theme: {theme_title}

Vocabulary (6 words):
{vocab_list}

**Requirements:**

1. Format: Portrait 1080x1350px
2. Layout:
   - Title at top with theme name
   - 6 vocabulary items in 2x3 grid
   - Each item: Japanese word + romaji + English translation + specific illustration
   - Bottom: logo/watermark
3. Style: {style_name}
4. For EACH vocabulary word, describe a SPECIFIC, CONCRETE illustration (not just "illustration" or "icon")

**Example of good illustration descriptions:**
- 切る (cut): "cute cartoon hands holding a knife, cutting a carrot on a wooden board"
- 煮る (boil): "adorable pot with steam rising, bubbles visible, kawaii face on pot"
- 焼く (grill): "cute frying pan with sizzling food, small sparkles around it"

Generate the complete prompt now (800-1200 characters):"""


# ============ 风格描述映射（用于 Prompt 生成）============
STYLE_DESCRIPTIONS = {
    "hand_drawn_warm": {
        "name": "Hand-drawn Warm Style",
        "description": "Warm hand-drawn aesthetic with sketch-like illustrations, organic lines, cream/beige background, decorative border, cozy learning atmosphere",
        "colors": "cream, beige, soft brown, warm orange, terracotta",
        "illustration_style": "hand-drawn sketch, organic lines, warm and friendly"
    },
    "anime_line_art": {
        "name": "Anime Line Art Style",
        "description": "Clean anime/manga line art, light blue gradient background, modern geometric layout, sharp clean lines, energetic but organized",
        "colors": "light blue, white, navy blue, cyan accents",
        "illustration_style": "anime/manga line art, clean sharp lines, minimal color"
    },
    "flat_minimal": {
        "name": "Flat Minimal Style",
        "description": "Modern flat design, geometric shapes, limited color palette, clean sans-serif typography, professional minimalist aesthetic",
        "colors": "white, soft pastels, 3-4 colors max, geometric",
        "illustration_style": "flat design icons, geometric shapes, simple and clean"
    },
    "kawaii_cute": {
        "name": "Kawaii Cute Style",
        "description": "Adorable kawaii Japanese aesthetic, soft pastel gradients, rounded shapes, chibi-style illustrations, playful decorative elements",
        "colors": "soft pink, baby blue, mint green, lavender, peach",
        "illustration_style": "kawaii chibi style, super cute, rounded shapes, big eyes"
    }
}


# ============ Prompt 生成器 ============
class DetailedPromptGenerator:
    """详细 Prompt 生成器（使用 Claude）"""

    def __init__(self, api_key: str = None, api_base: str = None):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self.api_base = api_base or os.environ.get("ANTHROPIC_BASE_URL", "https://api.minimaxi.com/anthropic")
        self.client = Anthropic(api_key=self.api_key, base_url=self.api_base)
        self.model_candidates = self._build_model_candidates()

    def _build_model_candidates(self) -> list[str]:
        """构建模型候选列表，优先使用环境变量配置。"""
        candidates = []

        configured_model = os.environ.get("ANTHROPIC_MODEL", "").strip()
        if configured_model:
            candidates.append(configured_model)

        for model in [
            "claude-sonnet-4-20250514",
            "claude-3-7-sonnet-20250219",
            "claude-3-5-sonnet-20241022",
        ]:
            if model not in candidates:
                candidates.append(model)

        return candidates

    def _format_vocab_list(self, cards_data: list[dict]) -> str:
        """格式化词汇列表"""
        lines = []
        for i, card in enumerate(cards_data, 1):
            word = card.get("word", "")
            kana = card.get("kana", "")
            english = card.get("english", "")
            chinese = card.get("chinese", "")
            lines.append(f"{i}. {word} ({kana}) - {english} / {chinese}")
        return "\n".join(lines)

    def generate_prompt(
        self,
        cards_data: list[dict],
        style: str = "hand_drawn_warm",
        theme: str = "general"
    ) -> str:
        """
        生成详细的图片生成 prompt

        Args:
            cards_data: 单词数据列表
            style: 风格名称
            theme: 主题

        Returns:
            详细的图片生成 prompt
        """
        # 获取风格描述
        style_config = STYLE_DESCRIPTIONS.get(style, STYLE_DESCRIPTIONS["hand_drawn_warm"])

        # 格式化词汇列表
        vocab_list = self._format_vocab_list(cards_data)

        # 主题标题
        theme_titles = {
            "cooking": "Cooking Verbs (料理の動詞)",
            "daily_life": "Daily Life (日常生活)",
            "emotions": "Emotions (感情表現)",
            "general": "JLPT Daily Practice (JLPT 每日一练)"
        }
        theme_title = theme_titles.get(theme, theme_titles["general"])

        # 构建用户提示词
        user_prompt = PROMPT_GENERATOR_USER_TEMPLATE.format(
            style_name=style_config["name"],
            style_description=style_config["description"],
            theme_title=theme_title,
            vocab_list=vocab_list
        )

        print(f"[INFO] Generating detailed prompt with Claude...")
        print(f"[INFO] Style: {style_config['name']}")
        print(f"[INFO] Theme: {theme_title}")

        # 调用 Claude API（支持候选模型降级）
        response = None
        last_error = None
        for model in self.model_candidates:
            try:
                print(f"[INFO] Trying prompt model: {model}")
                response = self.client.messages.create(
                    model=model,
                    max_tokens=2048,
                    system=PROMPT_GENERATOR_SYSTEM,
                    messages=[{"role": "user", "content": user_prompt}]
                )
                break
            except Exception as e:
                last_error = e
                print(f"[WARN] Prompt model failed ({model}): {e}")

        if response is None:
            print(f"[ERROR] Claude API call failed for all models: {last_error}")
            raise RuntimeError(f"Prompt generation failed for all models: {last_error}")

        # 调试信息
        print(f"[DEBUG] Response type: {type(response)}")
        print(f"[DEBUG] Response: {response}")

        # 检查 response.content
        if response.content is None:
            raise ValueError("Claude API returned None content")

        print(f"[DEBUG] Content type: {type(response.content)}")
        print(f"[DEBUG] Content length: {len(response.content)}")

        # 提取文本
        text_blocks = [block.text for block in response.content if isinstance(block, TextBlock)]
        detailed_prompt = text_blocks[0].strip() if text_blocks else ""

        # 去除可能的 markdown 代码块
        if detailed_prompt.startswith("```"):
            lines = detailed_prompt.split("\n")
            detailed_prompt = "\n".join(lines[1:-1])

        print(f"[OK] Generated prompt: {len(detailed_prompt)} chars")
        print(f"[PREVIEW] {detailed_prompt[:200]}...")

        # 验证长度
        if len(detailed_prompt) > 1400:
            print(f"[WARN] Prompt too long ({len(detailed_prompt)} chars), truncating to 1400...")
            detailed_prompt = detailed_prompt[:1400]
        elif len(detailed_prompt) < 800:
            print(f"[WARN] Prompt too short ({len(detailed_prompt)} chars)")

        return detailed_prompt

    def generate_and_save(
        self,
        cards_data: list[dict],
        style: str = "hand_drawn_warm",
        theme: str = "general",
        output_path: str = None
    ) -> tuple[str, str]:
        """
        生成 prompt 并保存到文件

        Returns:
            (prompt, file_path)
        """
        prompt = self.generate_prompt(cards_data, style, theme)

        # 保存到文件
        if output_path is None:
            output_dir = Path("output/prompts")
            output_dir.mkdir(parents=True, exist_ok=True)
            date = datetime.now().strftime("%Y-%m-%d")
            output_path = output_dir / f"prompt_{style}_{date}.txt"

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(prompt)

        print(f"[OK] Prompt saved: {output_path}")

        return prompt, str(output_path)


# ============ 风格模板定义（用于直接生成）============
STYLE_TEMPLATES = {
    "hand_drawn_warm": {
        "name": "手绘温暖风格",
        "description": "温暖手绘风格，适合日常学习场景",
        "prompt_template": """Create a warm hand-drawn style Japanese vocabulary learning card in 1080x1350 format.

**Layout Requirements:**
- Cream/beige background (#F5F0E8)
- Decorative hand-drawn border with subtle Japanese motifs
- Title at top: "{theme_title}" in elegant handwritten font
- 6 vocabulary items arranged in 2x3 grid
- Each item shows: Japanese word + romaji + English translation
- Small hand-drawn illustration for each word
- Bottom: "JLPT Daily | {date}" in small text

**Vocabulary to include:**
{vocab_list}

**Style:**
- Hand-drawn, sketch-like illustrations
- Warm color palette (browns, oranges, soft reds)
- Casual, friendly handwriting style
- Organic, imperfect lines (not too polished)
- Cozy learning atmosphere

**Important:**
- Complete card design in one image
- All text must be clearly readable
- Balanced composition
- No watermarks""",
        "accounts": ["hellowords_main", "jlpt_daily_warm"]
    },

    "anime_line_art": {
        "name": "动漫线稿风格",
        "description": "清爽动漫线稿，适合年轻学习者",
        "prompt_template": """Create a clean anime line art style Japanese vocabulary card in 1080x1350 format.

**Layout Requirements:**
- Light blue gradient background (#E8F4FD to #D4EAF7)
- Title at top: "{theme_title}" in modern sans-serif
- 6 vocabulary items in vertical list format
- Each item: Japanese (large) + romaji (small) + English (medium)
- Manga-style character illustrations on the right side
- Clean dividing lines between items
- Bottom: "JLPT Daily | {date}"

**Vocabulary to include:**
{vocab_list}

**Style:**
- Clean anime/manga line art
- Minimal color (mostly line work with light blue accents)
- Modern, geometric layout
- Professional typography
- Energetic but organized feel

**Important:**
- Complete card design in one image
- Sharp, clean lines
- Balanced text and illustration
- No watermarks""",
        "accounts": ["jlpt_anime", "moushin_japanese"]
    },

    "flat_minimal": {
        "name": "扁平简约风格",
        "description": "现代扁平设计，专业简洁",
        "prompt_template": """Create a minimal flat design Japanese vocabulary card in 1080x1350 format.

**Layout Requirements:**
- White/soft pastel background (#FAFAFA)
- Geometric border with rounded corners
- Title at top: "{theme_title}" in bold modern font
- 6 vocabulary items in 2x3 grid
- Each item: Japanese + romaji + English in clean hierarchy
- Simple flat icon/illustration for each word
- Color-coded by word type (noun/verb/adjective)
- Bottom: "JLPT Daily | {date}"

**Vocabulary to include:**
{vocab_list}

**Style:**
- Flat design with subtle shadows
- Limited color palette (3-4 colors max)
- Geometric shapes and icons
- Clean sans-serif typography
- Professional, modern aesthetic

**Important:**
- Complete card design in one image
- Perfect alignment and spacing
- Minimalist but not boring
- No watermarks""",
        "accounts": ["jlpt_pro", "japanese_minimal"]
    },

    "kawaii_cute": {
        "name": "可爱卡哇伊风格",
        "description": "可爱治愈风格，适合轻松学习",
        "prompt_template": """Create a kawaii cute style Japanese vocabulary card in 1080x1350 format.

**Layout Requirements:**
- Soft pastel gradient background (pink to lavender)
- Cute decorative elements (stars, hearts, clouds)
- Title at top: "{theme_title}" with cute font
- 6 vocabulary items in 2x3 grid
- Each item: Japanese + romaji + English
- Adorable chibi-style illustrations for each word
- Rounded corners and soft shapes everywhere
- Bottom: "JLPT Daily | {date}" with cute emoji

**Vocabulary to include:**
{vocab_list}

**Style:**
- Kawaii/cute Japanese aesthetic
- Soft pastel colors (pink, lavender, mint, peach)
- Rounded shapes and bubbly fonts
- Chibi/super-deformed character style
- Playful, encouraging atmosphere

**Important:**
- Complete card design in one image
- Cute but still readable
- Balanced cuteness (not overwhelming)
- No watermarks""",
        "accounts": ["kawaii_nihongo", "cute_jlpt"]
    }
}


# ============ 账号风格映射 ============
ACCOUNT_STYLE_MAP = {
    "hellowords_main": "hand_drawn_warm",
    "jlpt_daily_warm": "hand_drawn_warm",
    "jlpt_anime": "anime_line_art",
    "moushin_japanese": "anime_line_art",
    "jlpt_pro": "flat_minimal",
    "japanese_minimal": "flat_minimal",
    "kawaii_nihongo": "kawaii_cute",
    "cute_jlpt": "kawaii_cute",
}


# ============ 主题分类 (增强版 - 匹配词库 tags) ============
THEME_CATEGORIES = {
    # 主题名称: (显示标题, 风格建议, 配色方案)
    "cooking": ("料理动词 | Cooking Verbs", "kawaii_cute", "warm_orange"),
    "food": ("美食词汇 | Food Vocabulary", "kawaii_cute", "warm_orange"),
    "travel": ("旅行用语 | Travel Phrases", "anime_line_art", "blue"),
    "study": ("学习动词 | Study Verbs", "flat_minimal", "green"),
    "work": ("商务日语 | Business Japanese", "flat_minimal", "gray"),
    "health": ("健康日语 | Health Japanese", "hand_drawn_warm", "pink"),
    "nature": ("自然景观 | Nature", "anime_line_art", "green"),
    "emotion": ("情感表达 | Emotions", "kawaii_cute", "pink"),
    "social": ("社交日语 | Social Japanese", "hand_drawn_warm", "purple"),
    "time": ("时间日期 | Time & Date", "flat_minimal", "blue"),
    "location": ("地点方位 | Places & Directions", "anime_line_art", "brown"),
    "movement": ("动作动词 | Action Verbs", "anime_line_art", "red"),
    "money": ("金钱经济 | Money & Economy", "flat_minimal", "gold"),
    "shopping": ("购物日语 | Shopping Japanese", "kawaii_cute", "pink"),
    "abstract": ("抽象概念 | Abstract Concepts", "flat_minimal", "gray"),
    "society": ("社会政治 | Society & Politics", "anime_line_art", "blue"),
    "culture": ("文化艺术 | Culture & Arts", "hand_drawn_warm", "red"),
    "science": ("科学技术 | Science & Tech", "flat_minimal", "cyan"),
    "event": ("事件事故 | Events & Incidents", "anime_line_art", "orange"),
    "color": ("颜色词汇 | Color Vocabulary", "kawaii_cute", "rainbow"),
    "general": ("JLPT 每日一练 | JLPT Daily Practice", "hand_drawn_warm", "blue")
}

# 配色方案
COLOR_PALETTES = {
    "warm_orange": ["#FF9A56", "#FFE4B5", "#FFA07A", "#FFD700"],
    "blue": ["#87CEEB", "#4169E1", "#E8F4FD", "#1E90FF"],
    "green": ["#90EE90", "#228B22", "#98FB98", "#2E8B57"],
    "pink": ["#FFB6C1", "#FF69B4", "#FFC0CB", "#DB7093"],
    "purple": ["#DDA0DD", "#9370DB", "#E6E6FA", "#8A2BE2"],
    "gray": ["#D3D3D3", "#A9A9A9", "#808080", "#696969"],
    "gold": ["#FFD700", "#FFA500", "#FFE4B5", "#DAA520"],
    "red": ["#FF6347", "#DC143C", "#FFA07A", "#FF4500"],
    "cyan": ["#00CED1", "#20B2AA", "#E0FFFF", "#00FFFF"],
    "brown": ["#D2691E", "#8B4513", "#DEB887", "#F4A460"],
    "rainbow": ["#FF0000", "#FF7F00", "#FFFF00", "#00FF00", "#0000FF", "#8B00FF"],
    "blue_gradient": ["#E8F4FD", "#D4EAF7", "#B3D9F2", "#8AC4E8"]
}


# ============ 配置文件加载 ============
def load_api_config() -> dict:
    """从 config/api_config.json 加载配置"""
    config_path = Path(__file__).parent.parent / "config" / "api_config.json"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

# ============ 多词主题卡片生成器 ============
class ThematicCardGenerator:
    """多词主题卡片生成器（AI 完整生成）- 两步式工作流"""

    def __init__(
        self,
        api_key: str = None,
        service: str = None,  # 默认从配置文件读取
        output_dir: str = None,  # 默认从配置文件读取
        use_detailed_prompt: bool = None  # 默认从配置文件读取
    ):
        # 加载配置文件
        config = load_api_config()
        output_config = config.get("output", {})

        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self.service = service or output_config.get("provider", "nanobanana")
        self.use_detailed_prompt = use_detailed_prompt if use_detailed_prompt is not None else output_config.get("use_detailed_prompt", False)
        self.output_dir = Path(output_dir or output_config.get("base_dir", "output/thematic_cards"))
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 创建图片生成器实例（不传递 API key，让它自己从环境变量读取）
        self.image_generator = create_image_generator(self.service)

        # 创建 Prompt 生成器实例（如果启用）
        if self.use_detailed_prompt:
            if not self.api_key:
                raise ValueError("API key not set. Please set ANTHROPIC_API_KEY environment variable for detailed prompt generation.")
            self.prompt_generator = DetailedPromptGenerator(api_key=self.api_key)
            print(f"[INFO] Using two-step workflow: Claude prompt generation + {self.image_generator.get_service_name()} image generation")
        else:
            self.prompt_generator = None
            print(f"[INFO] Using direct image generation with {self.image_generator.get_service_name()}")

    def _format_vocab_list(self, cards_data: list[dict]) -> str:
        """格式化词汇列表为 prompt 文本"""
        lines = []
        for i, card in enumerate(cards_data, 1):
            word = card.get("word", "")
            kana = card.get("kana", "")
            english = card.get("english", "")
            chinese = card.get("chinese", "")
            lines.append(f"{i}. {word} ({kana}) - {english} / {chinese}")
        return "\n".join(lines)

    def _get_theme_title(self, cards_data: list[dict], theme: str = None) -> str:
        """获取主题标题"""
        if theme and theme in THEME_CATEGORIES:
            return THEME_CATEGORIES[theme][0]

        # 自动检测主题：从 cards_data 中提取最常见的主题
        theme_counts = {}
        for card in cards_data:
            card_theme = card.get("theme", "general")
            theme_counts[card_theme] = theme_counts.get(card_theme, 0) + 1

        if theme_counts:
            dominant_theme = max(theme_counts.items(), key=lambda x: x[1])[0]
            if dominant_theme in THEME_CATEGORIES:
                return THEME_CATEGORIES[dominant_theme][0]

        return THEME_CATEGORIES["general"][0]

    def _get_theme_config(self, cards_data: list[dict], theme: str = None) -> dict:
        """
        获取主题配置（标题、风格、配色）

        Returns:
            dict with keys: title, style, colors
        """
        if theme and theme in THEME_CATEGORIES:
            config = THEME_CATEGORIES[theme]
            return {
                "title": config[0],
                "style": config[1],
                "colors": COLOR_PALETTES.get(config[2], COLOR_PALETTES["blue"])
            }

        # 自动检测主题
        theme_counts = {}
        for card in cards_data:
            card_theme = card.get("theme", "general")
            theme_counts[card_theme] = theme_counts.get(card_theme, 0) + 1

        dominant_theme = "general"
        if theme_counts:
            dominant_theme = max(theme_counts.items(), key=lambda x: x[1])[0]

        if dominant_theme in THEME_CATEGORIES:
            config = THEME_CATEGORIES[dominant_theme]
            return {
                "title": config[0],
                "style": config[1],
                "colors": COLOR_PALETTES.get(config[2], COLOR_PALETTES["blue"])
            }

        return {
            "title": THEME_CATEGORIES["general"][0],
            "style": "hand_drawn_warm",
            "colors": COLOR_PALETTES["blue"]
        }

    def _get_pos_color_coding(self, cards_data: list[dict]) -> dict:
        """
        获取基于 POS 的颜色编码规则

        Returns:
            dict mapping POS tags to colors
        """
        return {
            "noun": "#4A90D9",        # Blue for nouns
            "verb": "#E74C3C",       # Red for verbs
            "transitive": "#C0392B", # Dark red for transitive
            "intransitive": "#E67E22", # Orange for intransitive
            "adjective": "#27AE60",  # Green for adjectives
            "adverb": "#9B59B6",     # Purple for adverbs
            "suru-verb": "#D35400",  # Dark orange for suru-verbs
            "counter": "#1ABC9C",    # Teal for counters
            "unknown": "#95A5A6"     # Gray for unknown
        }

    def _format_vocab_with_pos(self, cards_data: list[dict]) -> str:
        """格式化词汇列表：日语、假名、英语、罗马音"""
        lines = []

        for i, card in enumerate(cards_data, 1):
            word = card.get("word", "")
            kana = card.get("kana", "")
            english = card.get("english", "")
            # 生成罗马音
            romaji = self._to_romaji(kana) if kana else ""

            lines.append(f"{i}. {word} ({kana}) - {english} [{romaji}]")
        return "\n".join(lines)

    def _to_romaji(self, kana: str) -> str:
        """假名转罗马音"""
        if not kana:
            return ""

        # 拗音优先匹配
        combiners = {
            'きゃ': 'kya', 'きゅ': 'kyu', 'きょ': 'kyo',
            'しゃ': 'sha', 'しゅ': 'shu', 'しょ': 'sho',
            'ちゃ': 'cha', 'ちゅ': 'chu', 'ちょ': 'cho',
            'にゃ': 'nya', 'にゅ': 'nyu', 'にょ': 'nyo',
            'ひゃ': 'hya', 'ひゅ': 'hyu', 'ひょ': 'hyo',
            'みゃ': 'mya', 'みゅ': 'myu', 'みょ': 'myo',
            'りゃ': 'rya', 'りゅ': 'ryu', 'りょ': 'ryo',
            'ぎゃ': 'gya', 'ぎゅ': 'gyu', 'ぎょ': 'gyo',
            'じゃ': 'ja', 'じゅ': 'ju', 'じょ': 'jo',
            'びゃ': 'bya', 'びゅ': 'byu', 'びょ': 'byo',
            'ぴゃ': 'pya', 'ぴゅ': 'pyu', 'ぴょ': 'pyo',
            'くゃ': 'kya', 'くゅ': 'kyu', 'くょ': 'kyo',
            'ぐゃ': 'gya', 'ぐゅ': 'gyu', 'ぐょ': 'gyo',
            'づ': 'zu', 'ぢ': 'ji',
        }

        # 基本映射
        basic_map = {
            'あ': 'a', 'い': 'i', 'う': 'u', 'え': 'e', 'お': 'o',
            'か': 'ka', 'き': 'ki', 'く': 'ku', 'け': 'ke', 'こ': 'ko',
            'さ': 'sa', 'し': 'shi', 'す': 'su', 'せ': 'se', 'そ': 'so',
            'た': 'ta', 'ち': 'chi', 'つ': 'tsu', 'て': 'te', 'と': 'to',
            'な': 'na', 'に': 'ni', 'ぬ': 'nu', 'ね': 'ne', 'の': 'no',
            'は': 'ha', 'ひ': 'hi', 'ふ': 'fu', 'へ': 'he', 'ほ': 'ho',
            'ま': 'ma', 'み': 'mi', 'む': 'mu', 'め': 'me', 'も': 'mo',
            'や': 'ya', 'ゆ': 'yu', 'よ': 'yo',
            'ら': 'ra', 'り': 'ri', 'る': 'ru', 'れ': 're', 'ろ': 'ro',
            'わ': 'wa', 'を': 'wo', 'ん': 'n',
            'が': 'ga', 'ぎ': 'gi', 'ぐ': 'gu', 'げ': 'ge', 'ご': 'go',
            'ざ': 'za', 'じ': 'ji', 'ず': 'zu', 'ぜ': 'ze', 'ぞ': 'zo',
            'だ': 'da', 'で': 'de', 'ど': 'do',
            'ば': 'ba', 'び': 'bi', 'ぶ': 'bu', 'べ': 'be', 'ぼ': 'bo',
            'ぱ': 'pa', 'ぴ': 'pi', 'ぷ': 'pu', 'ぺ': 'pe', 'ぽ': 'po',
            'っ': '',
        }

        result = kana
        # 先替换拗音
        for k, v in combiners.items():
            result = result.replace(k, v)
        # 再替换基本音
        for k, v in basic_map.items():
            result = result.replace(k, v)
        # 处理长音 う -> ū
        result = result.replace('ū', 'uu').replace('ā', 'aa').replace('ī', 'ii').replace('ē', 'ee').replace('ō', 'oo')
        # 清理连续相同字符
        result = result.replace('ッ', '')

        return result

    def generate_card(
        self,
        cards_data: list[dict],
        style: str = None,  # 改为可选，自动从主题推断
        theme: str = None,   # 改为可选，自动从数据检测
        date: str = None
    ) -> Path:
        """
        生成多词主题卡片（增强版 - 自动主题检测）

        Args:
            cards_data: 单词数据列表（6-9个）
            style: 风格名称（可选，不指定则自动从主题推断）
            theme: 主题分类（可选，不指定则自动从数据检测）
            date: 日期字符串（可选）

        Returns:
            生成的图片路径
        """
        # 自动检测主题配置
        theme_config = self._get_theme_config(cards_data, theme)

        # 如果未指定风格，使用主题推断的风格
        if style is None:
            style = theme_config["style"]
            print(f"[INFO] Auto-detected style: {style}")

        if style not in STYLE_TEMPLATES:
            raise ValueError(f"Unknown style: {style}. Available: {list(STYLE_TEMPLATES.keys())}")

        if len(cards_data) < 6 or len(cards_data) > 9:
            print(f"[WARN] Recommended 6-9 words, got {len(cards_data)}")

        date = date or datetime.now().strftime("%Y-%m-%d")
        theme_title = theme_config["title"]
        theme_colors = theme_config["colors"]

        # 打印主题统计
        theme_counts = {}
        for card in cards_data:
            t = card.get("theme", "general")
            theme_counts[t] = theme_counts.get(t, 0) + 1

        print(f"[INFO] Generating thematic card:")
        print(f"       Style: {STYLE_TEMPLATES[style]['name']}")
        print(f"       Theme: {theme_title}")
        print(f"       Colors: {theme_colors[0]}")
        print(f"       Words: {len(cards_data)}")
        print(f"       Theme distribution: {theme_counts}")

        # Step 2a: 生成详细 prompt（如果启用）
        if self.use_detailed_prompt and self.prompt_generator:
            print(f"[INFO] Step 2a: Generating theme-enhanced prompt with Claude...")
            prompt = self.prompt_generator.generate_prompt(cards_data, style, theme)
            print(f"[OK] Detailed prompt generated: {len(prompt)} chars")
        else:
            # 使用简单模板（带 POS 信息）
            vocab_list = self._format_vocab_with_pos(cards_data)
            style_config = STYLE_TEMPLATES[style]
            prompt = style_config["prompt_template"].format(
                theme_title=theme_title,
                vocab_list=vocab_list,
                date=date
            )
            print(f"[INFO] Using template prompt: {len(prompt)} chars")

        # Step 2b: 调用图片生成 API
        print(f"[INFO] Step 2b: Generating image...")
        try:
            image = self._call_image_api(prompt)
        except Exception as e:
            print(f"[ERROR] Image generation failed: {e}")
            raise

        # 保存图片：格式为 4.13/cooking/图1.png
        # 日期格式化为 M.D，主题作为子目录，文件名用 图N 序号
        date_short = date[5:7].lstrip('0') + '.' + date[8:10].lstrip('0')  # 2026-04-13 -> 4.13
        theme_dir = theme if theme else 'general'
        output_theme_dir = self.output_dir / date_short / theme_dir
        output_theme_dir.mkdir(parents=True, exist_ok=True)

        # 统计已有文件数量，序号继续
        existing = list(output_theme_dir.glob('图*.png'))
        serial = len(existing) + 1
        output_filename = f"图{serial}.png"
        output_path = output_theme_dir / output_filename
        image.save(output_path, "PNG", quality=95)

        print(f"[OK] Thematic card generated: {output_path}")
        return output_path

    def generate_prompt_only(
        self,
        cards_data: list[dict],
        style: str = "hand_drawn_warm",
        theme: str = None,
        save_to_file: bool = True
    ) -> str:
        """
        只生成详细 prompt，不生成图片

        Args:
            cards_data: 单词数据列表
            style: 风格名称
            theme: 主题分类
            save_to_file: 是否保存到文件

        Returns:
            生成的 prompt 文本
        """
        if not self.use_detailed_prompt or not self.prompt_generator:
            raise ValueError("Detailed prompt generation is not enabled. Set use_detailed_prompt=True")

        print(f"[INFO] Generating prompt only (no image generation)...")

        prompt = self.prompt_generator.generate_prompt(cards_data, style, theme)

        if save_to_file:
            prompt_dir = Path("output/prompts")
            prompt_dir.mkdir(parents=True, exist_ok=True)
            date = datetime.now().strftime("%Y-%m-%d")
            prompt_path = prompt_dir / f"prompt_{style}_{date}.txt"

            with open(prompt_path, "w", encoding="utf-8") as f:
                f.write(prompt)

            print(f"[OK] Prompt saved: {prompt_path}")

        return prompt

    def generate_with_custom_prompt(
        self,
        custom_prompt: str,
        style: str = "hand_drawn_warm",
        date: str = None
    ) -> Path:
        """
        使用自定义 prompt 生成图片

        Args:
            custom_prompt: 自定义的图片生成 prompt
            style: 风格名称（用于文件命名）
            date: 日期字符串

        Returns:
            生成的图片路径
        """
        date = date or datetime.now().strftime("%Y-%m-%d")

        print(f"[INFO] Generating image with custom prompt...")
        print(f"[INFO] Prompt length: {len(custom_prompt)} chars")

        # 生成图片
        try:
            image = self._call_image_api(custom_prompt)
        except Exception as e:
            print(f"[ERROR] Image generation failed: {e}")
            raise

        # 保存图片
        output_filename = f"thematic_{style}_{date}_custom.png"
        output_path = self.output_dir / output_filename
        image.save(output_path, "PNG", quality=95)

        print(f"[OK] Thematic card generated: {output_path}")
        return output_path

    def _call_image_api(self, prompt: str) -> Image.Image:
        """调用图片生成 API（使用抽象层）"""
        print(f"[INFO] Generating image with {self.image_generator.get_service_name()}...")
        print(f"[INFO] Prompt length: {len(prompt)} chars")

        # 使用抽象层生成图片
        image = self.image_generator.generate_image(prompt, aspect_ratio="3:4")

        # 调整到目标尺寸
        if image.size != (1080, 1350):
            print(f"[INFO] Resizing from {image.size} to (1080, 1350)")
            image = image.resize((1080, 1350), Image.LANCZOS)

        return image

    def generate_for_account(
        self,
        cards_data: list[dict],
        account_name: str,
        theme: str = None,
        date: str = None
    ) -> Path:
        """
        根据账号名称自动选择风格并生成卡片

        Args:
            cards_data: 单词数据列表
            account_name: 账号名称
            theme: 主题分类（可选）
            date: 日期字符串（可选）

        Returns:
            生成的图片路径
        """
        # 查找账号对应的风格
        style = ACCOUNT_STYLE_MAP.get(account_name)

        if not style:
            print(f"[WARN] Unknown account: {account_name}, using default style")
            style = "hand_drawn_warm"

        print(f"[INFO] Account '{account_name}' → Style '{style}'")

        return self.generate_card(cards_data, style=style, theme=theme, date=date)

    def generate_all_styles(
        self,
        cards_data: list[dict],
        theme: str = None,
        date: str = None
    ) -> dict[str, Path]:
        """
        生成所有风格的卡片（用于测试对比）

        Returns:
            {style_name: image_path}
        """
        results = {}

        for style_name in STYLE_TEMPLATES.keys():
            try:
                path = self.generate_card(cards_data, style=style_name, theme=theme, date=date)
                results[style_name] = path
            except Exception as e:
                print(f"[ERROR] Failed to generate {style_name}: {e}")
                results[style_name] = None

        return results


# ============ 便捷入口 ============
def generate_thematic_card(
    cards_data: list[dict],
    style: str = "hand_drawn_warm",
    theme: str = None,
    date: str = None,
    api_key: str = None
) -> Path:
    """便捷入口：生成多词主题卡片"""
    generator = ThematicCardGenerator(api_key=api_key)
    return generator.generate_card(cards_data, style=style, theme=theme, date=date)


def generate_for_account(
    cards_data: list[dict],
    account_name: str,
    theme: str = None,
    date: str = None,
    api_key: str = None
) -> Path:
    """便捷入口：根据账号生成卡片"""
    generator = ThematicCardGenerator(api_key=api_key)
    return generator.generate_for_account(cards_data, account_name, theme=theme, date=date)


def generate_detailed_prompt(
    cards_data: list[dict],
    style: str = "hand_drawn_warm",
    theme: str = "general",
    api_key: str = None
) -> str:
    """便捷入口：生成详细 prompt"""
    generator = DetailedPromptGenerator(api_key=api_key)
    return generator.generate_prompt(cards_data, style, theme)


if __name__ == "__main__":
    # 测试数据
    test_cards = [
        {"word": "切る", "kana": "きる", "english": "cut", "chinese": "切"},
        {"word": "煮る", "kana": "にる", "english": "boil", "chinese": "煮"},
        {"word": "焼く", "kana": "やく", "english": "grill", "chinese": "烤"},
        {"word": "混ぜる", "kana": "まぜる", "english": "mix", "chinese": "混合"},
        {"word": "洗う", "kana": "あらう", "english": "wash", "chinese": "洗"},
        {"word": "盛る", "kana": "もる", "english": "serve", "chinese": "盛"},
    ]

    print("Card Generation Module Loaded (Step 2)")
    print("\nAvailable styles:")
    for style_key, style_config in STYLE_TEMPLATES.items():
        print(f"  - {style_key}: {style_config['name']}")

    print("\nAvailable functions:")
    print("  - generate_thematic_card(cards_data, style, theme, date)")
    print("  - generate_for_account(cards_data, account_name, theme, date)")
    print("  - generate_detailed_prompt(cards_data, style, theme)")

    # 如果有 API key，可以测试生成
    if os.environ.get("ANTHROPIC_API_KEY"):
        print("\n[TEST] Generating sample card...")
        try:
            generator = ThematicCardGenerator()
            path = generator.generate_card(test_cards, style="hand_drawn_warm", theme="cooking")
            print(f"[OK] Test card saved: {path}")
        except Exception as e:
            print(f"[ERROR] Test failed: {e}")
