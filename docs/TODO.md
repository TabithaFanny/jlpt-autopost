# JLPT AutoPost - 待办清单

**最后更新**：2026-04-02

---

## 📋 需求概览

| 方向 | 目标 | 状态 |
|------|------|------|
| 架构升级 | Hierarchical Agent Team | ✅ 已完成 |
| 数据层 | 精确查询（接数据库） | ⏳ 待开始 |
| 审核机制 | Leader 审核 + 打回重做 | ✅ 已完成 |
| Prompt 改造 | Query Processor + 简化 Recheck | ⏳ 待开始 |

---

## 🔴 P0 - 核心架构（现在就能做）

### 1. Query Processor
**任务**：解析自然语言 → 查询条件

- [x] 实现 `Supervisor._parse_intent()` 方法
  - 支持分类查询（做饭动词、N3词汇）
  - 支持级别查询（N1/N2/N3）
  - 支持混合查询（做饭+N3）
  - 支持随机查询（随便来6个）
- [x] 测试解析逻辑
- [ ] 编写单元测试

**预计时间**：1 小时

---

### 2. Supervisor 框架
**任务**：实现 Leader Agent 协调逻辑

- [x] 创建 `agents/supervisor.py`
  - 意图解析
  - 任务分配
  - 结果审核
  - 打回重做机制（最多3次）
- [x] 创建 `agents/base.py`（Agent 基类）
- [x] 定义 Agent 接口规范

**预计时间**：2-3 小时

---

### 3. 子 Agent 定义
**任务**：定义各 Agent 角色

- [x] `agents/query_agent.py` - 查询专家
- [x] `agents/image_agent.py` - 图片专家
- [x] `agents/copy_agent.py` - 文案专家
- [ ] `agents/publish_agent.py` - 发布专家

**预计时间**：2 小时

---

### 4. Tools 接口
**任务**：定义 Agent 调用的工具

- [ ] `tools/database.py` - 数据库查询接口
  - JSON 模式（当前）
  - SQLite 模式（未来）
  - 统一接口：`query_vocabulary(category, level, limit)`
- [ ] `tools/image_generator.py` - 图片生成工具
- [ ] `tools/copy_writer.py` - 文案生成工具

**预计时间**：2 小时

---

### 5. Recheck Prompt 简化
**任务**：去掉 AI 做不了的检查项

- [ ] 重写 `prompts/recheck_prompts.txt`
  - 只保留 AI 能判断的：
    - ✅ 词汇数量
    - ✅ 主题一致性
    - ✅ 无重复
    - ✅ 词汇可读性
  - 删除：
    - ❌ 图片分辨率
    - ❌ 色彩和谐度
    - ❌ 文件尺寸

**预计时间**：30 分钟

---

### 6. PRD 更新
**任务**：同步最新架构设计

- [ ] 补充 US-016~US-019
- [ ] 更新架构章节
- [ ] 补充 Migration Plan

**预计时间**：30 分钟

---

## 🟡 P1 - 依赖用户

### 7. 词汇数据整理
**任务**：按 Schema 整理数据

**需要洛提供**：
- [ ] 按 Schema 格式整理词汇
- [ ] 补充 word_id、category、tags 字段
- [ ] 上传到 `data/jlpt_vocab_db.json`

**Schema**：
```json
{
  "id": "jlpt_n3_001",
  "word": "切る",
  "kana": "るか",
  "katakana": "キル",
  "romaji": "kiru",
  "meaning_en": "cut",
  "meaning_cn": "切、切割",
  "level": "N3",
  "category": "cooking",
  "tags": ["做饭", "动词", "厨房"],
  "scene": "厨房",
  "example": "野菜を切る",
  "example_translation": "切蔬菜"
}
```

**Category 分类**：
- cooking（做饭）、sports（运动）、study（学习）
- daily_life（日常）、emotions（情感）
- business（商务）、travel（旅行）

**预计时间**：洛来整理

---

### 8. 图片 Prompt 润色
**任务**：润色图片生成 Prompt

**需要洛提供**：
- [ ] 润色好的图片生成 prompt
- [ ] 主题专属元素
- [ ] 配色方案

**预计时间**：洛来做

---

### 9. Logo 文件夹
**任务**：建立 Logo 管理

**需要洛提供**：
- [ ] 创建 `assets/logos/` 文件夹
- [ ] 放入 Logo 文件
- [ ] 更新代码路径

**预计时间**：洛来做

---

## 🟢 P2 - 未来版本

### 10. CrewAI 集成（可选）
**评估是否需要**：
- [ ] 当前自实现 Supervisor 是否够用
- [ ] CrewAI 依赖问题能否解决

**状态**：可选，先用自实现

---

### 11. SQLite 迁移
**任务**：从 JSON 迁移到 SQLite

- [ ] 设计数据库 Schema
- [ ] 编写迁移脚本
- [ ] 测试查询性能

**预计时间**：2 小时

---

### 12. 日志与监控
**任务**：完善可观测性

- [ ] 结构化日志
- [ ] 任务追踪
- [ ] 异常告警

**预计时间**：2 小时

---

## 📊 执行顺序

```
第一周：
1. Query Processor（1h）✅
2. Supervisor 框架（3h）✅
3. 子 Agent 定义（2h）✅
4. Tools 接口（2h）🔄 进行中
5. Recheck 简化（30m）⏳ 待开始
6. PRD 更新（30m）⏳ 待开始

等洛：
7. 词汇数据整理
8. 图片 Prompt 润色
9. Logo 文件夹

第二周：
10. 完整流程测试
11. 调试优化
```

---

## ❌ 删除/搁置

- [ ] Logo 叠加（等洛提供 Logo）
- [ ] CrewAI 集成（先自实现）
- [ ] 多平台发布（等基础完成）
- [ ] 视频生成（Non-Goal）

---

## 🤔 待确认

1. Supervisor 用 CrewAI 还是自实现？
2. 数据库用 JSON 还是 SQLite？
3. 图片 Prompt 风格偏好？
