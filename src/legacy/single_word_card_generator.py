"""
US-004: 生成 1080x1350 闪卡图片
Step 2: 封装动态生图 Prompt 模板
Step 3: 分层合成策略 + 兜底 Fallback

分层结构：
Layer 1: 粉蓝渐变背景（Pillow 画）
Layer 2: AI 生成的插画（正方形，作为贴图贴在中间留白区域）
Layer 3: 文字和 Badge（代码打上去）
"""

import os
import json
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import requests
import io

# ============ 核心配置 ============
CARD_WIDTH = 1080
CARD_HEIGHT = 1350
GRADIENT_COLORS = ["#E8F4FD", "#D4EAF7", "#B3D9F2"]  # 粉蓝渐变
BADGE_COLOR = "#4A90D9"
TEXT_COLORS = {
    "word": "#2C3E50",
    "kana": "#5D6D7E",
    "english": "#7F8C8D",
    "chinese": "#95A5A6",
    "example": "#34495E",
}

# ============ 兜底画面（Fallback Prompts）===========
FALLBACK_PROMPTS = [
    "a cute Japanese omamori good luck charm",
    "an open Japanese textbook with a pencil",
    "a traditional Japanese torii gate at sunset",
    "a steaming bowl of Japanese ramen with chopsticks",
]

# ============ Prompt 模板（f-string 结构）===========
IMAGE_PROMPT_TEMPLATE = """Create a minimalist Japanese JLPT flashcard illustration in square format.

Requirements:
- Square aspect ratio (1:1)
- Clean, simple illustration style
- ONLY the illustration, no text
- No watermarks
- Japanese aesthetic

Subject: {visual_prompt_en}

Style reference:
- Soft pastel colors matching Japanese aesthetic
- Minimalist line art or flat design
- Warm, inviting atmosphere
"""


