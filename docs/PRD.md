# PRD: JLPT 日语闪卡自动化发布系统

## 1. Introduction

打造 90% 全自动运行的 JLPT（N1-N5）日语单词闪卡每日发布流水线。每日自动从词库抽取新词，AI 生成视觉卡片，发布至 Instagram、小红书、微信视频号三大平台。

核心约束：**必须使用真实浏览器控制（OpenClaw Browser Control），禁止纯 API 调用**。

---

## 2. Goals

- [ ] 每日全自动，人工复核 < 10 分钟
- [ ] 每日 6 张 x 3 平台 x 3 Profile = 54+ 次发布
- [ ] 每日 6 张 1080x1350 + 1 张引流图
- [ ] 成功率 >= 95%（含自动重试）
- [ ] 零封号（7 层风控）
- [ ] 支持自然语言输入，无需命令行参数
- [ ] 审核机制覆盖率 100%（每步输出均需 Leader 审核）

---

## 3. User Stories

### US-001: 基础设施健康检查
**Description:** 作为系统，我需要在发布前验证所有依赖正常，确保运行环境可用。

**Acceptance Criteria:**
- [ ] `openclaw --version` 返回版本号
- [ ] `openclaw profile list` 返回 >= 9 个 Profile
- [ ] `openclaw status` 连接成功
- [ ] 截图/日志目录存在或自动创建
- [ ] 检查失败时 sys.exit(1)
- [ ] Typecheck passes

---

### US-002: 词库加载与精确查询
**Description:** 作为系统，我需要根据用户意图从词库中精确查询 JLPT 单词，并过滤掉最近 30 天已发布的内容。

**Acceptance Criteria:**
- [ ] 从 `data/jlpt_vocab_db.json` 加载 N1-N5 词库（未来迁移至 SQLite）
- [ ] 支持按 category 精确过滤（cooking/sports/study/daily_life/emotions/business/travel）
- [ ] 支持按 level 精确过滤（N1/N2/N3/N4/N5）
- [ ] 支持 category + level 混合查询
- [ ] 读取 `publish_history.json` 过滤过去 30 天已发布
- [ ] 根据查询条件精确返回 6 个新词
- [ ] 返回格式: `[{word_id, word, kana, english, chinese, level, category, tags}]`
- [ ] 查询结果不足 6 个时返回实际数量并告警
- [ ] Typecheck passes

---

### US-003: AI 生成闪卡 JSON（含 visual_prompt_en）
**Description:** 作为 AI，我需要为 6 个单词生成包含释义、助记法和视觉描述的闪卡内容。

**Acceptance Criteria:**
- [ ] 调用 Claude API 生成 JSON
- [ ] 输入: 6 个单词的完整信息
- [ ] 输出格式: `[{word_id, word, kana, english, chinese, example_jp, example_cn, level, memory_tip, visual_prompt_en}]`
- [ ] example_jp 使用【】标注单词
- [ ] **visual_prompt_en**: 英文视觉描述，不超过 10 个词
- [ ] 抽象词必须转具体（如 "努力" → "a stack of thick books with a glowing lamp"）
- [ ] 仅输出 JSON，无其他内容
- [ ] API 失败时有 fallback（使用通用 visual_prompt_en）
- [ ] Typecheck passes

---

### US-004: 生成 1080x1350 闪卡图片（分层合成）
**Description:** 作为系统，我需要使用分层合成策略为每个单词生成闪卡图片。

**Acceptance Criteria:**
- [ ] 图片尺寸 1080x1350px
- [ ] Layer 1: 粉蓝渐变背景（Pillow 绘制）
- [ ] Layer 2: AI 生成插画（600x600 正方形，贴图方式放置）
- [ ] Layer 3: 文字排版（Pillow 绘制，保证文字质量）
  - [ ] 左上角 Level Badge
  - [ ] 主词 bold #2C3E50
  - [ ] 假名 #5D6D7E
  - [ ] 英文 #7F8C8D
  - [ ] 中文 #95A5A6
  - [ ] 例句【单词】#34495E
- [ ] 右下角 120x120 空白区域（后续叠加 Logo/Hashtag）
- [ ] 生图 API 失败时使用 fallback 通用画面
- [ ] 最终兜底：纯白插画区
- [ ] 无水印
- [ ] 保存为 `output/cards/{word_id}.png`
- [ ] Typecheck passes

---

### US-005: Logo 和 Hashtag 叠加
**Description:** 作为系统，我需要在图片上叠加品牌 Logo 和轮换 Hashtag。

