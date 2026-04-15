# JLPT 自动化发布系统 - 目录结构

## 📁 整理后的目录结构

```
/Volumes/E/jlpt-autopost/
│
├── 📂 prompts/                      # ⭐ Prompt 模板库
│   ├── step2_image_generation/      # 图片生成 prompts
│   │   ├── styles/                  # 4种画风设定
│   │   │   ├── kawaii_cute.txt     # 可爱风格
│   │   │   ├── anime_line_art.txt  # 动漫线条风格
│   │   │   ├── flat_minimal.txt    # 扁平简约风格
│   │   │   └── hand_drawn_warm.txt # 手绘温暖风格
│   │   └── themes/                  # 主题模板（待扩展）
│   ├── step3_content_optimization/  # 内容优化 prompts
│   │   └── xhs_copy/                # 小红书文案模板
│   └── README.md                    # Prompt 使用说明
│
├── 📂 scripts/                      # ⭐ 脚本库
│   ├── main/                        # 主要脚本
│   │   ├── generate_themed_content.py  # 生成主题内容
│   │   └── optimize_xhs_copy.py        # 优化小红书文案
│   ├── tests/                       # 测试脚本
│   │   ├── test_full_pipeline.py   # 完整流程测试
│   │   ├── test_thematic_cards.py  # 主题卡片测试
│   │   └── ...                      # 其他测试脚本
│   └── README.md                    # 脚本使用说明
│
├── 📂 src/                          # 核心代码
│   ├── step0_health_check.py       # Step 0: 健康检查
│   ├── step1_data_processing.py    # Step 1: 数据处理
│   ├── step2_card_generation.py    # Step 2: 卡片生成
│   ├── step3_content_optimization.py # Step 3: 内容优化
│   ├── step4_publishing.py         # Step 4: 多平台发布
│   ├── step5_monitoring.py         # Step 5: 监控报告
│   ├── image_generator_service.py  # 图片生成服务
│   ├── main_pipeline.py            # 主流程
│   ├── agents/                      # Agent 模块
│   ├── events/                      # 事件系统
│   └── legacy/                      # 旧代码（待清理）
│
├── 📂 data/                         # 数据
│   ├── test_vocabulary.json        # 测试词汇库（50个单词）
│   └── ...
│
├── 📂 output/                       # 输出目录
│   ├── 04.01/                       # 按日期组织的输出
│   │   ├── 料理の動詞（单词）/
│   │   ├── 運動の動詞（单词）/
│   │   └── 学習の動詞（单词）/
│   ├── cards/                       # 单词卡片
│   ├── thematic_cards/              # 主题卡片
│   ├── optimized/                   # 优化后的内容
│   └── copy/                        # 文案
│
├── 📂 docs/                         # ⭐ 文档
│   ├── PRD.md                       # 产品需求文档
│   ├── PRD-review.md                # PRD 审查
│   ├── CODE_REVIEW.md               # 代码审查
│   ├── MONITOR_AGENT_GUIDE.md       # Monitor Agent 指南
│   ├── MINIMAX_SETUP.md             # MiniMax 配置
│   ├── TODO.md                      # 待办事项
│   └── WORKFLOW_GUIDE.md            # 工作流程指南
│
├── 📂 config/                       # 配置文件
│   └── profiles.example.json       # 多平台账号配置示例
│
├── 📂 assets/                       # 资源文件
│   └── logo.png                     # Logo 文件
│
├── 📂 logs/                         # 日志
│   └── ...
│
├── 📂 reports/                      # 报告
│   └── ...
│
├── 📄 .env                          # 环境变量（API Keys）
├── 📄 run.py                        # 主入口脚本
├── 📄 run_monitor.py                # Monitor Agent 入口
├── 📄 run_with_env.sh               # 启动脚本（带环境变量）
└── 📄 run_monitor_with_env.sh       # Monitor 启动脚本
```

---

## 🎯 核心目录说明

### 1. prompts/ - Prompt 模板库

**用途**：存储所有 prompt 模板，按步骤和功能分类

**特点**：
- 每个 prompt 都有详细的变量说明和使用场景
- 支持多种画风和主题
- 易于维护和扩展

**使用**：参考 `prompts/README.md`

---

### 2. scripts/ - 脚本库

**用途**：存储所有可执行脚本

**分类**：
- `main/`: 生产环境使用的主要脚本
- `tests/`: 测试和验证脚本

**使用**：参考 `scripts/README.md`

---

### 3. src/ - 核心代码

**用途**：核心业务逻辑

**结构**：
- `step0-5`: 5 个主要步骤的实现
- `image_generator_service.py`: 图片生成服务抽象层
- `main_pipeline.py`: 主流程编排
- `agents/`: Monitor Agent 等
- `events/`: 事件系统（用于实时监控）

---

### 4. output/ - 输出目录

**用途**：存储所有生成的内容

**组织方式**：
- 按日期组织：`04.01/`, `04.02/` 等
- 按主题组织：`{主题（单词）}/`
- 每个主题包含：words.json, prompt.txt, card.png, copy.json

---

### 5. docs/ - 文档

**用途**：项目文档和指南

**包含**：
- 产品需求文档（PRD）
- 代码审查
- 工作流程指南
- 配置说明

---

## 🚀 快速开始

### 生成主题内容

```bash
cd /Volumes/E/jlpt-autopost
python3 scripts/main/generate_themed_content.py
```

### 优化文案

```bash
python3 scripts/main/optimize_xhs_copy.py
```

### 运行完整流程

```bash
python3 run.py --n 6 --level N1
```

---

## 📝 维护指南

### 添加新 Prompt

1. 在 `prompts/` 对应目录创建新文件
2. 按照现有格式编写 prompt
3. 更新 `prompts/README.md`

### 添加新脚本

1. 在 `scripts/main/` 或 `scripts/tests/` 创建脚本
2. 添加使用说明到 `scripts/README.md`

### 更新文档

1. 在 `docs/` 目录更新对应文档
2. 保持文档与代码同步

---

## 🔑 API Keys

在 `.env` 文件中配置：

```bash
NANOBANANA_API_KEY=x-B6HlLahuyAXAZWKnxQdPbaNVBRcfRpvF7E9ldeHkB8lhokEO
ANTHROPIC_API_KEY=your_key_here
```

**重要**：不要将 `.env` 文件提交到 Git！

---

## 📊 当前状态

- ✅ 目录结构已整理
- ✅ Prompt 模板已分类存储
- ✅ 脚本已分类管理
- ✅ 文档已集中存放
- ✅ 临时文件已清理

---

## 🔗 相关链接

- [Prompts 使用说明](./prompts/README.md)
- [Scripts 使用说明](./scripts/README.md)
- [PRD 产品需求文档](./docs/PRD.md)
- [工作流程指南](./docs/WORKFLOW_GUIDE.md)
