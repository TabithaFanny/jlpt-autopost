#!/usr/bin/env python3
"""
JLPT AutoPost - 入口脚本
用法: python run.py [--n 6] [--level N1]
"""

import sys
import os

# 确保 src 在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.main_pipeline import run_pipeline

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="JLPT AutoPost Pipeline")
    parser.add_argument("--vocab", default="data/jlpt_vocab_db.json", help="Vocabulary file path")
    parser.add_argument("--history", default="data/publish_history.json", help="History file path")
    parser.add_argument("--n", type=int, default=6, help="Number of words to publish")
    parser.add_argument("--level", default=None, help="JLPT level (N1/N2/N3)")
    parser.add_argument("--events", action="store_true", help="Enable event emission for Monitor Agent")

    args = parser.parse_args()

    result = run_pipeline(
        vocab_path=args.vocab,
        history_path=args.history,
        n_words=args.n,
        level=args.level,
        enable_events=args.events,
    )

    if result.get("status") == "success":
        print("\n[OK] Pipeline completed successfully!")
        sys.exit(0)
    else:
        print(f"\n[FAIL] Pipeline failed: {result.get('error')}")
        sys.exit(1)
