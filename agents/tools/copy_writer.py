"""
Copy Writer Tool - Xiaohongshu copy generation interface
"""

from pathlib import Path
from typing import Optional


class CopyWriterTool:
    """
    Tool for generating Xiaohongshu copy.
    """

    def __init__(self, output_dir: str = "output/copy"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_copy(
        self,
        flashcards: list[dict],
        level: str = "N3",
        date: Optional[str] = None,
    ) -> dict:
        """
        Generate Xiaohongshu copy for a set of flashcards.

        Args:
            flashcards: List of flashcard data with word, kana, meaning, etc.
            level: JLPT level
            date: Optional date string for filename

        Returns:
            Dict with title, body, hashtags
        """
        from ...src.step3_content_optimization import generate_copy

        if date is None:
            from datetime import datetime

            date = datetime.now().strftime("%Y-%m-%d")

        copy_data = generate_copy(flashcards, level)

        # Save to file
        output_path = self.output_dir / f"xhs_{date}.json"
        import json

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(copy_data, f, ensure_ascii=False, indent=2)

        return copy_data

    def optimize_copy(
        self,
        copy_data: dict,
        output_path: Optional[Path] = None,
    ) -> dict:
        """
        Optimize copy with better hashtags.

        Args:
            copy_data: Original copy data
            output_path: Optional custom output path

        Returns:
            Optimized copy data
        """
        from ...src.step3_content_optimization import XHSCopyGenerator

        generator = XHSCopyGenerator()
        optimized = generator.optimize(copy_data)

        return optimized