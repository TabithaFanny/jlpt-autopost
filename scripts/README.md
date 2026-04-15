# JLPT 自动化发布系统 - 脚本使用说明

## 目录结构

```
scripts/
├── main/                           # 主要脚本
│   ├── generate_themed_content.py  # 生成主题内容（图片+文案）
│   └── optimize_xhs_copy.py        # 优化小红书文案
└── tests/                          # 测试脚本
    ├── test_full_pipeline.py       # 完整流程测试
    ├── test_thematic_cards.py      # 主题卡片测试
    ├── test_logo_integration.py    # Logo 集成测试
    └── ...
```

## 主要脚本

### 1. generate_themed_content.py

**功能**：生成指定主题的完整内容（单词数据 + 图片 + 文案）

**使用方法**：
```bash
cd /Volumes/E/jlpt-autopost
python3 scripts/main/generate_themed_content.py
```

**输出**：
```
output/04.01/{主题（单词）}/
├── words.json              # 单词数据
├── prompt_kawaii_cute.txt  # 生成图片的 prompt
├── card_kawaii_cute.png    # 生成的图片
├── copy.json               # 基础文案
└── copy_optimized.json     # 优化后文案
```

**配置**：
- API Key: 在脚本中已配置 NANOBANANA_API_KEY
- 主题: 默认生成 cooking, sports, study 三个主题
- 画风: 默认使用 kawaii_cute 风格

**自定义**：
修改脚本中的 `themes_to_generate` 和 `style` 变量。

---

### 2. optimize_xhs_copy.py

**功能**：使用 xiaohongshu-skills 专业技巧优化文案

**使用方法**：
```bash
cd /Volumes/E/jlpt-autopost
python3 scripts/main/optimize_xhs_copy.py
```

**应用技巧**：
1. **title-writing**: 数字+承诺框架，20字以内
2. **copywriting-skills**: Hook→Context→Value→Emotion→CTA
3. **seeding-copywriting**: 真实性、个人经验、情感连接

**输出**：
在每个主题目录下生成 `copy_optimized.json`

---

## 测试脚本

### test_full_pipeline.py

完整流程测试：Step 1 → Step 2 → Step 2.5 (Recheck) → Step 3

```bash
python3 scripts/tests/test_full_pipeline.py
```

### test_thematic_cards.py

测试主题卡片生成（不同风格）

```bash
python3 scripts/tests/test_thematic_cards.py
```

### test_logo_integration.py

测试 Logo 叠加功能

```bash
python3 scripts/tests/test_logo_integration.py
```

---

## 运行环境

### 依赖安装

```bash
pip install pillow requests anthropic
```

### API Keys

在 `.env` 文件中配置：
```bash
NANOBANANA_API_KEY=x-B6HlLahuyAXAZWKnxQdPbaNVBRcfRpvF7E9ldeHkB8lhokEO
ANTHROPIC_API_KEY=your_key_here
```

---

## 常见问题

### Q: 脚本找不到模块？

**A**: 确保在项目根目录运行脚本，或者添加路径：
```python
import sys
sys.path.insert(0, '/Volumes/E/jlpt-autopost')
```

### Q: API 调用失败？

**A**: 检查：
1. API Key 是否正确配置
2. 网络连接是否正常
3. API 配额是否用完

### Q: 生成的图片尺寸不对？

**A**: NanoBanana API 支持 4:5 宽高比，生成的图片会是 1856x2304，可以在后处理中调整。

---

## 开发指南

### 添加新主题

1. 在 `data/test_vocabulary.json` 添加新主题的单词
2. 在 `generate_themed_content.py` 的 `THEMES` 字典添加主题配置
3. 运行脚本生成内容

### 添加新画风

1. 在 `prompts/step2_image_generation/styles/` 创建新的 prompt 模板
2. 在 `generate_themed_content.py` 的 `PROMPT_TEMPLATES` 添加模板
3. 测试生成效果

### 修改文案风格

1. 查看 `prompts/step3_content_optimization/xhs_copy/` 的模板
2. 修改 `optimize_xhs_copy.py` 中的文案生成逻辑
3. 运行脚本测试效果

---

## 相关文档

- [Prompts 使用说明](../prompts/README.md)
- [PRD 产品需求文档](../docs/PRD.md)
- [代码审查](../docs/CODE_REVIEW.md)
