"""
US-005: Logo 和 Hashtag 叠加
US-006: 生成引流图
US-007: 生成小红书文案
"""

import json
import os
import random
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


# ============ US-005: Logo + Hashtag 叠加 (增强版) ============

# Theme-specific hashtags
THEME_HASHTAGS = {
    "food": ["#日语美食", "#日本料理", "# JLPT食物", "# CookingJapanese", "#和食", "#JapaneseFood",
             "#JLPTcook", "#料理日本語", "#foodporn", "#JapaneseCuisine"],
    "travel": ["#日语旅行", "#日本旅游", "#东京大阪", "#TravelJapan", "#日本旅游攻略",
               "#日语之旅", "#JapanTrip", "#日本自由行", "#日语学习"],
    "study": ["#日语学习", "#JLPT备考", "#日本語勉強", "#StudyJapanese", "#能力考",
              "#日语干货", "#JapaneseJLPT", "#学习打卡", "#日语N1"],
    "work": ["#商务日语", "#日企工作", "#日本职场", "#BusinessJapanese", "#JapanJob",
             "#日语工作", "#JapaneseBusiness", "#就职日语"],
    "nature": ["#日本自然", "#富士山", "#日本风景", "#NatureJapan", "#日本の自然",
               "#日本四季", "#JapaneseNature", "#风景摄影"],
    "emotion": ["#日语情感", "#日本语感情", "#EmotionJapanese", "#感情表现",
                "#日语心情", "#JapaneseFeelings", "#情感日语"],
    "social": ["#日语社交", "#日本生活", "#LifeInJapan", "#在日本的日子",
               "#日语日常", "#JapaneseLife", "#日本文化"],
    "health": ["#健康日语", "#日本医疗", "#HealthJapanese", "#日语保健",
               "#JapaneseHealth", "#运动日语"],
    "shopping": ["#日本购物", "#日语购物", "#ShoppingJapan", "#日本买买买",
                 "#日语买买买", "#JapaneseShopping", "#购物日语"],
    "money": ["#经济日语", "#日本经济", "#MoneyJapanese", "#日语理财",
              "#JapaneseEconomy", "#金钱日语"],
    "time": ["#时间日语", "#日期日语", "#TimeJapanese", "#时刻表",
             "#日语时间", "#JapaneseTime", "#日期表达"],
    "location": ["#地点日语", "#场所日语", "#LocationJapanese", "#日语场所",
                 "#JapanesePlaces", "#方向日语"],
    "movement": ["#动作日语", "#日语动词", "#MovementJapanese", "#日语动作",
                 "#JapaneseVerbs", "#行为日语"],
    "communication": ["#日语会话", "#日语口语", "#CommunicationJapanese", "#日语表达",
                      "#JapaneseConversation", "#口语日语"],
    "abstract": ["#抽象日语", "#概念日语", "#AbstractJapanese", "#日语哲理",
                 "#JapaneseConcept", "#思维日语"],
    "society": ["#社会日语", "#日本社会", "#SocietyJapanese", "#日语社会",
                "#JapaneseSociety", "#文化日语"],
    "culture": ["#日本文化", "#日语文化", "#CultureJapan", "#和风",
               "#JapaneseCulture", "#日本艺术", "#伝統文化"],
    "science": ["#科技日语", "#IT日语", "#ScienceJapanese", "#日语科技",
                "#JapaneseTech", "#技术日语"],
    "event": ["#事件日语", "#事故日语", "#EventJapanese", "#日语事件",
              "#JapaneseNews", "#新闻日语"],
    "color": ["#颜色日语", "#色彩日语", "#ColorJapanese", "#日语颜色",
              "#JapaneseColors", "#色彩语"],
    "general": ["#JLPT", "#Japanese", "#LearnJapanese", "#日本語", "#日语学习",
                "#JapaneseLearning", "#JLPT日本語", "#Japan", "#在日本", "#日语"]
}

# Default hashtags
DEFAULT_HASHTAGS = THEME_HASHTAGS["general"]


