"""
Image Agent - 4种风格闪卡图片生成

支持 4 种视觉风格：
1. Kawaii Pastel（可爱粉彩）
2. Minimalist Flat（扁平简约）
3. Manga Line Art（漫画线条）
4. Cozy Hand-drawn（温暖手绘）

每张图 6 个词（2x3 网格），每天 2 张图（12 词）
"""

import os
import json
from pathlib import Path
from typing import Any, Optional
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime

from .base import Agent, AgentResult, AgentStatus, ReviewCriteria


# 4 种风格的颜色配置
STYLE_COLORS = {
    1: {  # Kawaii Pastel
        "bg_top": "#FFE4EC",
        "bg_bottom": "#E8F4FD",
        "accent": "#FFB6C1",
        "text": "#2C3E50",
        "badge": "#FF69B4",
    },
    2: {  # Minimalist Flat
        "bg_top": "#FFFFFF",
        "bg_bottom": "#F8F9FA",
        "accent": "#4A90D9",
        "text": "#2C3E50",
        "badge": "#6C757D",
    },
    3: {  # Manga Line
        "bg_top": "#E8F4FD",
        "bg_bottom": "#D4EAF7",
        "accent": "#2C3E50",
        "text": "#1A1A1A",
        "badge": "#4A90D9",
    },
    4: {  # Cozy Hand-drawn
        "bg_top": "#FFF8E7",
        "bg_bottom": "#F5E6D3",
        "accent": "#8B7355",
        "text": "#5D4E37",
        "badge": "#CD853F",
    },
}

# 风格关键词
STYLE_KEYWORDS = {
    1: "Kawaii Japanese stationery aesthetic, Soft rounded shapes, Pastel color palette, Friendly and approachable, Cute decorative elements",
    2: "Flat design with simple geometric shapes, Modern Japanese minimalism, Clean typography, Uncluttered, breathing room",
    3: "Japanese manga/anime line art style, Black and white illustrations with simple shading, Clear action poses, Professional educational design",
    4: "Warm hand-drawn illustrations with soft colors, Cream/beige background, Cozy inviting Japanese aesthetic, Educational and friendly",
}