class FlashcardImageGenerator:
    """闪卡图片生成器 - 分层合成策略"""

    def __init__(self, baoyu_api_key: str = None, output_dir: str = "output/cards"):
        self.baoyu_key = baoyu_api_key or os.environ.get("BAOYU_XHS_API_KEY", "")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # ============ Layer 1: 渐变背景 ============
    def _create_gradient_background(self) -> Image.Image:
        """创建粉蓝渐变背景"""
        img = Image.new("RGB", (CARD_WIDTH, CARD_HEIGHT), GRADIENT_COLORS[0])
        draw = ImageDraw.Draw(img)

        # 垂直渐变
        for y in range(CARD_HEIGHT):
            ratio = y / CARD_HEIGHT
            if ratio < 0.5:
                r = int(0xE8 + (0xD4 - 0xE8) * ratio * 2)
                g = int(0xF4 + (0xEA - 0xF4) * ratio * 2)
                b = int(0xFD + (0xF7 - 0xFD) * ratio * 2)
            else:
                r = int(0xD4 + (0xB3 - 0xD4) * (ratio - 0.5) * 2)
                g = int(0xEA + (0xD9 - 0xEA) * (ratio - 0.5) * 2)
                b = int(0xF7 + (0xF2 - 0xF7) * (ratio - 0.5) * 2)
            draw.line([(0, y), (CARD_WIDTH, y)], fill=(r, g, b))

        return img

    # ============ Layer 2: AI 插画生成 ============
    def _generate_illustration(self, visual_prompt_en: str) -> Image.Image:
        """调用生图 API 生成插画（正方形）"""
        prompt = IMAGE_PROMPT_TEMPLATE.format(visual_prompt_en=visual_prompt_en)

        if not self.baoyu_key:
            # 无 API 时返回占位图
            return Image.new("RGB", (600, 600), "#F5F5F5")

        api_url = os.environ.get("BAOYU_API_URL", "https://api.baoyu.com/v1/images/generations")
        try:
            response = requests.post(
                api_url,
                headers={"Authorization": f"Bearer {self.baoyu_key}"},
                json={
                    "prompt": prompt,
                    "size": "1024x1024",
                    "quality": "standard",
                },
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            image_url = result["data"][0]["url"]

            img_response = requests.get(image_url, timeout=30)
            img_response.raise_for_status()

            illustration = Image.open(io.BytesIO(img_response.content))
            return illustration

        except Exception as e:
            print(f"[WARNING] Image gen failed: {e}")
            raise  # 抛出让上层捕获

    def _get_fallback_illustration(self) -> Image.Image:
        """兜底插画：尝试多个通用画面"""
        for fallback_prompt in FALLBACK_PROMPTS:
            try:
                print(f"[INFO] Trying fallback: {fallback_prompt}")
                return self._generate_illustration(fallback_prompt)
            except Exception:
                continue

        # 最终兜底：纯白图
        print("[WARNING] All fallbacks failed, using white image")
        return Image.new("RGB", (600, 600), "#FFFFFF")

    # ============ Layer 3: 文字绘制 ============
    def _get_font(self, size: int) -> ImageFont.FreeTypeFont:
        """获取字体"""
        font_paths = [
            # macOS 中文
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/Apple Symbols.ttf",
            # macOS 英文
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Helvetica Neue.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            # Linux
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            # Windows
            "C:/Windows/Fonts/msyh.ttc",  # 微软雅黑
            "C:/Windows/Fonts/simhei.ttf",  # 黑体
        ]
        for fp in font_paths:
            try:
                if Path(fp).exists():
                    return ImageFont.truetype(fp, size)
            except Exception:
                continue
        return ImageFont.load_default()

    def _draw_badge(self, draw: ImageDraw.Draw, level: str, font: ImageFont.FreeTypeFont):
        """绘制 Level Badge（左上角）"""
        badge_text = f"{level}"
        bbox = draw.textbbox((0, 0), badge_text, font=font)
        badge_w = bbox[2] - bbox[0] + 40
        badge_h = bbox[3] - bbox[1] + 20

        draw.rounded_rectangle([(20, 20), (20 + badge_w, 20 + badge_h)], radius=12, fill=BADGE_COLOR)
        draw.text((20 + 20, 20 + 10), badge_text, fill="white", font=font)

    def _draw_text_content(
        self,
        draw: ImageDraw.Draw,
        card_data: dict,
        font_large: ImageFont.FreeTypeFont,
        font_small: ImageFont.FreeTypeFont
    ):
        """绘制文字内容（主词、假名、释义、例句）"""
        center_x = CARD_WIDTH // 2

        # 主词 - 顶部居中
        draw.text((center_x, 80), card_data.get("word", ""), fill=TEXT_COLORS["word"], font=font_large, anchor="mm")

        # 假名
        draw.text((center_x, 150), card_data.get("kana", ""), fill=TEXT_COLORS["kana"], font=font_small, anchor="mm")

        # 分割线（60% 位置）
        line_y = int(CARD_HEIGHT * 0.58)
        draw.line([(100, line_y), (CARD_WIDTH - 100, line_y)], fill="#CCCCCC", width=2)

        # 英文释义
        draw.text((center_x, line_y + 40), card_data.get("english", ""), fill=TEXT_COLORS["english"], font=font_small, anchor="mm")

        # 中文释义
        draw.text((center_x, line_y + 80), card_data.get("chinese", ""), fill=TEXT_COLORS["chinese"], font=font_small, anchor="mm")

        # 例句
        example_jp = card_data.get("example_jp", "")
        draw.text((center_x, line_y + 130), example_jp, fill=TEXT_COLORS["example"], font=font_small, anchor="mm")

        # 助记法
        memory_tip = card_data.get("memory_tip", "")
        if memory_tip:
            draw.text((center_x, line_y + 180), f"💡 {memory_tip}", fill="#888888", font=font_small, anchor="mm")

    # ============ 合成主函数 ============
    def _composite_card(
        self,
        illustration: Image.Image,
        card_data: dict
    ) -> Image.Image:
        """
        分层合成最终卡片

        布局：
        - 渐变背景（满）
        - 插画（居中偏上，正方形 600x600）
        - 文字（周围环绕）
        - Level Badge（左上角）
        """
        # Layer 1: 渐变背景
        bg = self._create_gradient_background()

        # Layer 2: 插画（居中偏上，作为贴图）
        illust_size = 600  # 正方形插画
        illustration = illustration.resize((illust_size, illust_size), Image.LANCZOS)
        illust_x = (CARD_WIDTH - illust_size) // 2
        illust_y = 200  # 稍微偏下，让文字有空间

        # 如果插画有透明通道，用它作为 mask
        if illustration.mode == "RGBA":
            bg.paste(illustration, (illust_x, illust_y), illustration)
        else:
            bg.paste(illustration, (illust_x, illust_y))

        # Layer 3: 文字
        draw = ImageDraw.Draw(bg)
        font_large = self._get_font(72)
        font_small = self._get_font(36)

        self._draw_badge(draw, card_data.get("level", "N1"), font_large)
        self._draw_text_content(draw, card_data, font_large, font_small)

        # 右下角保留区（标注线框）
        white_x = CARD_WIDTH - 140
        white_y = CARD_HEIGHT - 140
        draw.rectangle(
            [(white_x, white_y), (white_x + 120, white_y + 120)],
            outline="#CCCCCC",
            width=2
        )

        return bg

    # ============ 对外接口 ============
    def generate_card(self, card_data: dict) -> Path:
        """
        生成单张闪卡图片

        Args:
            card_data: 含 visual_prompt_en 的闪卡数据

        Returns:
            图片保存路径
        """
        word_id = card_data.get("word_id", "unknown")
        output_path = self.output_dir / f"{word_id}.png"

        # 生成插画（含兜底）
        try:
            illustration = self._generate_illustration(
                card_data.get("visual_prompt_en", "")
            )
        except Exception as e:
            print(f"[WARNING] Primary illustration failed for {word_id}: {e}")
            illustration = self._get_fallback_illustration()

        # 合成
        card = self._composite_card(illustration, card_data)
        card.save(output_path, "PNG", quality=95)

        print(f"[OK] Generated: {output_path}")
        return output_path

    def generate_all_cards(self, cards_data: list[dict]) -> list[Path]:
        """批量生成闪卡图片"""
        paths = []
        for card in cards_data:
            try:
                path = self.generate_card(card)
                paths.append(path)
            except Exception as e:
                print(f"[ERROR] Failed: {card.get('word_id')}: {e}")
                continue
        return paths


# ============ 便捷入口 ============
def generate_all_cards(cards_data: list[dict], output_dir: str = "output/cards") -> list[Path]:
    """US-004 便捷入口"""
    generator = FlashcardImageGenerator(output_dir=output_dir)
    return generator.generate_all_cards(cards_data)


# ============ 独立运行测试 ============
if __name__ == "__main__":
    test_card = {
        "word_id": "n1_0001",
        "word": "崩壊",
        "kana": "ほうかい",
        "english": "collapse",
        "chinese": "崩溃",
        "example_jp": "地震で建物が【崩壊】した。",
        "example_cn": "因地震导致建筑物崩塌。",
        "level": "N1",
        "memory_tip": "ほう（哗）+ かい（开）→ 哗啦塌开",
        "visual_prompt_en": "a tall building crumbling down with dust and debris"
    }

    generator = FlashcardImageGenerator()
    path = generator.generate_card(test_card)
    print(f"Saved to: {path}")
