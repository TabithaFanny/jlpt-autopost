# Prompt 模板使用说明

## 📁 目录结构

```
prompts/
├── step1_data_processing/              # Step 1: 数据处理
│   ├── theme_selection.txt            # ⭐ 主题选择
│   ├── vocabulary_selection.txt       # ⭐ 词汇选择
│   └── level_classification.txt       # ⭐ JLPT 级别分类
│
├── step2_image_generation/            # Step 2: 图片生成
│   ├── style_selection.txt            # ⭐ 画风选择
│   ├── layout/                        # ⭐ 排版布局
│   │   └── layout_rules.txt
│   ├── styles/                        # ⭐ 4种画风详细 Prompt
│   │   ├── kawaii_cute.txt           # 可爱风格
│   │   ├── anime_line_art.txt        # 动漫线条风格
│   │   ├── flat_minimal.txt          # 扁平简约风格
│   │   └── hand_drawn_warm.txt       # 手绘温暖风格
│   └── themes/                        # ⭐ 主题专属 Prompt
│       └── cooking.txt               # 料理主题
│
├── step2.5_quality_check/             # Step 2.5: 质量检查
│   ├── recheck_prompts.txt            # ⭐ 图片质量检查
│   └── xhs_copy_check.txt            # ⭐ 小红书文案检查
│
├── step3_content_optimization/        # Step 3: 内容优化
│   ├── xhs_copy/                      # ⭐ 小红书文案
│   │   └── generation.txt            # 文案生成
│   └── logo/                          # ⭐ Logo 叠加
│       └── overlay_rules.txt
│
├── step4_publishing/                  # Step 4: 多平台发布
│   └── opencli_commands.txt          # ⭐ OpenCLI 发布命令
│
└── common/                            # 通用
    └── logging_format.txt            # ⭐ 日志格式
```

---

## 🎯 使用指南

### Step 1: 数据处理

#### 1.1 主题选择 (theme_selection.txt)
**触发事件**：每日内容生成流程的第一步

**作用**：根据规则选择当日主题

**决策因素**：
- 轮换规则（不连续3天相同）
- 每周覆盖3+不同类型
- 节假日/周末偏向 travel、daily_life
- 周一偏向 study、sports

**→ 使用**：确定当日主题（cooking/sports/study/daily_life/emotions/business/travel）

---

#### 1.2 词汇选择 (vocabulary_selection.txt)
**触发事件**：主题确定后，从词库选择词汇

**选择标准**：
1. 频率原则（高频优先）
2. 实用性原则（场景实用）
3. 多样性原则（避免重复）
4. 学习曲线（简单在前）

**输出**：6个精选词汇（含假名、例句）

---

#### 1.3 JLPT 级别分类 (level_classification.txt)
**触发事件**：新词汇入库或级别校正

**判断依据**：
- 汉字难度
- 词汇长度
- 使用场景
- 动词类型
- 复合程度

---

### Step 2: 图片生成

#### 2.1 画风选择 (style_selection.txt)
**触发事件**：需要为内容选择最适合的视觉风格

**4种画风**：

| 画风 | 特点 | 适用场景 | 目标平台 |
|------|------|----------|----------|
| kawaii_cute | 柔和色彩、圆润可爱 | 女性用户、入门内容 | 小红书、Instagram |
| anime_line_art | 黑白线条、动作清晰 | 二次元、动作词汇 | B站、动漫社区 |
| flat_minimal | 极简几何、大量留白 | 商务、专业内容 | LinkedIn |
| hand_drawn_warm | 手绘质感、温暖色调 | 教科书、备考资料 | 教育平台 |

**决策树**：
```
词汇类型=动词 → Anime Line Art（动作pose）
主题=温暖/治愈 → Hand Drawn Warm
主题=时尚/潮流 → Kawaii Cute
平台=商务 → Flat Minimal
默认 → Kawaii Cute（视觉冲击强）
```

---

#### 2.2 排版布局 (layout_rules.txt)
**触发事件**：图片生成前确定布局方式

**布局类型**：

| 布局 | 行x列 | 适用场景 |
|------|-------|----------|
| 2x3 网格 | 2x3 | 词汇展示（推荐） |
| 3x2 网格 | 3x2 | 短词汇 |
| 竖向列表 | 1x6 | 长词汇、详细说明 |
| 混合布局 | - | 品牌展示 |

**平台适配**：
- 小红书 → 2x3 网格
- Instagram → 混合布局
- Twitter → 竖向列表

---

#### 2.3 主题专属 Prompt (themes/cooking.txt)
**触发事件**：根据主题增强 prompt 的相关性

**主题元素**：
- 场景物品
- 配色方案
- 装饰元素
- 例句场景

---

#### 2.4 4种画风详细 Prompt (styles/*.txt)
**触发事件**：最终图片生成