**Acceptance Criteria:**
- [ ] 左上角叠加 120x120 logo.png（透明背景）
- [ ] 右下角叠加轮换 hashtag
- [ ] 读取 `assets/hashtags.txt` 随机选择
- [ ] 保存到 `output/optimized/{word_id}.png`
- [ ] Typecheck passes

---

### US-006: 生成引流图
**Description:** 作为系统，我需要生成一张包含关注引导和 6 词展示的引流图。

**Acceptance Criteria:**
- [ ] 尺寸 1080x1350px
- [ ] 显示"关注 @jlpt_daily"
- [ ] 展示今日 6 个单词
- [ ] 保存到 `output/optimized/lead_card.png`
- [ ] Typecheck passes

---

### US-007: 生成小红书文案
**Description:** 作为 AI，我需要为小红书生成带有 emoji 的爆款文案。

**Acceptance Criteria:**
- [ ] 调用 Claude API 生成 JSON
- [ ] title: 20 字内，带 emoji
- [ ] body: 200-300 字，多段 emoji
- [ ] hashtags: 15-20 个
- [ ] 仅输出 JSON
- [ ] 保存到 `output/copy/xhs_{date}.json`
- [ ] Typecheck passes

---

### US-008: Instagram 单账号发布
**Description:** 作为系统，我需要通过 OpenClaw 控制浏览器完成 Instagram 发布。

**Acceptance Criteria:**
- [ ] `openclaw profile switch --name ig_profile_1`
- [ ] `openclaw navigate --url instagram.com`
- [ ] 点击"+"按钮
- [ ] `openclaw upload --input {image_path}`
- [ ] 裁剪确认
- [ ] 粘贴文案 + hashtag
- [ ] 点击发布
- [ ] `openclaw wait --selector [success_selector]`
- [ ] 截图保存到 `logs/ig_{date}_{profile}.png`
- [ ] 随机延迟 40-180 秒
- [ ] 超时 90 秒则截图 + 报错
- [ ] Typecheck passes

---

### US-009: 小红书单账号发布
**Description:** 作为系统，我需要通过 OpenClaw 控制浏览器完成小红书发布。

**Acceptance Criteria:**
- [ ] `openclaw profile switch --name xhs_profile_1`
- [ ] `openclaw navigate --url xiaohongshu.com`
- [ ] 点击发布按钮
- [ ] `openclaw upload --input {image_path}`
- [ ] 粘贴标题和正文
- [ ] 添加 hashtags
- [ ] 点击发布
- [ ] 等待成功确认
- [ ] 截图保存到 `logs/xhs_{date}_{profile}.png`
- [ ] 中文路径处理正确
- [ ] Typecheck passes

---

### US-010: 微信视频号单账号发布
**Description:** 作为系统，我需要通过 OpenClaw 控制浏览器完成视频号发布。

**Acceptance Criteria:**
- [ ] `openclaw profile switch --name vhs_profile_1`
- [ ] `openclaw navigate --url channels.weixin.qq.com`
- [ ] 点击发表按钮
- [ ] `openclaw upload --input {image_path}`
- [ ] 填写标题
- [ ] 处理二维码扫码确认
- [ ] 截图保存到 `logs/vhs_{date}_{profile}.png`
- [ ] Typecheck passes

---

### US-011: 多 Profile 矩阵发布
**Description:** 作为系统，我需要对 3 平台 x 3 账号 = 9 个 Profile 依次发布。

**Acceptance Criteria:**
- [ ] 循环 9 个 Profile
- [ ] 每个 Profile 调用对应平台发布
- [ ] 失败后最多 2 次重试（间隔 30s）
- [ ] 记录每次成功/失败
- [ ] 返回格式: `[{profile, platform, status, error?}]`
- [ ] Typecheck passes

---

### US-012: 重试机制
**Description:** 作为系统，我需要在发布失败时自动重试并记录。

**Acceptance Criteria:**
- [ ] 失败后立即截图 `logs/error_{timestamp}.png`
- [ ] 等待 30 秒后重试
- [ ] 最多重试 2 次
- [ ] 3 次全失败则 Telegram P1 告警
- [ ] 记录到 `logs/retry_{date}.json`
- [ ] Typecheck passes

---

### US-013: Telegram 告警
**Description:** 作为系统，我需要在发布出现严重问题时立即通知。

**Acceptance Criteria:**
- [ ] P0: 连续 3 次全失败 → 立即发送 Telegram
- [ ] P1: 单次重试失败 → 当日发送 Telegram
- [ ] P2: 成功率 < 90% → 报告中标记
- [ ] 消息包含: 日期、失败详情、建议
- [ ] 发送成功返回 True
- [ ] Typecheck passes