class ContentOptimizer:
    """内容优化器（Logo + Hashtag 叠加）增强版"""

    def __init__(
        self,
        logo_path: str = "assets/logo.png",
        hashtag_path: str = "assets/hashtags.txt",
        output_dir: str = "output/optimized"
    ):
        self.logo_path = Path(logo_path)
        self.hashtag_path = Path(hashtag_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self._load_hashtags()

    def _load_hashtags(self):
        """加载 hashtag 库"""
        if not self.hashtag_path.exists():
            self.hashtags = DEFAULT_HASHTAGS
            print(f"[WARN] Hashtag file not found, using theme-based defaults")
            return

        with open(self.hashtag_path, "r", encoding="utf-8") as f:
            self.hashtags = [line.strip() for line in f if line.strip()]

        print(f"[OK] Loaded {len(self.hashtags)} hashtags")

    def _load_logo(self) -> Image.Image:
        """加载 Logo"""
        if not self.logo_path.exists():
            print(f"[WARN] Logo not found: {self.logo_path}")
            return None

        logo = Image.open(self.logo_path)
        if logo.mode != "RGBA":
            logo = logo.convert("RGBA")
        return logo

    def get_theme_hashtags(self, cards_data: list[dict] = None, count: int = 8) -> str:
        """
        根据单词主题获取相关 hashtags

        Args:
            cards_data: 单词数据列表（用于检测主题）
            count: 返回 hashtag 数量

        Returns:
            格式化的 hashtag 字符串
        """
        if cards_data:
            # 统计主题分布
            theme_counts = {}
            for card in cards_data:
                theme = card.get("theme", "general")
                theme_counts[theme] = theme_counts.get(theme, 0) + 1

            # 收集各主题的 hashtags
            selected_tags = []
            for theme, count_in_list in sorted(theme_counts.items(), key=lambda x: x[1], reverse=True):
                if theme in THEME_HASHTAGS:
                    # 从该主题取 2-3 个 hashtag
                    tags = THEME_HASHTAGS[theme][:3]
                    for tag in tags:
                        if tag not in selected_tags:
                            selected_tags.append(tag)

            # 如果不够，用 general 补充
            for tag in THEME_HASHTAGS["general"]:
                if len(selected_tags) >= count:
                    break
                if tag not in selected_tags:
                    selected_tags.append(tag)

            return " ".join(selected_tags[:count])
        else:
            # 无数据时随机选择
            return " ".join(random.sample(self.hashtags, min(count, len(self.hashtags))))

    def get_random_hashtag(self) -> str:
        """获取随机 hashtag"""
        return random.choice(self.hashtags)

    def get_rotating_hashtags(self, count: int = 3, cards_data: list[dict] = None) -> list[str]:
        """
        获取轮换 hashtag 组合

        Args:
            count: 返回组合数量
            cards_data: 单词数据（用于主题匹配）

        Returns:
            hashtag 列表
        """
        if cards_data:
            theme_str = self.get_theme_hashtags(cards_data, count)
            return theme_str.split()
        else:
            selected = random.sample(self.hashtags, min(count, len(self.hashtags)))
            return selected

    def overlay_logo(
        self,
        card_path: Path,
        output_path: Path = None,
        position: str = "bottom-right",
        logo_size: tuple = (100, 100),
        opacity: float = 0.9,
        margin: int = 20
    ) -> Path:
        """
        在卡片上叠加 Logo（支持多种位置和透明度）

        Args:
            card_path: 原始卡片路径
            output_path: 输出路径（可选）
            position: Logo 位置 ("top-left" | "top-right" | "bottom-left" | "bottom-right")
            logo_size: Logo 尺寸 (width, height)
            opacity: 透明度 (0.0-1.0)
            margin: 边距（像素）

        Returns:
            输出路径
        """
        card = Image.open(card_path)
        logo = self._load_logo()

        if logo is None:
            print(f"[WARN] Skipping logo overlay (logo file not found)")
            # 即使 logo 不存在也保存到 output_path，保持流程一致
            if output_path is None:
                output_path = self.output_dir / card_path.name
            card.save(output_path, "PNG")
            return output_path

        # 调整 Logo 尺寸
        logo = logo.resize(logo_size, Image.LANCZOS)

        # 调整透明度
        if opacity < 1.0:
            # 创建一个新的 alpha 通道
            alpha = logo.split()[3]  # 获取原始 alpha 通道
            alpha = alpha.point(lambda p: int(p * opacity))
            logo.putalpha(alpha)

        # 计算位置
        card_w, card_h = card.size
        logo_w, logo_h = logo.size

        if position == "top-left":
            x, y = margin, margin
        elif position == "top-right":
            x, y = card_w - logo_w - margin, margin
        elif position == "bottom-left":
            x, y = margin, card_h - logo_h - margin
        elif position == "bottom-right":
            x, y = card_w - logo_w - margin, card_h - logo_h - margin
        else:
            print(f"[WARN] Unknown position '{position}', using bottom-right")
            x, y = card_w - logo_w - margin, card_h - logo_h - margin

        # 如果卡片不是 RGBA，转一下
        if card.mode != "RGBA":
            card = card.convert("RGBA")

        # 叠加 Logo（使用 alpha 通道作为 mask）
        card.paste(logo, (x, y), logo)
        card = card.convert("RGB")  # 转回 RGB 保存

        if output_path is None:
            output_path = self.output_dir / card_path.name

        card.save(output_path, "PNG")
        print(f"[OK] Logo overlaid at {position}: {output_path}")
        return output_path

    def overlay_hashtag(self, card_path: Path, hashtag: str = None, output_path: Path = None) -> Path:
        """
        在卡片上叠加 hashtag（右下角）

        Args:
            card_path: 卡片路径
            hashtag: hashtag 文本（可选）
            output_path: 输出路径（可选）

        Returns:
            输出路径
        """
        card = Image.open(card_path)
        draw = ImageDraw.Draw(card)

        # 获取字体
        font_paths = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
        font = ImageFont.load_default()
        for fp in font_paths:
            try:
                font = ImageFont.truetype(fp, 24)
                break
            except Exception:
                continue

        hashtag = hashtag or self.get_random_hashtag()

        # 右下角位置（已在 US-004 留白 120x120）
        text_bbox = draw.textbbox((0, 0), hashtag, font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]

        x = card.width - text_w - 30
        y = card.height - text_h - 30

        # 半透明背景
        bg_box = [(x - 10, y - 5), (x + text_w + 10, y + text_h + 5)]
        draw.rectangle(bg_box, fill=(255, 255, 255, 180))

        draw.text((x, y), hashtag, fill=(100, 100, 100), font=font)

        if output_path is None:
            output_path = self.output_dir / card_path.name

        card.save(output_path, "PNG")
        print(f"[OK] Hashtag overlaid: {output_path}")
        return output_path

    def optimize_card(
        self,
        card_path: Path,
        logo_position: str = "bottom-right",
        logo_size: tuple = (100, 100),
        logo_opacity: float = 0.9,
        add_hashtag: bool = False
    ) -> Path:
        """
        优化单张卡片（Logo + 可选 Hashtag）

        Args:
            card_path: 原始卡片路径
            logo_position: Logo 位置
            logo_size: Logo 尺寸
            logo_opacity: Logo 透明度
            add_hashtag: 是否添加 hashtag

        Returns:
            优化后的卡片路径
        """
        word_id = card_path.stem
        output_path = self.output_dir / f"{word_id}_opt.png"

        # 叠加 Logo
        self.overlay_logo(
            card_path,
            output_path,
            position=logo_position,
            logo_size=logo_size,
            opacity=logo_opacity
        )

        # 可选：叠加 Hashtag
        if add_hashtag:
            hashtag = self.get_random_hashtag()
            self.overlay_hashtag(output_path, hashtag, output_path)

        return output_path

    def optimize_all_cards(self, card_paths: list[Path]) -> list[Path]:
        """批量优化卡片"""
        optimized = []
        for path in card_paths:
            try:
                opt_path = self.optimize_card(path)
                optimized.append(opt_path)
            except Exception as e:
                print(f"[ERROR] Failed to optimize {path}: {e}")
                continue
        return optimized


# ============ US-006: 生成引流图 (增强版) ============

# Theme-based color schemes for lead cards
THEME_LEAD_COLORS = {
    "food": (["#FFF5E6", "#FFE4C4", "#FFDAB9"], "#FF8C00"),  # Warm orange
    "travel": (["#E6F3FF", "#B3D9F2", "#8AC4E8"], "#1E90FF"),  # Travel blue
    "study": (["#E8F5E9", "#C8E6C9", "#A5D6A7"], "#2E7D32"),    # Study green
    "work": (["#F5F5F5", "#E0E0E0", "#BDBDBD"], "#424242"),    # Professional gray
    "nature": (["#E8F5E9", "#C8E6C9", "#90EE90"], "#228B22"),  # Nature green
    "emotion": (["#FCE4EC", "#F8BBD9", "#F48FB1"], "#E91E63"), # Emotional pink
    "social": (["#F3E5F5", "#E1BEE7", "#CE93D8"], "#9C27B0"), # Social purple
    "health": (["#E3F2FD", "#BBDEFB", "#90CAF9"], "#2196F3"), # Health blue
    "general": (["#E8F4FD", "#D4EAF7", "#B3D9F2"], "#4A90D9")  # Default blue
}

# Theme-based titles for lead cards
THEME_LEAD_TITLES = {
    "food": "🍳 每日美食日语",
    "travel": "✈️ 每日旅行日语",
    "study": "📚 每日学习日语",
    "work": "💼 每日商务日语",
    "nature": "🌿 每日自然日语",
    "emotion": "💗 每日情感日语",
    "social": "👥 每日社交日语",
    "health": "💊 每日健康日语",
    "shopping": "🛍️ 每日购物日语",
    "money": "💰 每日经济日语",
    "time": "⏰ 每日时间日语",
    "location": "📍 每日地点日语",
    "movement": "🏃 每日动作日语",
    "communication": "💬 每日会话日语",
    "abstract": "💡 每日概念日语",
    "society": "🏛️ 每日社会日语",
    "culture": "🎎 每日文化日语",
    "science": "🔬 每日科技日语",
    "event": "📢 每日事件日语",
    "color": "🎨 每日颜色日语",
    "general": "📖 JLPT 每日一练"
}


class LeadCardGenerator:
    """引流图生成器（增强版）"""

    def __init__(self, baoyu_api_key: str = None):
        self.baoyu_key = baoyu_api_key
        self.output_dir = Path("output/optimized")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _detect_dominant_theme(self, cards_data: list[dict]) -> str:
        """检测主要主题"""
        theme_counts = {}
        for card in cards_data:
            theme = card.get("theme", "general")
            theme_counts[theme] = theme_counts.get(theme, 0) + 1

        if theme_counts:
            return max(theme_counts.items(), key=lambda x: x[1])[0]
        return "general"

    def _get_theme_colors(self, theme: str) -> tuple:
        """获取主题配色"""
        if theme in THEME_LEAD_COLORS:
            return THEME_LEAD_COLORS[theme]
        return THEME_LEAD_COLORS["general"]

    def _get_theme_title(self, theme: str) -> str:
        """获取主题标题"""
        if theme in THEME_LEAD_TITLES:
            return THEME_LEAD_TITLES[theme]
        return THEME_LEAD_TITLES["general"]

    def generate_lead_image(self, cards_data: list[dict], date: str = None, theme: str = None) -> Path:
        """
        生成引流图（增强版）

        Args:
            cards_data: 今日单词的闪卡数据
            date: 日期字符串
            theme: 主题分类（可选，自动检测）

        Returns:
            引流图路径
        """
        date = date or datetime.now().strftime("%Y-%m-%d")
        output_path = self.output_dir / f"lead_card_{date}.png"

        # 自动检测主题
        if theme is None:
            theme = self._detect_dominant_theme(cards_data)

        print(f"[INFO] Generating lead card with theme: {theme}")

        # 创建引流图
        img = self._create_lead_card(cards_data, date, theme)
        img.save(output_path, "PNG", quality=95)

        print(f"[OK] Lead card generated: {output_path}")
        return output_path

    def _create_lead_card(self, cards_data: list[dict], date: str, theme: str = "general") -> Image.Image:
        """创建引流图（增强版 - 主题驱动）"""
        width, height = 1080, 1350

        # 获取主题配色
        colors, accent_color = self._get_theme_colors(theme)
        title = self._get_theme_title(theme)

        # 创建渐变背景
        img = Image.new("RGB", (width, height), colors[0])
        draw = ImageDraw.Draw(img)

        # 手动渐变
        for y in range(height):
            ratio = y / height
            if ratio < 0.33:
                t = ratio * 3
                r = int(colors[0][1:3], 16) + int((int(colors[1][1:3], 16) - int(colors[0][1:3], 16)) * t)
                g = int(colors[0][3:5], 16) + int((int(colors[1][3:5], 16) - int(colors[0][3:5], 16)) * t)
                b = int(colors[0][5:7], 16) + int((int(colors[1][5:7], 16) - int(colors[0][5:7], 16)) * t)
            elif ratio < 0.66:
                t = (ratio - 0.33) * 3
                r = int(colors[1][1:3], 16) + int((int(colors[2][1:3], 16) - int(colors[1][1:3], 16)) * t)
                g = int(colors[1][3:5], 16) + int((int(colors[2][3:5], 16) - int(colors[1][3:5], 16)) * t)
                b = int(colors[1][5:7], 16) + int((int(colors[2][5:7], 16) - int(colors[1][5:7], 16)) * t)
            else:
                t = (ratio - 0.66) * 3
                r = int(colors[2][1:3], 16)
                g = int(colors[2][3:5], 16)
                b = int(colors[2][5:7], 16)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        # 字体
        try:
            font_large = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 48)
            font_medium = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 36)
            font_small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 24)
        except Exception:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
            font_small = ImageFont.load_default()

        # 主题标题
        title_bbox = draw.textbbox((0, 0), title, font=font_large)
        title_x = (width - (title_bbox[2] - title_bbox[0])) // 2
        draw.text((title_x, 60), title, fill=accent_color, font=font_large)

        # 单词网格（2行3列）
        words = [c.get("word", "") for c in cards_data[:6]]
        kanas = [c.get("kana", "") for c in cards_data[:6]]

        grid_start_y = 200
        cell_w = width // 3
        cell_h = 320

        for i, (word, kana) in enumerate(zip(words, kanas)):
            row = i // 3
            col = i % 3
            x = col * cell_w + cell_w // 2 - 80
            y = grid_start_y + row * cell_h

            # 日语词
            draw.text((x, y), word, fill="#2C3E50", font=font_medium)
            # 假名
            draw.text((x, y + 50), f"({kana})", fill="#666666", font=font_small)

        # 底部 CTA
        cta_text = "👉 关注 @jlpt_daily 每日学习"
        cta_bbox = draw.textbbox((0, 0), cta_text, font=font_medium)
        cta_x = (width - (cta_bbox[2] - cta_bbox[0])) // 2
        draw.text((cta_x, height - 180), cta_text, fill=accent_color, font=font_medium)

        # 底部日期
        date_text = f"JLPT Daily | {date}"
        date_bbox = draw.textbbox((0, 0), date_text, font=font_small)
        date_x = (width - (date_bbox[2] - date_bbox[0])) // 2
        draw.text((date_x, height - 100), date_text, fill="#888888", font=font_small)

        return img


