#!/usr/bin/env python3
"""
Monitor Agent 入口脚本

用法:
    python run_monitor.py                     # 自动检测后端
    python run_monitor.py --backend sqlite    # 强制使用 SQLite
    python run_monitor.py --poll-interval 0.1 # 更快的轮询
"""

import sys
import os

# 确保 src 在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.agents.monitor_agent import run_monitor

if __name__ == "__main__":
    run_monitor()