---

### US-014: 每日报告生成
**Description:** 作为系统，我需要在每日运行后生成 JSON 报告。

**Acceptance Criteria:**
- [ ] 生成 `reports/{date}.json`
- [ ] 包含字段: date, total_cards, success_count, failure_count, success_rate, platform_breakdown, failure_details, suggestions
- [ ] success_rate = success_count / total_cards
- [ ] platform_breakdown: `{instagram: {success, fail}, xiaohongshu: {...}, video: {...}}`
- [ ] suggestions: 基于失败原因的建议数组
- [ ] Typecheck passes

---

### US-015: 完整流水线集成
**Description:** 作为系统，我需要将 Step 0-5 串联成完整的每日发布流程。

**Acceptance Criteria:**
- [ ] Step 0 健康检查 → 不通过则退出
- [ ] Step 1 数据处理 → 6 个新词
- [ ] Step 2 图片生成 → 6 张闪卡
- [ ] Step 3 内容优化 → 叠加 + 文案
- [ ] Step 4 发布 → 9 个 Profile
- [ ] Step 5 监控报告 → 每日报告 + Telegram
- [ ] 全程运行 < 2.5 小时
- [ ] Typecheck passes

---

## 4. Non-Goals

- 不做视频生成（gTTS/Manim/FFmpeg）
- 不做数据分析（Grafana/A/B 测试）
- 不做其他平台（Twitter/B站/TikTok）
- N4/N5 暂不人工审核（N1-N3 先自动发）
- 不做云化部署（本地运行优先）

---

## 5. 视觉化策略（核心设计）

### 5.1 分层合成方案（推荐）

**不要让 AI 直接画带文字的全图！** 成功率低，日语易变形。

```
┌─────────────────────────────────────┐
│  Layer 1: 粉蓝渐变背景（Pillow）   │
├─────────────────────────────────────┤
│  Layer 2: AI 插画（正方形贴图）    │
│  - visual_prompt_en 生成            │
│  - 放在中间偏上                     │
├─────────────────────────────────────┤
│  Layer 3: 文字排版（Pillow 绘制） │
│  - Level Badge（左上角）            │
│  - 主词/假名/释义/例句/助记        │
├─────────────────────────────────────┤
│  Layer 4: Logo + Hashtag（后续）   │
└─────────────────────────────────────┘
```

### 5.2 视觉化模式

| 模式 | 描述 | 成功率 | 成本 |
|------|------|--------|------|
| 全 AI 生成 | AI 画全图含文字 | ~60% | 高 |
| 分层合成 | AI 生成插画 + Python 文字 | ~95% | 中 |
| 纯代码 | 全部 Pillow 绘制 | 100% | 0 |

### 5.3 Fallback 机制（已更新）

#### 5.3.1 分层 Fallback 策略

```
API 调用
    │
    ├── 成功 → 返回图片
    │
    └── 失败
        │
        ├── Fallback Level 1: 使用通用插画 prompt 重试（最多3次，轮询）
        ├── Fallback Level 2: 纯白插画 (Image.new)
        └── Fallback Level 3: 无插画模式（仅文字层）
```

#### 5.3.2 通用插画 Fallback Prompts（按主题轮询）

```python
# 通用插画池 - 按主题分类
FALLBACK_ILLUSTRATIONS = {
    "general": [
        "a cute Japanese omamori good luck charm",
        "an open Japanese textbook with a pencil",
        "a traditional Japanese torii gate at sunset",
    ],
    "food": [
        "a steaming bowl of Japanese ramen",
        "a beautiful sushi platter with chopsticks",
        "a traditional Japanese tea ceremony set",
    ],
    "nature": [
        "a cherry blossom tree in full bloom",
        "a traditional Japanese garden with koi pond",
        "mount fuji with clear blue sky",
    ],
    "daily_life": [
        "a cozy Japanese living room with tatami",
        "a traditional Japanese lantern at dusk",
        "a cute cat sleeping on a Japanese pillow",
    ],
    "抽象词": [
        "a glowing light bulb with sparkles",
        "a heart shape with gentle rays",
        "a Japanese wave pattern with soft colors",
    ]
}

# 纯白插画兜底
FALLBACK_BLANK_ILLUSTRATION = Image.new("RGBA", (600, 600), (255, 255, 255, 255))
```

#### 5.3.3 按词性/主题的 Fallback 映射

```python
THEME_TO_FALLBACK_CATEGORY = {
    "cooking": "food",
    "sports": "general",
    "study": "general",
    "daily_life": "daily_life",
    "emotions": "抽象词",
    "business": "general",
    "travel": "nature",
    "nature": "nature",
}
```

