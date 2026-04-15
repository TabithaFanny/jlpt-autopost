# MiniMax API 配置指南

## 概述

MiniMax 提供 **Anthropic API 兼容模式**，JLPT Pipeline 可以直接使用 MiniMax API，无需修改代码。

---

## 步骤 1: 获取 API Key

### 1.1 注册/登录

访问 [MiniMax 开放平台](https://platform.minimaxi.com/login) 注册账户

### 1.2 创建 API Key

有两种方式：

**方式 1: 按量付费（推荐用于测试）**
- 访问 [接口密钥 > 创建新的 API Key](https://platform.minimaxi.com/user-center/basic-information/interface-key)
- 点击"创建新的 API Key"
- 复制生成的 API Key（只显示一次，请妥善保存）

**方式 2: Token Plan（推荐用于生产）**
- 访问 [接口密钥 > 创建 Token Plan Key](https://platform.minimaxi.com/user-center/basic-information/interface-key)
- 选择合适的套餐（Starter 29元/月，Plus 49元/月，Max 119元/月）
- 创建 Token Plan Key

### 1.3 账户充值（按量付费需要）

访问 [账户管理 > 余额](https://platform.minimaxi.com/user-center/payment/balance) 充值

---

## 步骤 2: 配置环境变量

### 2.1 临时配置（当前终端有效）

```bash
# 设置 MiniMax API 端点（Anthropic 兼容模式）
export ANTHROPIC_BASE_URL=https://api.minimaxi.com/anthropic

# 设置 API Key（替换为你的实际 Key）
export ANTHROPIC_API_KEY=your_minimax_api_key_here

# 可选：Telegram 告警配置
export TELEGRAM_BOT_TOKEN=your_telegram_bot_token
export TELEGRAM_CHAT_ID=your_telegram_chat_id
```

### 2.2 永久配置（推荐）

**macOS/Linux (bash/zsh)**

```bash
# 编辑配置文件
nano ~/.zshrc  # 或 ~/.bashrc

# 添加以下内容
export ANTHROPIC_BASE_URL=https://api.minimaxi.com/anthropic
export ANTHROPIC_API_KEY=your_minimax_api_key_here
export TELEGRAM_BOT_TOKEN=your_telegram_bot_token  # 可选
export TELEGRAM_CHAT_ID=your_telegram_chat_id      # 可选

# 保存后重新加载
source ~/.zshrc  # 或 source ~/.bashrc
```

**使用 .env 文件（推荐用于项目）**

```bash
# 在项目根目录创建 .env 文件
cd /Volumes/E/jlpt-autopost
cat > .env << 'EOF'
ANTHROPIC_BASE_URL=https://api.minimaxi.com/anthropic
ANTHROPIC_API_KEY=your_minimax_api_key_here
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id
EOF

# 安装 python-dotenv（如果还没安装）
pip3 install python-dotenv

# 在 run.py 开头添加（如果还没有）
from dotenv import load_dotenv
load_dotenv()
```

---

## 步骤 3: 验证配置

### 3.1 检查环境变量

```bash
cd /Volumes/E/jlpt-autopost

# 检查是否已设置
echo "ANTHROPIC_BASE_URL: $ANTHROPIC_BASE_URL"
echo "ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY:0:10}..."  # 只显示前 10 个字符
```

### 3.2 测试 API 连接

```bash
# 运行健康检查
python3 -c "
import os
from src.step0_health_check import run_health_check

# 检查环境变量
print(f'ANTHROPIC_BASE_URL: {os.environ.get(\"ANTHROPIC_BASE_URL\")}')
print(f'ANTHROPIC_API_KEY: {os.environ.get(\"ANTHROPIC_API_KEY\", \"\")[:10]}...')

# 运行健康检查
result = run_health_check()
print(f'Health check result: {result}')
"
```

---

## 步骤 4: 小规模测试

### 4.1 启动 Monitor Agent（终端 1）

```bash
cd /Volumes/E/jlpt-autopost
python3 run_monitor.py --backend sqlite --poll-interval 0.1
```

### 4.2 运行小规模测试（终端 2）

```bash
cd /Volumes/E/jlpt-autopost

# 测试 1: 最小规模（2 个单词，N3 级别）
python3 run.py --n 2 --level N3 --events

# 如果成功，测试 2: 中等规模（6 个单词，N1 级别）
python3 run.py --n 6 --level N1 --events
```

### 4.3 观察 Monitor Agent 输出

Monitor Agent 应该显示：
- ✅ Pipeline 启动事件
- ✅ 各步骤进度
- ✅ Profile 发布状态
- ✅ 成功/失败统计

---

## 步骤 5: 故障排查

### 问题 1: API Key 无效

**症状**：
```
[ERROR] Anthropic API error: 401 Unauthorized
```

**解决**：
1. 检查 API Key 是否正确复制（没有多余空格）
2. 确认 API Key 是否已激活
3. 检查账户余额是否充足（按量付费）

### 问题 2: 端点连接失败

**症状**：
```
[ERROR] Connection timeout
```

**解决**：
1. 检查网络连接
2. 确认 `ANTHROPIC_BASE_URL` 是否正确设置
3. 尝试直接访问 https://api.minimaxi.com/anthropic

### 问题 3: 速率限制

**症状**：
```
[ERROR] Rate limit exceeded
```

**解决**：
1. 降低并发数（减少 profile 数量）
2. 增加延迟时间
3. 升级到更高的 Token Plan

---

## MiniMax 模型信息

### 可用模型

- **M2.7**: 最新模型，性能最强
- **M2-her**: 专注于编程和 Agent 任务
- **M2.5**: 上一代模型

### 定价（按量付费）

参考 [MiniMax 定价页面](https://platform.minimaxi.com/docs/pricing)

### Token Plan 套餐

| 套餐 | 价格 | Prompts 限制 |
|------|------|-------------|
| Starter | 29元/月 | 40 prompts / 5小时 |
| Plus | 49元/月 | 100 prompts / 5小时 |
| Max | 119元/月 | 300 prompts / 5小时 |

---

## 与 Anthropic API 的区别

### 相同点

- ✅ API 接口完全兼容
- ✅ SDK 无需修改
- ✅ 请求/响应格式一致

### 不同点

- 🔄 端点 URL 不同（`https://api.minimaxi.com/anthropic`）
- 🔄 模型名称不同（M2.7 vs Claude）
- 🔄 定价策略不同

---

## 生产环境建议

1. **使用 Token Plan**：更稳定，成本可控
2. **配置 Telegram 告警**：实时监控发布状态
3. **设置合理的重试策略**：避免速率限制
4. **定期检查账户余额**：避免服务中断
5. **使用 .env 文件**：避免 API Key 泄露

---

## 参考资源

- [MiniMax 开放平台](https://platform.minimaxi.com/)
- [MiniMax 文档](https://platform.minimaxi.com/docs)
- [Anthropic API 兼容说明](https://platform.minimaxi.com/docs/anthropic-api)
- [定价详情](https://platform.minimaxi.com/docs/pricing)

---

## 快速命令参考

```bash
# 1. 设置环境变量
export ANTHROPIC_BASE_URL=https://api.minimaxi.com/anthropic
export ANTHROPIC_API_KEY=your_key_here

# 2. 验证配置
echo $ANTHROPIC_BASE_URL
echo ${ANTHROPIC_API_KEY:0:10}...

# 3. 启动 Monitor Agent
python3 run_monitor.py --backend sqlite --poll-interval 0.1

# 4. 运行测试（另一个终端）
python3 run.py --n 2 --level N3 --events
```

---

**准备好了吗？按照上述步骤配置后，就可以开始真实 API 测试了！** 🚀