# ============ US-007: 生成小红书文案 (增强版) ============

# Theme-based copy prompts
THEME_COPY_PROMPTS = {
    "food": {
        "emoji": "🍳🍜🍱",
        "hook": "今天吃什么呢？来学学日语美食词汇吧！",
        "style": "美食博主风格，亲切诱人，让人食欲大开"
    },
    "travel": {
        "emoji": "✈️🗾🏯",
        "hook": "想去日本旅行？先学会这些必备词汇！",
        "style": "旅行博主风格，充满探索欲和期待感"
    },
    "study": {
        "emoji": "📚✏️🎓",
        "hook": "JLPT 备考ing！这些词汇一定要记住！",
        "style": "学霸风格，积极向上，干货满满"
    },
    "work": {
        "emoji": "💼📊💻",
        "hook": "日企上班族的日语进阶词汇！",
        "style": "职场博主风格，专业有格调"
    },
    "emotion": {
        "emoji": "💗😊😢",
        "hook": "用日语表达你的心情！情感词汇收藏~",
        "style": "情感博主风格，温暖治愈"
    },
    "nature": {
        "emoji": "🌸🍁🏔️",
        "hook": "日本四季之美，用日语怎么说？",
        "style": "文艺风格，优美抒情"
    },
    "general": {
        "emoji": "📖✨💪",
        "hook": "每日JLPT词汇打卡，一起进步！",
        "style": "励志风格，积极向上"
    }
}