#### 5.3.4 完整 Fallback 流程代码

```python
def generate_with_fallback(
    word_data: dict,
    flashcard_data: dict,
    theme: str = "general",
    max_retries: int = 3
) -> Image:
    """
    带完整 Fallback 的图片生成流程

    1. 尝试 AI 生成插画（使用 visual_prompt_en）
    2. 失败则使用主题相关通用插画
    3. 再失败则使用纯白插画
    4. 最终兜底：跳过插画层，仅生成文字
    """
    # 1. 尝试主流程
    try:
        return generate_illustration_with_prompt(
            flashcard_data.get("visual_prompt_en")
        )
    except IllustrationGenerationError:
        pass

    # 2. Fallback Level 1: 主题相关通用插画
    fallback_category = THEME_TO_FALLBACK_CATEGORY.get(theme, "general")
    fallback_prompts = FALLBACK_ILLUSTRATIONS.get(fallback_category, FALLBACK_ILLUSTRATIONS["general"])

    for i, fallback_prompt in enumerate(fallback_prompts[:max_retries]):
        try:
            log(f"Fallback Level 1-{i+1}: {fallback_prompt}")
            return generate_illustration_with_prompt(fallback_prompt)
        except IllustrationGenerationError:
            continue

    # 3. Fallback Level 2: 纯白插画
    log("Fallback Level 2: Using blank illustration")
    return FALLBACK_BLANK_ILLUSTRATION.copy()

    # 4. Fallback Level 3: 无插画模式（文字层仍正常生成）
    # return None  # 告诉上层跳过插画层
```

#### 5.3.5 Fallback 日志记录

```python
# 所有 fallback 都需要记录，用于后续优化
log_entry = {
    "word_id": word_data.get("id"),
    "original_prompt": visual_prompt_en,
    "fallback_used": True,
    "fallback_level": 1,  # 1=通用插画, 2=纯白, 3=无插画
    "fallback_prompt": fallback_prompt,
    "timestamp": datetime.now().isoformat(),
}
# 记录到 logs/fallback_{date}.json
```

### 5.4 10000+ 词汇优化策略

为降低 API 调用成本：

1. **按词性/主题预分类插画**
   - 名词 → 具体物品图
   - 动词 → 动作场景图
   - 形容词 → 氛围图

2. **复用策略**
   - 相同主题的词共用插画风格
   - 缓存常用插画

3. **降级方案**
   - API 不可用时 → 纯代码绘制（无插画）
   - 生僻词 → 通用图 + 文字

---

## 6. Technical Considerations

### 依赖安装
- OpenClaw: `npm install -g openclaw`
- baoyu-xhs-images: `pip install baoyu-xhs-images`
- anthropic: `pip install anthropic`
- Pillow: `pip install Pillow`

### 目录结构
```
jlpt-autopost/
├── data/
│   ├── jlpt_vocab_db.json
│   └── publish_history.json
├── config/
│   └── profiles.json
├── assets/
│   ├── logo.png
│   └── hashtags.txt
├── output/
│   ├── cards/
│   └── optimized/
├── logs/
└── reports/
```

### 风控 7 层
1. 账号隔离（独立 Chrome Profile）
2. 拟人操作（打字 40-60 字/分 + 随机延迟 40-180s）
3. IP 轮换（Instagram 用住宅代理）
4. 频率限制（IG <= 12/天，小红书 <= 10，视频号 <= 3）
5. 内容自检（敏感词过滤）
6. 失败处理（截图 + 重试）
7. 监控告警（P0/P1/P2）

---

## 6. Architecture

### 6.1 Agent Team 架构

采用 **Hierarchical Agent Team** 架构，由 Leader Agent 统一协调：

```
                    ┌─────────────────────┐
                    │   🏆 Leader Agent     │
                    │   （任务分配 + 审核）  │
                    └──────────┬──────────┘
                               ↓
┌─────────────────────────────────────────────────────────────┐
│  Leader 职责：                                               │
│  1. 理解用户自然语言输入                                      │
│  2. 解析意图并生成查询条件                                    │
│  3. 分配任务给各 Agent                                       │
│  4. 审核每步输出（通过/打回重做）                            │
│  5. 汇总结果返回给用户                                       │
└─────────────────────────────────────────────────────────────┘
                               ↓
    ┌─────────────────┬─────────────────┬─────────────────┐
    ↓                 ↓                 ↓                 ↓
┌─────────┐    ┌───────────┐    ┌──────────┐    ┌──────────┐
│ Query   │    │   Image   │    │   Copy   │    │ Publish  │
│ Agent   │    │   Agent   │    │  Agent   │    │  Agent   │
│（查询） │    │ （图片生成）│    │ （文案） │    │ （发布） │
└─────────┘    └───────────┘    └──────────┘    └──────────┘
```