class ImageAgent(Agent):
    """
    图片专家 - 生成 4 种风格的闪卡图片

    输入: {
        theme: "Cooking Verbs",
        theme_jp: "料理の動詞",
        words: [...],  # 6 个词
        style: 1-4
    }

    输出: {
        card_images: [...],
        prompts: [...]  # 供 AI 生图使用的 prompt
    }
    """

    name = "ImageAgent"
    description = "生成4种风格的闪卡图片"

    def __init__(
        self,
        cards_dir: str = "output/cards",
        optimized_dir: str = "output/optimized",
        assets_dir: str = "assets",
        max_retries: int = 3,
        log_dir: str = "logs",
    ):
        super().__init__(max_retries=max_retries, log_dir=log_dir)
        self.cards_dir = Path(cards_dir)
        self.optimized_dir = Path(optimized_dir)
        self.assets_dir = Path(assets_dir)
        self.cards_dir.mkdir(parents=True, exist_ok=True)
        self.optimized_dir.mkdir(parents=True, exist_ok=True)

    def execute(self, input_data: Any, context: dict) -> AgentResult:
        """
        执行图片生成

        Args:
            input_data: {
                theme: "Cooking Verbs",
                theme_jp: "料理の動詞",
                words: [
                    {"word": "切る", "romaji": "kiru", "en": "cut", "illustration": "..."},
                    ...
                ],
                style: 1-4
            }

        Returns:
            AgentResult with {
                card_images: [path],
                prompts: [prompt_text]
            }
        """
        theme = input_data.get("theme", "Vocabulary")
        theme_jp = input_data.get("theme_jp", theme)
        words = input_data.get("words", [])
        style = input_data.get("style", 1)

        if not words:
            return AgentResult(
                status=AgentStatus.FAILED,
                error="No words provided"
            )

        self._logger.info(
            "Generating flashcard images",
            theme=theme,
            style=style,
            word_count=len(words)
        )

        try:
            # Step 1: 生成 AI 生图 Prompt
            image_prompt = self._generate_image_prompt(theme, theme_jp, words, style)

            # Step 2: 生成本地预览图（文字版，用于快速预览）
            card_image = self._generate_preview_card(theme, theme_jp, words, style)

            # 保存
            date = datetime.now().strftime("%Y%m%d")
            output_path = self.cards_dir / f"card_{date}_style{style}.png"
            card_image.save(output_path, "PNG", quality=95)

            self._logger.info(f"Card saved: {output_path}")

            return AgentResult(
                status=AgentStatus.SUCCESS,
                data={
                    "card_images": [str(output_path)],
                    "prompts": [image_prompt]
                },
                metadata={
                    "theme": theme,
                    "style": style,
                    "word_count": len(words)
                }
            )

        except Exception as e:
            self._logger.error(f"Image generation failed: {str(e)}")
            return AgentResult(
                status=AgentStatus.FAILED,
                error=f"Image generation failed: {str(e)}"
            )

    def _generate_illustration(self, word: dict, style: int, theme: str) -> str:
        """
        根据词的类型和风格，自动生成 illustration prompt

        Args:
            word: {"word": "切る", "romaji": "kiru", "en": "cut"}
            style: 1-4
            theme: "cooking"

        Returns:
            illustration prompt string
        """
        w = word.get("word", "")
        en = word.get("en", "").lower()

        # 风格关键词
        style_prefix = {
            1: "cute chibi",  # Kawaii
            2: "flat icon",    # Flat
            3: "illustration:", # Manga
            4: "hand-drawn",    # Hand-drawn
        }

        # 做饭相关词汇的 illustration 映射
        cooking_illustrations = {
            "切る": {"1": "cute chibi hands cutting vegetables on a wooden board", "2": "flat kitchen knife icon", "3": "hands cutting vegetables on board", "4": "hand-drawn kitchen scene with knife"},
            "煮る": {"1": "cute pot with happy steam puffs and hearts", "2": "flat cooking pot icon", "3": "pot boiling on stove", "4": "cozy pot with steam"},
            "焼く": {"1": "cute frying pan with smiling meat and stars", "2": "flat frying pan icon", "3": "frying pan with food", "4": "hand-drawn pan with sizzling food"},
            "混ぜる": {"1": "cute mixing bowl with swirling ingredients and hearts", "2": "flat mixing bowl icon", "3": "hands stirring bowl", "4": "hand-drawn mixing bowl"},
            "洗う": {"1": "cute hands with water splashes shaped like stars", "2": "flat water drops icon", "3": "hands washing under faucet", "4": "hand-drawn sink scene"},
            "盛る": {"1": "cute plate with food and decorative hearts", "2": "flat plate icon", "3": "plate with delicious food", "4": "hand-drawn plated food"},
            "炒める": {"1": "cute wok with steaming vegetables and sparkles", "2": "flat wok icon", "3": "wok with stir-fry", "4": "hand-drawn stir-fry scene"},
            "蒸す": {"1": "cute steamer basket with fluffy steam clouds", "2": "flat steamer icon", "3": "steamer basket with steam", "4": "hand-drawn steamer scene"},
            "揚げる": {"1": "cute tempura pieces with golden crispy texture", "2": "flat tempura icon", "3": "deep-frying tempura in oil", "4": "hand-drawn tempura scene"},
            "包丁": {"1": "cute chibi kitchen knife with sparkles", "2": "flat knife icon", "3": "sharp kitchen knife", "4": "hand-drawn kitchen knife"},
            "鍋": {"1": "cute pot with steam and cozy glow", "2": "flat pot icon", "3": "hot pot on table", "4": "hand-drawn cozy pot"},
            "食器": {"1": "cute stack of colorful dishes with hearts", "2": "flat dishes icon", "3": "stack of clean dishes", "4": "hand-drawn beautiful dishes"},
        }

        # 检查是否是做饭相关词汇
        if w in cooking_illustrations:
            return cooking_illustrations[w].get(str(style), cooking_illustrations[w]["1"])

        # 学习相关词汇
        study_illustrations = {
            "勉強": {"1": "cute chibi student with books and stars", "2": "flat book and pencil icon", "3": "student studying at desk", "4": "hand-drawn study scene"},
            "読む": {"1": "cute chibi book with heart eyes", "2": "flat open book icon", "3": "person reading a book", "4": "hand-drawn reading scene"},
            "書く": {"1": "cute chibi pencil with sparkles", "2": "flat pencil icon", "3": "hand writing on paper", "4": "hand-drawn writing scene"},
            "聞く": {"1": "cute chibi ear with music notes", "2": "flat ear icon", "3": "person listening with headphones", "4": "hand-drawn listening scene"},
            "覚える": {"1": "cute chibi brain with lightbulb", "2": "flat brain icon", "3": "brain with gears", "4": "hand-drawn memory scene"},
            "練習": {"1": "cute chibi character practicing with stars", "2": "flat practice icon", "3": "person practicing", "4": "hand-drawn practice scene"},
        }

        if w in study_illustrations:
            return study_illustrations[w].get(str(style), study_illustrations[w]["1"])

        # 旅行相关词汇
        travel_illustrations = {
            "旅行": {"1": "cute chibi suitcase with wings and hearts", "2": "flat suitcase icon", "3": "travel suitcase open", "4": "hand-drawn travel scene"},
            "飛ぶ": {"1": "cute chibi airplane with clouds", "2": "flat airplane icon", "3": "airplane flying in sky", "4": "hand-drawn airplane scene"},
            "泊まる": {"1": "cute chibi hotel with stars", "2": "flat hotel icon", "3": "cozy hotel building", "4": "hand-drawn hotel scene"},
            "予約": {"1": "cute chibi calendar with checkmark", "2": "flat calendar icon", "3": "reservation book", "4": "hand-drawn reservation scene"},
            "地図": {"1": "cute chibi map with location pin", "2": "flat map icon", "3": "person looking at map", "4": "hand-drawn map scene"},
            "切符": {"1": "cute chibi ticket with sparkles", "2": "flat ticket icon", "3": "train ticket", "4": "hand-drawn ticket scene"},
        }

        if w in travel_illustrations:
            return travel_illustrations[w].get(str(style), travel_illustrations[w]["1"])

        # 默认：根据 en 关键词猜测
        if "cut" in en or "slice" in en:
            return {"1": "cute chibi hands cutting something", "2": "flat knife icon", "3": "hands cutting", "4": "hand-drawn cutting scene"}.get(str(style), "cute chibi hands")
        elif "boil" in en:
            return {"1": "cute pot with steam puffs", "2": "flat pot icon", "3": "pot boiling", "4": "hand-drawn pot scene"}.get(str(style), "cute pot")
        elif "mix" in en or "stir" in en:
            return {"1": "cute mixing bowl with swirl", "2": "flat bowl icon", "3": "mixing bowl", "4": "hand-drawn bowl"}.get(str(style), "cute bowl")
        elif "wash" in en:
            return {"1": "cute hands with water splashes", "2": "flat water icon", "3": "hands washing", "4": "hand-drawn washing scene"}.get(str(style), "cute hands")
        elif "fly" in en:
            return {"1": "cute airplane with clouds", "2": "flat airplane icon", "3": "airplane flying", "4": "hand-drawn airplane"}.get(str(style), "cute airplane")

        # 默认 fallback
        return f"{style_prefix.get(style, 'cute')} {w} icon"

    def _generate_image_prompt(
        self,
        theme: str,
        theme_jp: str,
        words: list[dict],
        style: int
    ) -> str:
        """
        生成 AI 生图 Prompt

        根据 flashcard_generator.txt 的格式输出
        """
        style_layouts = {
            1: "Soft pastel background with cute decorative elements (hearts, stars, sparkles), Kawaii-style title banner, 2x3 grid, Each item: Japanese word, romaji, English, cute chibi-style illustration.",
            2: "Clean white or light pastel background, Simple geometric border, Title at top, 2x3 grid, Each item: Japanese word, romaji, English, flat icon illustration.",
            3: "Light blue gradient background, vertical list (3 items per column, 2 columns), Each item: Japanese word (large), romaji, English translation, illustration on right.",
            4: "Decorative border with leaves, stars, and theme-related objects, Title banner at top, 2x3 grid layout, Each item: number, Japanese word, romaji, English translation, and illustration.",
        }

        style_colors = {
            1: "soft pink, baby blue, mint green, lavender",
            2: "soft pastels, clean and modern",
            3: "light blue background, black line art, minimal gray shading",
            4: "warm beige, soft brown, gentle green, light orange",
        }

        # 构建词汇列表
        vocab_lines = []
        for i, w in enumerate(words, 1):
            word = w.get("word", "")
            romaji = w.get("romaji", "")
            en = w.get("en", "")
            # 自动生成 illustration（如果未提供）
            illustration = w.get("illustration", "") or self._generate_illustration(w, style, theme)

            vocab_lines.append(
                f"{i}. {word} ({romaji}) - {en} [{illustration}]"
            )

        vocab_items = "\n".join(vocab_lines)

        prompt = f"""Create a complete Japanese vocabulary learning card in portrait format (1080x1350px).

Theme: {theme} ({theme_jp})

Layout:

{style_layouts.get(style, style_layouts[1])}

6 vocabulary items in 2x3 grid.

Each item: Japanese word, romaji, English, illustration.

Bottom: @celalearningjapanese

Vocabulary items:

{vocab_items}

Style:

{STYLE_KEYWORDS.get(style, STYLE_KEYWORDS[1])}

Colors: {style_colors.get(style, style_colors[1])}"""

        return prompt

    def _generate_preview_card(
        self,
        theme: str,
        theme_jp: str,
        words: list[dict],
        style: int
    ) -> Image.Image:
        """
        生成本地预览图（文字版）

        实际生产中，图片由 AI 生成，这里生成带文字的预览用于快速预览
        """
        width, height = 1080, 1350
        colors = STYLE_COLORS.get(style, STYLE_COLORS[1])

        # 创建渐变背景
        img = Image.new("RGB", (width, height), colors["bg_top"])
        draw = ImageDraw.Draw(img)

        for y in range(height):
            ratio = y / height
            r = int(0xE8 + (0xD4 - 0xE8) * ratio)
            g = int(0xF4 + (0xEA - 0xE8) * ratio)
            b = int(0xFD + (0xF7 - 0xF8) * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        # 字体
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()

        # 标题
        title = f"{theme_jp}"
        subtitle = theme
        title_bbox = draw.textbbox((0, 0), title, font=font_large)
        title_x = (width - (title_bbox[2] - title_bbox[0])) // 2
        draw.text((title_x, 60), title, fill=colors["text"], font=font_large)

        subtitle_bbox = draw.textbbox((0, 0), subtitle, font=font_medium)
        subtitle_x = (width - (subtitle_bbox[2] - subtitle_bbox[0])) // 2
        draw.text((subtitle_x, 120), subtitle, fill=colors["accent"], font=font_medium)

        # 2x3 网格
        grid_start_y = 200
        cell_w = width // 3
        cell_h = 300

        for i, w in enumerate(words[:6]):
            row = i // 3
            col = i % 3
            x = col * cell_w + 40
            y = grid_start_y + row * cell_h

            word = w.get("word", "")
            romaji = w.get("romaji", "")
            en = w.get("en", "")

            # 卡片背景
            draw.rounded_rectangle(
                [(x - 10, y - 5), (x + 280, y + 120)],
                radius=15,
                fill=(255, 255, 255, 220)
            )

            # 词汇文字
            draw.text((x + 10, y + 10), word, fill=colors["text"], font=font_large)
            draw.text((x + 10, y + 70), f"({romaji})", fill=colors["accent"], font=font_small)
            draw.text((x + 10, y + 100), en, fill="#888888", font=font_small)

        # 底部账号名
        account = "@celalearningjapanese"
        account_bbox = draw.textbbox((0, 0), account, font=font_medium)
        account_x = (width - (account_bbox[2] - account_bbox[0])) // 2
        draw.text((account_x, height - 80), account, fill=colors["accent"], font=font_medium)

        # 风格标识
        style_names = {1: "Kawaii", 2: "Flat", 3: "Manga", 4: "Hand-drawn"}
        style_label = f"Style {style}: {style_names.get(style, 'Unknown')}"
        draw.text((20, height - 40), style_label, fill="#CCCCCC", font=font_small)

        return img

    def review(self, data: dict, criteria: list[str] = None) -> tuple[bool, str]:
        """审核图片结果"""
        card_images = data.get("card_images", [])

        if not card_images:
            return False, "No images generated"

        return True, f"{len(card_images)} image(s) generated"


# 便捷函数
def generate_flashcard_images(
    theme: str,
    theme_jp: str,
    words: list[dict],
    style: int = 1
) -> dict:
    """生成闪卡图片"""
    agent = ImageAgent()
    result = agent.run(
        input_data={
            "theme": theme,
            "theme_jp": theme_jp,
            "words": words,
            "style": style
        },
        context={}
    )
    if result.status == AgentStatus.SUCCESS:
        return result.data
    return {}
