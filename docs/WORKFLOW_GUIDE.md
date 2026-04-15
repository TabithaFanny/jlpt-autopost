# Workflow 避坑指南

## 概述

本指南针对 US-003 和 US-004 的实现，解决三个核心问题：
1. **Step 1**: Claude JSON 输出增加 `visual_prompt_en` 字段
2. **Step 2**: 封装动态生图 Prompt 模板（f-string）
3. **Step 3**: 分层合成策略 + 兜底 Fallback

---

## Step 1: Claude JSON 生成逻辑爆改

### 问题

之前的 Claude 输出只有词义、例句和助记法，缺少专门用于画图的视觉描述。

### 解决方案

在 `step3_visual_prompt.py` 中新增 `SYSTEM_PROMPT`：

```python
SYSTEM_PROMPT = """你是一个精通视觉转化的日语专家...
规则：

1. 具象词（动词/名词）：直接描述动作或物体
   - 例如：'hands cutting carrots on a wooden board'
   - 例如：'a shiny red apple'

2. 抽象词（形容词/副词/概念）：必须转化为具体的日常物件或行为
   - 例如：'努力' -> 'a stack of thick books with a glowing lamp'
   - 例如：'哲学' -> 'a hand holding a magnifying glass over an old book'
   - 绝对不要使用抽象概念词汇

3. 输出 visual_prompt_en 字段（不超过10个词）
"""
```

### 关键点

- 抽象词必须转具体，不能直接用抽象概念
- `visual_prompt_en` 不超过 10 个词
- 输出必须是纯 JSON 数组

---

## Step 2: 动态生图 Prompt 模板

### 问题

每张卡的 `visual_prompt_en` 不同，但后半段风格必须统一。

### 解决方案

在 `step4_image_generator.py` 中使用 f-string 模板：

```python
IMAGE_PROMPT_TEMPLATE = """Create a minimalist Japanese JLPT flashcard illustration in square format.

Requirements:
- Square aspect ratio (1:1)
- Clean, simple illustration style
- ONLY the illustration, no text
- No watermarks
- Japanese aesthetic

Subject: {visual_prompt_en}   # <-- 这里是变量

Style reference:
- Soft pastel colors matching Japanese aesthetic
- Minimalist line art or flat design
- Warm, inviting atmosphere
"""
```

### 调用方式

```python
def _generate_illustration(self, visual_prompt_en: str) -> Image.Image:
    prompt = IMAGE_PROMPT_TEMPLATE.format(visual_prompt_en=visual_prompt_en)
    # ... 调用生图 API
```

---

## Step 3: 分层合成策略 + 兜底 Fallback

### 核心原则

**不要指望 AI 直接画出带文字和排版的图！**

### 分层合成策略

```
┌─────────────────────────────────────┐
│  Layer 1: 粉蓝渐变背景 (代码画)      │
│  - #E8F4FD -> #D4EAF7 -> #B3D9F2   │
├─────────────────────────────────────┤
│  Layer 2: AI 生成的插画 (贴图)       │
│  - 正方形比例                        │
│  - 放在中间偏上位置                  │
├─────────────────────────────────────┤
│  Layer 3: 文字排版 (代码打上去)       │
│  - Level Badge (左上角)              │
│  - 主词 / 假名 / 释义 / 例句         │
│  - 助记法                           │
├─────────────────────────────────────┤
│  Layer 4: Logo + Hashtag (后续叠加)   │
│  - 左上角 Logo                       │
│  - 右下角 Hashtag                    │
└─────────────────────────────────────┘
```

### 代码实现

```python
class FlashcardImageGenerator:

    def _create_gradient_background(self) -> Image.Image:
        """Layer 1: 用 Pillow 画渐变背景"""
        img = Image.new("RGB", (1080, 1350), GRADIENT_COLORS[0])
        draw = ImageDraw.Draw(img)
        # 逐行绘制渐变...
        return img

    def _generate_illustration(self, visual_prompt_en: str) -> Image.Image:
        """Layer 2: 调用生图 API"""
        prompt = IMAGE_PROMPT_TEMPLATE.format(visual_prompt_en=visual_prompt_en)
        # 调用 baoyu-xhs-images API
        return illustration

    def _composite_card(self, card_data: dict) -> Image.Image:
        """Layer 3: 合成最终卡片"""
        bg = self._create_gradient_background()  # 底版
        illustration = self._generate_illustration(card_data["visual_prompt_en"])
        bg.paste(illustration, (x, y), mask)     # 贴插画
        self._draw_text(bg, card_data)           # 打文字
        return bg
```

### 兜底 Fallback

#### 第一层兜底：通用画面

```python
FALLBACK_PROMPTS = [
    "a cute Japanese omamori good luck charm",
    "an open Japanese textbook with a pencil",
    "a traditional Japanese torii gate at sunset",
    "a steaming bowl of Japanese ramen with chopsticks",
]
```

#### 第二层兜底：纯白图

```python
illustration = Image.new("RGB", (840, 840), "#FFFFFF")
```

#### 代码实现

```python
def generate_card(self, card_data: dict) -> Path:
    try:
        illustration = self._generate_illustration(
            card_data.get("visual_prompt_en", "")
        )
    except Exception as e:
        print(f"[WARNING] Image gen failed: {e}, using fallback")

        # 尝试通用画面
        fallback_prompts = [...]
        for prompt in fallback_prompts:
            try:
                illustration = self._generate_illustration(prompt)
                break
            except:
                continue
        else:
            # 最终兜底：纯白图
            illustration = Image.new("RGB", (840, 840), "#FFFFFF")

    # 继续合成...
```

### 为什么要这样设计？

| 方式 | 成功率 | 文字质量 | 排版稳定性 |
|------|--------|----------|------------|
| AI 直接画全图 | ~60% | 经常变形 | 差 |
| 分层合成 | ~95% | 代码控制 | 100% |

---

## 文件清单

```
jlpt-autopost/
├── src/
│   ├── step3_visual_prompt.py    # US-003: Claude JSON 生成（含 visual_prompt_en）
│   └── step4_image_generator.py  # US-004: 分层图片生成
└── WORKFLOW_GUIDE.md             # 本文档
```

---

## 验收标准

### US-003 验收

- [ ] Claude 输出包含 `visual_prompt_en` 字段
- [ ] 抽象词有具体视觉转化（如 "努力" -> "books with lamp"）
- [ ] `visual_prompt_en` 不超过 10 个词
- [ ] API 失败时有 fallback

### US-004 验收

- [ ] 图片尺寸 1080x1350px
- [ ] 粉蓝渐变背景正确
- [ ] Level Badge 在左上角
- [ ] 文字排版整齐
- [ ] 右下角有 120x120 空白
- [ ] 生图失败时使用 fallback 通用画面
- [ ] 最终兜底纯白图不报错