### 6.2 层级协调流程

```
用户输入自然语言（"做饭动词，N3"）
         ↓
   Leader 解析意图
   → category = "cooking"
   → level = "N3"
         ↓
   分配任务 → Query Agent 查询数据库
         ↓
   Leader 审核查询结果
   → 词汇数量正确？级别正确？分类正确？
   → ❌ 不通过：打回重做
   → ✅ 通过：继续下一步
         ↓
   分配任务 → Image Agent 生成图片
         ↓
   Leader 审核图片质量
   → ❌ 不通过：打回重做
   → ✅ 通过：继续下一步
         ↓
   分配任务 → Copy Agent 生成文案
         ↓
   Leader 审核文案
   → ✅ 通过：汇总结果
         ↓
   返回用户
```

### 6.3 Agent 职责定义

#### 6.3.1 Agent 输入输出契约（IO Contract）

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Supervisor (Leader)                              │
│  输入: 用户自然语言 ("做饭动词，N3")                                          │
│  输出: 任务分配 + 结果审核                                                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
         ┌──────────────────────────┼──────────────────────────┐
         ▼                          ▼                          ▼
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│   Query Agent   │      │   Image Agent   │      │   Copy Agent    │
├─────────────────┤      ├─────────────────┤      ├─────────────────┤
│ INPUT:          │      │ INPUT:          │      │ INPUT:          │
│ {               │      │ {               │      │ {               │
│   category,     │───▶  │   flashcards[]  │      │   flashcards[]  │
│   level,        │      │ }               │      │ }               │
│   limit=6       │      │                 │      │                 │
│ }               │      │ OUTPUT:         │      │ OUTPUT:         │
│                 │      │ {               │      │ {               │
│ OUTPUT:         │      │   card_images[],│      │   title,        │
│ {               │      │   lead_image    │      │   body,         │
│   words[]       │◀────  │ }               │      │   hashtags[]    │
│ }               │      │                 │      │ }               │
└─────────────────┘      └─────────────────┘      └─────────────────┘
         │                                                       │
         │┌──────────────────────────────────────────────────────┘
         ▼
┌─────────────────┐
│  Publish Agent  │
├─────────────────┤
│ INPUT:          │
│ {               │
│   card_images[],│
│   lead_image,   │
│   copy_data     │
│ }               │
│                 │
│ OUTPUT:         │
│ {               │
│   results[]     │
│ }               │
└─────────────────┘
```

#### 6.3.2 各 Agent 详细定义

| Agent | 输入 (input_data) | 输出 (AgentResult.data) | 核心能力 |
|-------|-------------------|------------------------|---------|
| **Query** | `{category, level, limit}` | `{words: [{word_id, word, kana, english, chinese, level, category, tags}]}` | 数据库查询、过滤、抽样 |
| **Image** | `{flashcards: [{word, kana, visual_prompt_en, ...}]}` | `{card_images: [path], lead_image: path}` | 分层合成、Pillow 绘制 |
| **Copy** | `{flashcards: [...]}` | `{title, body, hashtags: []}` | 文案生成、emoji 优化 |
| **Publish** | `{card_images[], lead_image, copy_data}` | `{results: [{profile, platform, status, error?}]}` | OpenClaw 控制、矩阵发布 |

#### 6.3.3 Review 审核标准

| Stage | 审核内容 | 通过标准 | 失败处理 |
|-------|---------|---------|---------|
| **Query** | 词汇数量、level、category | `len(words) == limit` 且全部匹配条件 | 打回重做，最多3次 |
| **Image** | 词汇完整性、图片质量 | `len(card_images) == 6` 且 `lead_image` 存在，尺寸 1080x1350 | 打回重做，最多3次 |
| **Copy** | 标题/正文/标签长度 | `len(title) <= 20`, `200 <= len(body) <= 300`, `15 <= len(hashtags) <= 20` | 打回重做，最多3次 |
| **Publish** | 成功率 | `success_rate >= 90%` | 触发 P2 告警，人工介入 |

#### 6.3.4 Review 流程

```
Agent 执行
    │
    ▼
