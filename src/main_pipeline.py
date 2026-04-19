"""
US-015: 完整流水线整合
将所有步骤串联成完整的自动化流程
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

# 导入所有步骤（相对导入）
from .step0_health_check import run_health_check, HealthChecker
from .step1_data_processing import VocabLoader, FlashcardGenerator, sample_new_words, generate_flashcard_json
from .step2_card_generation import generate_thematic_card
# from .legacy.single_word_card_generator import FlashcardImageGenerator, generate_all_cards  # 旧的单词卡生成器（已废弃）
from .step3_content_optimization import ContentOptimizer, LeadCardGenerator, XHSCopyGenerator, optimize_all_cards, generate_lead_image, generate_copy
from .step4_publishing import MultiProfilePublisher, publish_all
from .step5_monitoring import DailyReportGenerator, AlertManager, generate_report, send_telegram_summary

# 事件系统（可选）
from .events import EventQueue, EventEmitter, EventType


class JLPTPipeline:
    """JLPT 自动发布完整流水线"""

    def __init__(
        self,
        vocab_path: str = "data/jlpt_vocab_db.json",
        history_path: str = "data/publish_history.json",
        output_dir: str = "output",
        logs_dir: str = "logs",
        reports_dir: str = "reports",
        n_words: int = 6,
        level: Optional[str] = None,
        enable_events: bool = False,
        event_queue: EventQueue = None,
    ):
        self.vocab_path = vocab_path
        self.history_path = history_path
        self.output_dir = Path(output_dir)
        self.logs_dir = Path(logs_dir)
        self.reports_dir = Path(reports_dir)
        self.n_words = n_words
        self.level = level

        # 事件发射器（可选）
        self._enable_events = enable_events
        if enable_events:
            self._event_queue = event_queue or EventQueue()
            self.events = EventEmitter(self._event_queue, enabled=True)
        else:
            self._event_queue = None
            self.events = None

        # 初始化各模块
        self.vocab_loader = VocabLoader(vocab_path, history_path)
        self.content_optimizer = ContentOptimizer(output_dir=str(self.output_dir / "optimized"))
        self.lead_generator = LeadCardGenerator()
        self.multi_publisher = MultiProfilePublisher(screenshot_dir=str(self.logs_dir))
        self.alert_manager = AlertManager()
        self.report_generator = DailyReportGenerator(reports_dir=self.reports_dir)

        # 状态
        self.cards_data = []
        self.optimized_paths = []
        self.lead_card_path = None
        self.copy_data = None
        self.publish_results = []

    def check_env(self) -> bool:
        """检查必要环境变量"""
        if not os.environ.get("ANTHROPIC_API_KEY") and os.environ.get("ANTHROPIC_AUTH_TOKEN"):
            os.environ["ANTHROPIC_API_KEY"] = os.environ["ANTHROPIC_AUTH_TOKEN"]
            print("[INFO] Using ANTHROPIC_AUTH_TOKEN as ANTHROPIC_API_KEY")

        required = {
            "ANTHROPIC_API_KEY": os.environ.get("ANTHROPIC_API_KEY"),
        }
        missing = [k for k, v in required.items() if not v]
        if missing:
            print(f"[FATAL] Missing env vars: {missing}")
            return False
        print(f"[OK] Environment variables checked")
        return True

    def step0_health_check(self) -> bool:
        """US-001: 健康检查"""
        print("\n" + "=" * 60)
        print("STEP 0: Health Check")
        print("=" * 60)

        result = run_health_check()
        if not result.get("can_continue"):
            print("[FATAL] Health check failed, cannot continue")
            return False
        return True

    def step1_load_and_sample(self) -> list[dict]:
        """US-002: 词库加载与抽样"""
        print("\n" + "=" * 60)
        print("STEP 1: Load Vocabulary & Sample Words")
        print("=" * 60)

        vocab = self.vocab_loader.load_vocab()
        recent_filtered = self.vocab_loader.filter_recent(vocab, days=30)
        words = self.vocab_loader.sample_words(recent_filtered, n=self.n_words, level=self.level)

        print(f"\nSampled {len(words)} words:")
        for w in words:
            print(f"  - {w.get('word')} ({w.get('kana')}) [{w.get('level')}]")

        return words

    def step2_generate_flashcards(self, words: list[dict]) -> list[dict]:
        """US-003: AI 生成闪卡 JSON（含 visual_prompt_en）"""
        print("\n" + "=" * 60)
        print("STEP 2: Generate Flashcard JSON with Visual Prompts")
        print("=" * 60)

        cards = generate_flashcard_json(words, level=self.level or "N1")
        self.cards_data = cards

        print(f"\nGenerated {len(cards)} flashcards:")
        for c in cards:
            print(f"  - {c.get('word')} | visual: {c.get('visual_prompt_en', '')[:40]}...")

        return cards

    def step3_generate_images(self, cards: list[dict]) -> list[Path]:
        """US-004: 生成闪卡图片（分层合成）"""
        print("\n" + "=" * 60)
        print("STEP 3: Generate Flashcard Images (Layered Synthesis)")
        print("=" * 60)

        # 新架构下 Step 2 的图片入口是 thematic card 生成器，返回单图路径
        paths = [generate_thematic_card(cards, theme="general")]
        self.optimized_paths = paths

        print(f"\nGenerated {len(paths)} images:")
        for p in paths:
            print(f"  - {p}")

        return paths

    def step4_optimize_content(self, card_paths: list[Path]) -> list[Path]:
        """US-005: Logo 和 Hashtag 叠加"""
        print("\n" + "=" * 60)
        print("STEP 4: Content Optimization (Logo + Hashtag Overlay)")
        print("=" * 60)

        optimized = optimize_all_cards(card_paths)
        self.optimized_paths = optimized

        print(f"\nOptimized {len(optimized)} cards:")
        for p in optimized:
            print(f"  - {p}")

        return optimized

    def step5_generate_lead_card(self, cards: list[dict]) -> Path:
        """US-006: 生成引流图"""
        print("\n" + "=" * 60)
        print("STEP 5: Generate Lead Card (引流图)")
        print("=" * 60)

        date = datetime.now().strftime("%Y-%m-%d")
        lead_path = generate_lead_image(cards, date)
        self.lead_card_path = lead_path

        print(f"\nLead card generated: {lead_path}")
        return lead_path

    def step6_generate_xhs_copy(self, cards: list[dict]) -> dict:
        """US-007: 生成小红书文案"""
        print("\n" + "=" * 60)
        print("STEP 6: Generate Xiaohongshu Copy")
        print("=" * 60)

        copy = generate_copy(cards, level=self.level or "N1")
        self.copy_data = copy

        print(f"\nXHS Copy generated:")
        print(f"  Title: {copy.get('title', '')}")
        print(f"  Body: {copy.get('body', '')[:100]}...")
        print(f"  Hashtags: {len(copy.get('hashtags', []))} tags")

        return copy

    def step7_publish_all(self, optimized_paths: list[Path], cards: list[dict], copy_data: dict = None) -> list[dict]:
        """US-008~US-012: 多平台矩阵发布"""
        print("\n" + "=" * 60)
        print("STEP 7: Multi-Platform Matrix Publishing")
        print("=" * 60)

        # 需要发布所有图片（包括引流图）
        all_images = optimized_paths.copy()
        if self.lead_card_path:
            all_images.append(self.lead_card_path)

        print(f"\nPublishing {len(all_images)} images to matrix...")

        results = publish_all(all_images, cards, copy_data, self.events)
        self.publish_results = results

        # 统计
        success_count = sum(1 for r in results if r.get("status") == "success")
        failure_count = len(results) - success_count
        success_rate = success_count / len(results) if results else 0
        simulated_count = sum(1 for r in results if r.get("simulated"))

        print(f"\nPublish Summary:")
        print(f"  Total: {len(results)}")
        print(f"  Success: {success_count}")
        print(f"  Failed: {failure_count}")
        if simulated_count > 0:
            print(f"  Simulated: {simulated_count}")
        print(f"  Success Rate: {success_rate * 100:.1f}%")

        # P0 检查：全失败（100% 失败率）= 连续失败
        if success_count == 0 and failure_count > 0:
            self.alert_manager.check_p0(failure_count)

        # P1 检查（单次重试失败）
        for r in results:
            if r.get("status") != "success" and r.get("error"):
                self.alert_manager.check_p1(r.get("error"), r.get("profile"))

        # P2 检查（成功率低）
        if success_rate < 0.90:
            self.alert_manager.check_p2(success_rate)

        return results

    def step8_generate_report(self, cards: list[dict], results: list[dict]) -> dict:
        """US-014: 生成每日报告"""
        print("\n" + "=" * 60)
        print("STEP 8: Generate Daily Report")
        print("=" * 60)

        date = datetime.now().strftime("%Y-%m-%d")
        report = generate_report(date, cards, results)

        print(f"\nReport generated:")
        print(f"  Date: {report.get('date')}")
        print(f"  Success Rate: {report.get('success_rate', 0) * 100:.1f}%")
        print(f"  Success: {report.get('success_count')}")
        print(f"  Failed: {report.get('failure_count')}")

        return report

    def step9_send_alerts(self, report: dict):
        """US-013: 发送 Telegram 告警和摘要"""
        print("\n" + "=" * 60)
        print("STEP 9: Send Telegram Summary")
        print("=" * 60)

        # 发送每日摘要
        send_telegram_summary(report)

    def run_full_pipeline(self) -> dict:
        """运行完整流水线"""
        print("\n" + "#" * 60)
        print("# JLPT AutoPost - Full Pipeline")
        print(f"# Started at {datetime.now().isoformat()}")
        print("#" * 60)

        pipeline_start = datetime.now()
        final_status = {"status": "failed", "steps_completed": [], "error": None}
        date = datetime.now().strftime("%Y-%m-%d")

        # 发射 Pipeline 开始事件
        if self.events:
            self.events.pipeline_start(date=date, level=self.level)

        try:
            # Env Check: 验证环境变量
            if not self.check_env():
                final_status["error"] = "Missing environment variables"
                return final_status
            final_status["steps_completed"].append("env_check")

            # Step 0: 健康检查
            if self.events:
                self.events.step_start(0, "health_check")
            if not self.step0_health_check():
                final_status["error"] = "Health check failed"
                return final_status
            final_status["steps_completed"].append("health_check")
            if self.events:
                self.events.step_complete(0, "health_check")

            # Step 1: 加载词库并抽样
            if self.events:
                self.events.step_start(1, "load_sample")
            words = self.step1_load_and_sample()
            if not words:
                raise ValueError("No words sampled")
            final_status["steps_completed"].append("load_sample")
            if self.events:
                self.events.step_complete(1, "load_sample")

            # Step 2: 生成闪卡 JSON
            if self.events:
                self.events.step_start(2, "generate_flashcards")
            cards = self.step2_generate_flashcards(words)
            if not cards:
                raise ValueError("Flashcard generation failed")
            final_status["steps_completed"].append("generate_flashcards")
            if self.events:
                self.events.step_complete(2, "generate_flashcards")

            # Step 3: 生成图片
            if self.events:
                self.events.step_start(3, "generate_images")
            card_paths = self.step3_generate_images(cards)
            if not card_paths:
                raise ValueError("Image generation failed")
            final_status["steps_completed"].append("generate_images")
            if self.events:
                self.events.step_complete(3, "generate_images")

            # Step 4: 优化内容（Logo + Hashtag）
            if self.events:
                self.events.step_start(4, "optimize_content")
            optimized_paths = self.step4_optimize_content(card_paths)
            final_status["steps_completed"].append("optimize_content")
            if self.events:
                self.events.step_complete(4, "optimize_content")

            # Step 5: 生成引流图
            if self.events:
                self.events.step_start(5, "generate_lead_card")
            lead_path = self.step5_generate_lead_card(cards)
            final_status["steps_completed"].append("generate_lead_card")
            if self.events:
                self.events.step_complete(5, "generate_lead_card")

            # Step 6: 生成小红书文案
            if self.events:
                self.events.step_start(6, "generate_xhs_copy")
            copy_data = self.step6_generate_xhs_copy(cards)
            self.copy_data = copy_data
            final_status["steps_completed"].append("generate_xhs_copy")
            if self.events:
                self.events.step_complete(6, "generate_xhs_copy")

            # Step 7: 多平台发布
            if self.events:
                self.events.step_start(7, "publish_all")
            results = self.step7_publish_all(optimized_paths, cards, copy_data)
            self.publish_results = results
            final_status["steps_completed"].append("publish_all")
            if self.events:
                self.events.step_complete(7, "publish_all")

            # Step 8: 生成报告
            if self.events:
                self.events.step_start(8, "generate_report")
            report = self.step8_generate_report(cards, results)
            final_status["steps_completed"].append("generate_report")
            if self.events:
                self.events.step_complete(8, "generate_report")

            # Step 9: 发送 Telegram 摘要
            if self.events:
                self.events.step_start(9, "send_alerts")
            self.step9_send_alerts(report)
            final_status["steps_completed"].append("send_alerts")
            if self.events:
                self.events.step_complete(9, "send_alerts")

            # 成功完成
            final_status["status"] = "success"
            final_status["report"] = report

            # 计算执行时间
            pipeline_end = datetime.now()
            duration = (pipeline_end - pipeline_start).total_seconds()

            # 发射 Pipeline 完成事件
            if self.events:
                self.events.pipeline_complete(
                    duration=duration,
                    success_count=len([r for r in results if r.get("status") == "success"]),
                    failure_count=len([r for r in results if r.get("status") != "success"]),
                )

        except Exception as e:
            print(f"\n[FATAL] Pipeline failed at step {final_status['steps_completed'][-1] if final_status['steps_completed'] else 'unknown'}: {e}")
            final_status["error"] = str(e)

            # 发射 Pipeline 错误事件
            if self.events:
                self.events.pipeline_error(
                    error=str(e),
                    step=final_status["steps_completed"][-1] if final_status["steps_completed"] else "unknown",
                )

            # 发送告警
            self.alert_manager.alerter.send_alert(
                level="P0",
                title="流水线执行失败",
                details=f"错误: {e}\n最后步骤: {final_status['steps_completed'][-1] if final_status['steps_completed'] else 'unknown'}",
                suggestions=["检查错误日志", "手动执行各步骤排查", "联系开发者"]
            )

        pipeline_end = datetime.now()
        duration = (pipeline_end - pipeline_start).total_seconds()

        print("\n" + "#" * 60)
        print("# Pipeline Execution Summary")
        print(f"# Completed: {final_status['status']}")
        print(f"# Duration: {duration:.1f} seconds")
        print(f"# Steps Completed: {', '.join(final_status['steps_completed'])}")
        print("#" * 60)

        return final_status


def run_pipeline(
    vocab_path: str = "data/jlpt_vocab_db.json",
    history_path: str = "data/publish_history.json",
    n_words: int = 6,
    level: str = None,
    enable_events: bool = False,
) -> dict:
    """便捷入口：运行完整流水线"""
    pipeline = JLPTPipeline(
        vocab_path=vocab_path,
        history_path=history_path,
        n_words=n_words,
        level=level,
        enable_events=enable_events,
    )
    return pipeline.run_full_pipeline()


if __name__ == "__main__":
    import os

    # 支持命令行参数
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
