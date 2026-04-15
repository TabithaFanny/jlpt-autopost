"""
Image Generator Tool - Flashcard image generation interface
Uses layered synthesis: background + AI illustration + text overlay
"""

import os
from pathlib import Path
from typing import Optional


class ImageGeneratorTool:
    """
    Tool for generating flashcard images using layered synthesis.

    Layer 1: Gradient background (Pillow)
    Layer 2: AI-generated illustration (square, centered)
    Layer 3: Text overlay (Pillow)
    Layer 4: Logo + Hashtag (future)
    """

    def __init__(self, output_dir: str = "output/cards"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_card(
        self,
        word_data: dict,
        flashcard_data: dict,
        output_path: Optional[Path] = None,
    ) -> Path:
        """
        Generate a single flashcard image.

        Args:
            word_data: Raw vocabulary entry
            flashcard_data: AI-generated flashcard with visual_prompt_en
            output_path: Optional custom output path

        Returns:
            Path to generated image
        """
        # Import here to avoid circular imports and only when needed
        from ...src.step2_card_generation import generate_thematic_card

        word_id = word_data.get("id", "unknown")
        output_path = output_path or self.output_dir / f"{word_id}.png"

        # Generate using the existing card generator
        generate_thematic_card(
            word_data=word_data,
            flashcard_data=flashcard_data,
            output_path=str(output_path),
        )

        return output_path

    def generate_lead_card(
        self,
        cards_data: list[dict],
        date: str,
        output_path: Optional[Path] = None,
    ) -> Path:
        """
        Generate lead card (引流图) showing all 6 words.

        Args:
            cards_data: List of flashcard data
            date: Date string for the card
            output_path: Optional custom output path

        Returns:
            Path to generated lead image
        """
        from ...src.step3_content_optimization import generate_lead_image

        output_path = output_path or self.output_dir.parent / "optimized" / "lead_card.png"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        return generate_lead_image(cards_data, date)

    def optimize_card(
        self,
        card_path: Path,
        output_path: Optional[Path] = None,
    ) -> Path:
        """
        Add logo and hashtag overlay to a card.

        Args:
            card_path: Path to the base card image
            output_path: Optional custom output path

        Returns:
            Path to optimized image
        """
        from ...src.step3_content_optimization import ContentOptimizer

        output_path = output_path or card_path.parent / "optimized" / card_path.name
        output_path.parent.mkdir(parents=True, exist_ok=True)

        optimizer = ContentOptimizer(output_dir=str(output_path.parent))
        return optimizer.optimize_single(card_path)