Supervisor 调用 review_result(stage, data, criteria)
    │
    ├─── PASS ────▶ 下一阶段
    │
    └─── FAIL ────▶ retry_count < 3?
    │                    │
    │                    ├── YES ──▶ Agent 重新执行
    │                    │
    │                    └── NO ──▶ 记录失败原因，继续下一阶段（记录为 degraded）
```

#### 6.3.5 TaskContext 共享状态

```python
@dataclass
class TaskContext:
    # 请求参数
    date: str
    level: Optional[str]
    category: Optional[str]
    limit: int
    original_query: str

    # 各阶段输出
    words: list[dict]           # Query Agent 输出
    flashcards: list[dict]       # Flashcard JSON（含 visual_prompt_en）
    card_images: list[str]      # Image Agent 输出（文件路径）
    lead_image: Optional[str]   # 引流图路径
    copy_data: dict             # Copy Agent 输出 {title, body, hashtags}
    publish_results: list[dict] # Publish Agent 输出

    # 审核状态
    review_flags: dict          # {stage: {"passed": bool, "reason": str, "retries": int}}
```

#### 6.3.6 日志规范

所有 Agent 日志格式统一：

```
[{timestamp}] [{level}] [{agent_name}] {message} | {extra_key}: {extra_value}
```

示例：
```
[2026-04-10T10:30:15] [INFO] [QueryAgent] Retrieved 6 words | level: N3, category: cooking
[2026-04-10T10:30:16] [INFO] [Supervisor] Review PASS | stage: query, words_count: 6
[2026-04-10T10:31:20] [WARN] [ImageAgent] API timeout, using fallback | word_id: w_003
```

日志文件：`logs/{date}_{agent_name}.log`

#### 6.3.7 异步 Publish Agent 设计

当前同步方案：按顺序循环 9 个 Profile，效率低。
改进方案：使用 `asyncio` 并发发布。

```python
class AsyncPublishAgent(Agent):
    """
    异步多平台矩阵发布 Agent

    - 3 平台 x 3 账号 = 9 个 Profile 并发发布
    - 每个平台有独立的并发限制（防止触发风控）
    - 支持暂停/恢复
    """

    # 各平台并发限制
    PLATFORM_CONCURRENCY = {
        "instagram": 2,  # 最多2个并发（IG 风控严格）
        "xiaohongshu": 3,
        "video": 1,      # 视频号需要扫码，最多1个
    }

    async def execute(self, input_data: dict, context: dict) -> AgentResult:
        card_images = input_data["card_images"]
        lead_image = input_data["lead_image"]
        copy_data = input_data["copy"]

        # 构建所有发布任务
        tasks = []
        for profile in self.profiles:
            tasks.append(self._publish_single(profile, card_images, copy_data))

        # 使用信号量控制并发
        results = await asyncio.gather(*tasks, return_exceptions=True)

        return AgentResult(
            status=AgentStatus.SUCCESS,
            data={"results": results}
        )

    async def _publish_single(self, profile, images, copy) -> dict:
        """发布到单个 Profile"""
        async with self.semaphore:
            # 调用 OpenClaw 控制浏览器
            return await self.openclaw_browser.publish(
                profile=profile,
                images=images,
                copy=copy
            )
```

#### 6.3.8 Human-in-the-Loop 接口

当前实现只是打印，无法实际等待人工确认。需要实现真正的接口：

```python
class HumanReviewInterface(ABC):
    """
    Human-in-the-Loop 审核接口

    支持多种后端：Telegram Bot / 飞书机器人 / Slack Bot
    """

    @abstractmethod
    async def send_for_review(
        self,
        stage: str,
        data: Any,
        options: list[str] = None
    ) -> str:
        """
        发送内容等待人工审核

        Returns:
            审核结果 ("approve" | "reject" | "modify")
        """
        pass

    @abstractmethod
    async def wait_for_response(
        self,
        timeout_seconds: int = 3600
    ) -> ReviewResponse:
        """等待人工响应（支持超时）"""
        pass


# Telegram 实现示例
class TelegramReviewInterface(HumanReviewInterface):
    def __init__(self, bot_token: str, chat_id: str):
        self.bot = telegram.Bot(token=bot_token)
        self.chat_id = chat_id
        self._pending_reviews: dict[str, asyncio.Future] = {}

    async def send_for_review(
        self,
        stage: str,
        data: Any,
        options: list[str] = None
    ) -> str:
        # 发送消息到 Telegram
        message = self._format_review_message(stage, data)
        await self.bot.send_message(chat_id=self.chat_id, text=message)

        # 创建 Future 等待响应
        future = asyncio.Future()
        self._pending_reviews[stage] = future

        try:
            # 等待人工响应（超时 1 小时）
            result = await asyncio.wait_for(future, timeout=3600)
            return result
        except asyncio.TimeoutError:
            return "timeout"
        finally:
            self._pending_reviews.pop(stage, None)
