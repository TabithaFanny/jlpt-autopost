"""
JLPT AutoPost - 日本语能力测试自动化发布系统

US-001 ~ US-015 完整实现
"""

from .step0_health_check import run_health_check, HealthChecker
from .step1_data_processing import (
    VocabLoader,
    FlashcardGenerator,
    load_vocab,
    sample_new_words,
    generate_flashcard_json,
)
from .step2_card_generation import ThematicCardGenerator, generate_thematic_card, generate_for_account
from .step3_content_optimization import (
    ContentOptimizer,
    LeadCardGenerator,
    XHSCopyGenerator,
    optimize_all_cards,
    generate_lead_image,
    generate_copy,
)
from .step4_publishing import (
    OpenClawBrowser,
    InstagramPublisher,
    XiaohongshuPublisher,
    WechatVideoPublisher,
    MultiProfilePublisher,
    publish_all,
)
from .step5_monitoring import (
    TelegramAlerter,
    AlertManager,
    DailyReportGenerator,
    generate_report,
    send_telegram_summary,
)
from .main_pipeline import JLPTPipeline, run_pipeline

__all__ = [
    # Health Check
    "run_health_check",
    "HealthChecker",
    # Data Processing
    "VocabLoader",
    "FlashcardGenerator",
    "load_vocab",
    "sample_new_words",
    "generate_flashcard_json",
    # Image Generation
    "ThematicCardGenerator",
    "generate_thematic_card",
    "generate_for_account",
    # Content Optimization
    "ContentOptimizer",
    "LeadCardGenerator",
    "XHSCopyGenerator",
    "optimize_all_cards",
    "generate_lead_image",
    "generate_copy",
    # Multi-Platform Publish
    "OpenClawBrowser",
    "InstagramPublisher",
    "XiaohongshuPublisher",
    "WechatVideoPublisher",
    "MultiProfilePublisher",
    "publish_all",
    # Monitor & Report
    "TelegramAlerter",
    "AlertManager",
    "DailyReportGenerator",
    "generate_report",
    "send_telegram_summary",
    # Pipeline
    "JLPTPipeline",
    "run_pipeline",
]

__version__ = "1.0.0"
