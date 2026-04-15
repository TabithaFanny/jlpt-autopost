#!/bin/bash
# 从 .env 文件加载环境变量并运行 Pipeline

# 加载 .env 文件
export $(grep -v '^#' .env | xargs)

# 显示配置（隐藏完整 API Key）
echo "=========================================="
echo "环境变量配置："
echo "ANTHROPIC_BASE_URL: $ANTHROPIC_BASE_URL"
echo "ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY:0:20}...${ANTHROPIC_API_KEY: -10}"
echo "=========================================="
echo ""

# 运行 Pipeline
python3 run.py "$@"