```

#### 6.3.9 多语言文案支持

未来需要支持多语言版本（英语、日语、韩语等），设计可扩展的 i18n 架构：

```python
class I18nCopyGenerator:
    """
    多语言文案生成器

    当前支持：zh-CN (简体中文)
    计划支持：en-US, ja-JP, ko-KR
    """

    SUPPORTED_LOCALES = ["zh-CN", "en-US", "ja-JP", "ko-KR"]

    def __init__(self, locale: str = "zh-CN"):
        self.locale = locale
        self._prompts = self._load_prompts(locale)

    def generate(
        self,
        flashcards: list[dict],
        platform: str = "xiaohongshu"
    ) -> dict:
        """
        生成多语言文案

        Returns:
            {
                "locale": "zh-CN",
                "title": "...",
                "body": "...",
                "hashtags": [...],
            }
        """

    def _load_prompts(self, locale: str) -> dict:
        """加载对应语言的 Prompt 模板"""
        path = f"prompts/copy/{locale}.txt"
        with open(path, encoding="utf-8") as f:
            return json.load(f)


# 平台对应的语言要求
PLATFORM_LOCALE_REQUIREMENTS = {
    "xiaohongshu": "zh-CN",
    "instagram": "en-US",       # Instagram 国际版
    "instagram_jp": "ja-JP",   # Instagram 日本版
    "wechat_video": "zh-CN",
}
```

### 6.4 技术选型

| 组件 | 选型 | 原因 |
|------|------|------|
| Agent 框架 | 自实现 Supervisor（可选 CrewAI） | 轻量，可控 |
| 数据库 | SQLite（未来可迁 PostgreSQL） | 零配置，易迁移 |
| 查询层 | Query Processor (Prompt) | 解析自然语言 |

---

## 7. New User Stories

### US-016: Query Processor - 自然语言解析
**Description:** 作为系统，我需要解析用户的自然语言输入，生成精确的查询条件。

**Acceptance Criteria:**
- [ ] 支持自然语言输入（如"做饭动词"、"N3词汇"、"N2商务日语"）
- [ ] 解析出 category 过滤条件
- [ ] 解析出 level 过滤条件
- [ ] 解析出 limit 数量（默认 6）
- [ ] 支持混合查询（category + level）
- [ ] 未知输入返回默认查询（随机6个）
- [ ] Typecheck passes

---

### US-017: Leader Agent - 任务分配与协调
**Description:** 作为 Leader Agent，我需要协调各 Agent 的工作，确保每步输出符合要求。

**Acceptance Criteria:**
- [ ] 接收用户自然语言输入
- [ ] 调用 Query Processor 解析意图
- [ ] 分配任务给对应 Agent
- [ ] 收集各 Agent 返回结果
- [ ] 审核每步输出（不通过则打回重做）
- [ ] 最多打回重做 3 次
- [ ] 汇总最终结果返回给用户
- [ ] Typecheck passes

---

### US-018: Review 机制 - 输出审核
**Description:** 作为 Leader，我需要在每步执行后审核输出质量，不通过则要求重做。

**Acceptance Criteria:**
- [ ] Query 结果审核：词汇数量、级别、分类是否正确
- [ ] Image 结果审核：词汇是否完整、图片是否清晰
- [ ] Copy 结果审核：标题长度、正文字数、标签数量
- [ ] 审核不通过时返回具体原因
- [ ] 记录审核日志到 `logs/review_{date}.json`
- [ ] Typecheck passes

---

### US-019: 数据库迁移准备
**Description:** 作为系统，我需要为未来的数据库迁移做准备，保持查询逻辑的兼容性。

**Acceptance Criteria:**
- [ ] 抽象数据库接口（db.query() vs json.filter()）
- [ ] 支持 JSON 文件查询（当前）
- [ ] 支持 SQLite 查询（下一阶段）
- [ ] 查询接口统一：`query_vocabulary(category, level, limit)`
- [ ] Typecheck passes

---

### US-020: 异步 Publish Agent - 多平台并发矩阵发布
**Description:** 作为系统，我需要异步并发发布到 9 个 Profile，提高发布效率。

**Acceptance Criteria:**
- [ ] 使用 `asyncio` 实现真正的并发发布
- [ ] 各平台独立并发限制（IG <= 2, XHS <= 3, 视频号 <= 1）
- [ ] 单个 Profile 失败不影响其他 Profile
- [ ] 返回完整的结果列表：`[{profile, platform, status, error?, duration}]`
- [ ] Typecheck passes

---

### US-021: Human-in-the-Loop 审核接口
**Description:** 作为系统，我需要实现真正的异步人工审核接口，支持 Telegram Bot 交互。

**Acceptance Criteria:**
- [ ] 定义 `HumanReviewInterface` 抽象基类
- [ ] 实现 `TelegramReviewInterface` 支持审核消息发送和响应接收
- [ ] 支持超时机制（默认 1 小时超时）
- [ ] 审核选项：`approve` / `reject` / `modify`
- [ ] 审核日志记录到 `logs/review_{date}.json`
- [ ] Typecheck passes

---

### US-022: 多语言文案生成支持
**Description:** 作为系统，我需要支持多语言版本的文案生成，未来可扩展到英语、日语、韩语等。

**Acceptance Criteria:**
- [ ] 设计 `I18nCopyGenerator` 可扩展架构
- [ ] 当前支持 `zh-CN`（简体中文）
- [ ] 定义多语言 Prompt 模板存储结构 `prompts/copy/{locale}.txt`
- [ ] 平台-语言映射配置
- [ ] 预留 `en-US`, `ja-JP`, `ko-KR` 接口
- [ ] Typecheck passes

---

## 8. Updated Technical Considerations

### 8.1 依赖安装
- OpenClaw: `npm install -g openclaw`
- baoyu-xhs-images: `pip install baoyu-xhs-images`
- anthropic: `pip install anthropic`
- Pillow: `pip install Pillow`
- SQLite: 内置（Python 3）
- ~~CrewAI: `pip install crewai`~~（可选，自实现 Supervisor 优先）

### 8.2 目录结构（更新）
```
jlpt-autopost/
├── agents/                    # Agent 定义
│   ├── leader.py              # Supervisor（审核、决策）
│   ├── query_agent.py         # 查询专家
│   ├── image_agent.py         # 图片专家
│   ├── copy_agent.py          # 文案专家
│   └── publish_agent.py       # 发布专家（异步版）
├── tools/                    # Agent 调用的工具
│   ├── database.py           # 数据库查询（统一接口）
│   ├── image_generator.py     # 图片生成
│   ├── copy_writer.py        # 文案生成
│   └── fallback.py           # Fallback 策略 ⭐新增
├── review/                    # Human-in-the-Loop 接口 ⭐新增
│   ├── base.py               # HumanReviewInterface 抽象基类
│   └── telegram.py           # Telegram 审核实现
├── i18n/                      # 多语言支持 ⭐新增
│   ├── base.py               # I18nCopyGenerator 基类
│   └── prompts/              # 多语言 Prompt 模板
│       ├── zh-CN.json        # 简体中文
│       ├── en-US.json        # 英语（预留）
│       └── ja-JP.json        # 日语（预留）
├── data/
│   ├── jlpt_vocab_db.json    # 词库（当前）
│   ├── vocabulary.db          # SQLite（未来）
│   └── publish_history.json
├── config/
│   └── profiles.json
├── assets/
│   ├── logo.png
│   └── hashtags.txt
├── prompts/                   # Prompt 库
│   ├── query_processor.txt   # 查询解析
│   ├── recheck.txt          # 简化审核
│   └── ...
├── output/
│   ├── cards/
│   └── optimized/
├── logs/
└── reports/
```

### 8.3 Leader 依赖缓解策略

为避免单点故障，Leader 采用以下策略：

1. **清晰 SOP**：按预设规则执行，不靠临场发挥
2. **职责简化**：只做关键决策（解析、审核），具体执行交给 Agent
3. **Fallback 机制**：Leader 失败时走兜底逻辑
4. **关键步骤人工确认**：P0 级别决策需人工介入

---

## 9. Migration Plan

### Phase 1: 最小可行方案（当前）
- [x] 自实现 Supervisor（不用 CrewAI）
- [x] 数据还在 JSON 文件里
- [x] 加 Query Processor 解析意图
- [x] 加 Review 机制

### Phase 2: 增强审核
- [ ] 完善各 Agent 的输出格式
- [ ] 细化 Review 标准
- [ ] 添加更多错误处理

### Phase 3: 数据库迁移
- [ ] 迁移 JSON 到 SQLite
- [ ] 实现真正的精确查询
- [ ] 添加索引优化

### Phase 4: CrewAI 集成（可选）
- [ ] 评估 CrewAI 依赖问题
- [ ] 如安装成功，迁移到 CrewAI
- [ ] 利用 CrewAI 的内置功能