XHS_COPY_SYSTEM = """你是一个精通小红书运营的日语教学专家。你擅长写爆款文案，熟悉小红书用户的喜好。

要求：
1. 输出 JSON 格式
2. title: 20字以内，带 emoji，与主题相关
3. body: 200-300字，多段 emoji，内容生动有感染力，结合主题场景
4. hashtags: 15-20个相关话题标签，涵盖JLPT、主题、情感等

## 主题参考
每个主题有自己的风格和切入点，请结合输入的 words 分析其主题，并使用对应的风格。

仅输出 JSON，不要其他内容。"""

XHS_COPY_USER_TEMPLATE = """为以下 JLPT 单词生成小红书推广文案：

{words}

## 主题信息
- 主要主题: {primary_theme}
- 主题风格: {theme_style}
- 主题钩子: {theme_hook}
- JLPT 级别: {level}
- 词性分布: {pos_distribution}

## 输出格式
{{
  "title": "标题（20字内emoji，与主题相关）",
  "body": "正文内容（200-300字多段emoji，结合主题场景和词性记忆技巧）",
  "hashtags": ["#标签1", "#标签2", ...] (15-20个相关话题)
}}

## 记忆技巧参考
{memory_tips}

仅输出 JSON。"""


class XHSCopyGenerator:
    """小红书文案生成器（增强版）"""

    def __init__(self, api_key: str):
        from anthropic import Anthropic
        from anthropic.types import TextBlock
        self.client = Anthropic(api_key=api_key)
        self.TextBlock = TextBlock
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

    def _build_fallback_copy(
        self,
        cards_data: list[dict],
        level: str,
        theme: str,
        theme_config: dict,
    ) -> dict:
        """在 Claude 全部不可用时，返回可发布的兜底文案。"""
        words = [f"{c.get('word', '')}（{c.get('kana', '')}）" for c in cards_data if c.get("word")]
        words_text = "、".join(words[:8]) if words else "今日词汇"

        theme_tags = THEME_HASHTAGS.get(theme, DEFAULT_HASHTAGS)
        merged_tags = theme_tags + [t for t in DEFAULT_HASHTAGS if t not in theme_tags]

        return {
            "title": f"📘 JLPT{level} 词汇打卡",
            "body": (
                f"{theme_config['hook']}\n\n"
                f"今日学习词汇：{words_text}\n\n"
                "记忆顺序建议：先读假名 -> 联想场景 -> 用中文复述含义。\n"
                "收藏这条，明天继续打卡。"
            ),
            "hashtags": merged_tags[:15],
            "theme": theme,
            "level": level,
            "fallback": True,
        }

    def _detect_primary_theme(self, cards_data: list[dict]) -> str:
        """检测主要主题"""
        theme_counts = {}
        for card in cards_data:
            theme = card.get("theme", "general")
            theme_counts[theme] = theme_counts.get(theme, 0) + 1

        if theme_counts:
            return max(theme_counts.items(), key=lambda x: x[1])[0]
        return "general"

    def _get_theme_config(self, theme: str) -> dict:
        """获取主题配置"""
        if theme in THEME_COPY_PROMPTS:
            return THEME_COPY_PROMPTS[theme]
        return THEME_COPY_PROMPTS["general"]

    def _analyze_pos_distribution(self, cards_data: list[dict]) -> str:
        """分析词性分布"""
        pos_counts = {}
        for card in cards_data:
            tags = card.get("tags", [])
            for tag in tags[:1]:
                pos_counts[tag] = pos_counts.get(tag, 0) + 1

        return ", ".join([f"{k}({v})" for k, v in pos_counts.items()])

    def _generate_memory_tips(self, cards_data: list[dict]) -> str:
        """生成记忆技巧提示"""
        tips = []
        for card in cards_data[:3]:  # 只取前3个
            word = card.get("word", "")
            tags = card.get("tags", [])
            theme = card.get("theme", "general")

            tip = f"- {word}: "
            if "verb" in tags:
                tip += "记住动作场景，想象执行这个动作"
            elif "noun" in tags:
                tip += "联想具体物品，看汉字想实物"
            elif "adjective" in tags:
                tip += "描述物品性质，状态词"
            elif "suru-verb" in tags:
                tip += "する前接名词，如" + word.replace("する", "") + "＋する"
            else:
                tip += f"属于{theme}主题，联系主题记忆"

            tips.append(tip)

        return "\n".join(tips) if tips else "结合词性和主题联想记忆"

    def generate(self, cards_data: list[dict], level: str = "N1", theme: str = None) -> dict:
        """
        生成小红书文案（增强版）

        Args:
            cards_data: 单词数据
            level: JLPT 级别
            theme: 主题（可选，自动检测）
        """
        # 自动检测主题
        if theme is None:
            theme = self._detect_primary_theme(cards_data)

        theme_config = self._get_theme_config(theme)

        words_text = ", ".join([f"{c.get('word')}（{c.get('kana')}）" for c in cards_data])
        level = cards_data[0].get("level", level) if cards_data else level
        pos_dist = self._analyze_pos_distribution(cards_data)
        memory_tips = self._generate_memory_tips(cards_data)

        print(f"[INFO] Generating XHS copy with theme: {theme}")
        print(f"[INFO] Theme hook: {theme_config['hook']}")

        user_prompt = XHS_COPY_USER_TEMPLATE.format(
            words=words_text,
            primary_theme=theme,
            theme_style=theme_config["style"],
            theme_hook=theme_config["hook"],
            level=level,
            pos_distribution=pos_dist,
            memory_tips=memory_tips
        )

        last_error = None

        for model in self.model_candidates:
            try:
                print(f"[INFO] Trying copy model: {model}")
                response = self.client.messages.create(
                    model=model,
                    max_tokens=2048,
                    system=XHS_COPY_SYSTEM,
                    messages=[{"role": "user", "content": user_prompt}]
                )

                # 安全地提取 TextBlock 的文本内容
                text_blocks = [block.text for block in response.content if isinstance(block, self.TextBlock)]
                raw = text_blocks[0].strip() if text_blocks else ""
                if raw.startswith("```"):
                    lines = raw.split("\n")
                    raw = "\n".join(lines[1:-1])

                copy_data = json.loads(raw)

                # 继承主题信息
                copy_data["theme"] = theme
                copy_data["level"] = level
                copy_data["fallback"] = False
                copy_data["model_used"] = model

                print(f"[OK] Generated XHS copy: {copy_data.get('title', '')}")
                print(f"     Theme: {theme}, Hashtags: {len(copy_data.get('hashtags', []))}")

                return copy_data
            except Exception as e:
                last_error = e
                print(f"[WARN] Copy model failed ({model}): {e}")

        print(f"[WARN] All copy models failed, using fallback copy: {last_error}")
        return self._build_fallback_copy(cards_data, level, theme, theme_config)

    def save_copy(self, copy_data: dict, date: str = None) -> Path:
        """保存文案"""
        date = date or datetime.now().strftime("%Y-%m-%d")
        output_dir = Path("output/copy")
        output_dir.mkdir(parents=True, exist_ok=True)

        output_path = output_dir / f"xhs_{date}.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(copy_data, f, ensure_ascii=False, indent=2)

        print(f"[OK] XHS copy saved: {output_path}")
        return output_path


# ============ 便捷入口 ============
def optimize_all_cards(card_paths: list[Path]) -> list[Path]:
    """US-005 便捷入口"""
    optimizer = ContentOptimizer()
    return optimizer.optimize_all_cards(card_paths)


def generate_lead_image(cards_data: list[dict], date: str = None) -> Path:
    """US-006 便捷入口"""
    generator = LeadCardGenerator()
    return generator.generate_lead_image(cards_data, date)


def generate_copy(cards_data: list[dict], level: str = "N1", api_key: str = None) -> dict:
    """US-007 便捷入口"""
    import os
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError("ANTHROPIC_API_KEY not set")

    generator = XHSCopyGenerator(key)
    return generator.generate(cards_data, level)


if __name__ == "__main__":
    print("Content optimizer module loaded")
    print("Available functions:")
    print("  - optimize_all_cards(card_paths)")
    print("  - generate_lead_image(cards_data)")
    print("  - generate_copy(cards_data)")
