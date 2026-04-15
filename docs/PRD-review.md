# PRD Review: JLPT 日语闪卡自动化发布系统

## Review 日期: 2026-04-01

---

## 整体评价

文档结构完整、细节丰富，适合业务交付。但**不符合 AI 自动化执行（Ralph loop）的格式要求**。

---

## 主要问题

### 1. 缺少 User Stories (US-XXX 格式)

PRD 中没有将需求拆分为可执行的 User Stories。

当前内容是**功能规格**，但 Ralph 需要的是：

```
### US-001: [标题]
**Description:** As a [user], I want [feature] so that [benefit].
**Acceptance Criteria:**
- [ ] 可验证的标准
- [ ] Typecheck passes
```

### 2. 缺少故事拆分

文档有 Step 0-5，但没有拆成**每个能在 10 分钟内完成**的小任务。

示例：
- 当前：Step 4 多平台发布
- 需要拆成：US-004: Instagram 发布单账号、US-005: 小红书发布、US-006: 视频号发布...

### 3. 验收标准不够具体

"成功率 >= 95%" 这种指标无法直接验证。

需要改成：
- "publish_all() 返回 success_count >= 5/6"
- "retry 机制触发后最终成功"

---

## 建议的重构格式

### PRD 结构应该是：

```markdown
# PRD: [项目名称]

## 1. Introduction
[项目概述]

## 2. Goals
- [ ] 具体可测量的目标

## 3. User Stories

### US-001: [标题]
**Description:** As a [user], I want [feature] so that [benefit].

**Acceptance Criteria:**
- [ ] 具体可验证的标准 1
- [ ] 具体可验证的标准 2
- [ ] Typecheck passes

### US-002: [标题]
...

## 4. Non-Goals
- 不包含 XXX
- 不包含 YYY

## 5. Technical Considerations
[已知约束和复用组件]
```

---

## 可保留的优点

- ✅ 7 层风控设计很完善
- ✅ 成本估算清晰
- ✅ 技术栈选型合理
- ✅ 风险与缓解措施对应

---

## 下一步

如果要用这个 PRD 跑 Ralph loop，需要重构为 US-XXX 格式。

建议拆分：
1. 基础设施检查 (Step 0) → US-001
2. 数据处理 (Step 1) → US-002
3. 图片生成 (Step 2) → US-003
4. 内容优化 (Step 3) → US-004
5. 多平台发布 (Step 4) → 拆成 US-005~US-007
6. 监控报告 (Step 5) → US-008