**变量说明**：
- `{theme_cn}`: 主题中文名
- `{theme_en}`: 主题英文名
- `{vocab_list}`: 词汇列表
- `{vocab_cards_detailed}`: 详细单词卡片描述

---

### Step 2.5: 质量检查

#### 2.5.1 图片质量检查 (recheck_prompts.txt)
**触发事件**：图片生成完成后

**检查项目**（13项）：
1. 文件存在性
2. 文件大小（>100KB）
3. 图片尺寸（1080x1350）
4. 图片格式
5. 词汇数量（6个）
6. 无重复词汇
7. 词汇可读性
8. 主题一致性
9. 文字重叠检查
10. 色彩和谐度
11. 品牌可见性
12. 无不当内容
13. 版权清晰

**通过标准**：
- 基础检查：100% 通过
- 规格检查：100% 通过
- 内容质量：≥80%
- 视觉质量：≥80%
- 合规性：100%

---

#### 2.5.2 小红书文案检查 (xhs_copy_check.txt)
**触发事件**：文案生成完成后

**审核项目**：
- 标题（长度、结构、吸引力）
- 正文（结构、长度、emoji、语气）
- 标签（数量、相关性、组合）
- 合规性（禁用词、误导性、广告披露）

**通过标准**：
- 标题：≥80%
- 正文：≥80%
- 标签：100%
- 合规性：100%

---

### Step 3: 内容优化

#### 3.1 小红书文案生成 (xhs_copy/generation.txt)
**触发事件**：需要生成小红书文案

**结构**：
```
标题（20字内，数字+承诺）
正文（Hook→Context→词汇→Value→Emotion→CTA）
标签（15-20个）
```

**语气**：
- 对话式
- 情感丰富
- 短句为主
- emoji 点缀

---

#### 3.2 Logo 叠加 (logo/overlay_rules.txt)
**触发事件**：图片添加品牌水印

**位置选项**：
- bottom-right（推荐）
- bottom-left
- top-right
- top-left

**参数**：
- 尺寸：100x100px
- 透明度：90%
- 边距：20px

---

### Step 4: 多平台发布

#### 4.1 OpenCLI 发布命令 (opencli_commands.txt)
**触发事件**：内容发布到多平台

**平台支持**：
- 小红书 (xiaohongshu)
- Instagram
- Twitter/X

**发布策略**：
1. 同步发布（统一形象）
2. 阶梯发布（推荐，测试优化）
3. 差异化发布（最大化效果）

---

### Common: 日志格式 (logging_format.txt)
**触发事件**：工作流程日志记录

**日志级别**：
- INFO：正常流程
- WARN：警告
- ERROR：错误
- SUCCESS：成功

---

## 🔄 流程关联图

```
┌─────────────────────────────────────────────────────────────┐
│                    每日内容生成流程                          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 0: 健康检查                                             │
│ - API 状态验证                                               │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 1: 数据处理                                             │
│ 1. theme_selection.txt → 选择主题                           │
│ 2. vocabulary_selection.txt → 选择6个词汇                    │
│ 3. level_classification.txt → 级别分类（按需）               │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 2: 图片生成                                             │
│ 1. style_selection.txt → 选择画风                           │
│ 2. layout_rules.txt → 确定布局                             │
│ 3. themes/cooking.txt → 主题专属元素                        │
│ 4. styles/kawaii_cute.txt → 最终 Prompt                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 2.5: 质量检查                                           │
│ 1. recheck_prompts.txt → 图片质量检查                       │
│ 2. xhs_copy_check.txt → 文案质量检查                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 3: 内容优化                                             │
│ 1. logo/overlay_rules.txt → Logo 叠加                       │
│ 2. xhs_copy/generation.txt → 小红书文案                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 4: 多平台发布                                           │
│ 1. opencli_commands.txt → 多平台发布                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 5: 监控报告                                             │
│ - 发布数据监控                                               │
│ - 效果分析                                                   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📝 维护指南

### 添加新主题
1. 在 `themes/` 创建新主题文件
2. 定义主题元素（场景、配色、装饰）
3. 更新 `theme_selection.txt` 候选列表

### 添加新画风
1. 在 `styles/` 创建新画风文件
2. 包含详细描述和变量说明
3. 更新 `style_selection.txt` 决策树

### 添加新检查项
1. 在对应检查 prompt 中添加
2. 更新检查数量和通过标准
3. 更新文档

---

## 🔑 API Key 配置

```bash
# .env 文件
NANOBANANA_API_KEY=x-B6HlLahuyAXAZWKnxQdPbaNVBRcfRpvF7E9ldeHkB8lhokEO
ANTHROPIC_API_KEY=your_key_here
```

---

## 📚 相关文档

- [PROJECT_STRUCTURE.md](../PROJECT_STRUCTURE.md) - 项目结构总览
- [Scripts 使用说明](../scripts/README.md) - 脚本使用
- [PRD 产品需求文档](../docs/PRD.md) - 产品需求
