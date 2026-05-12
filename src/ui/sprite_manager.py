"""Manages sprite sheet loading, caching, and frame access."""

from __future__ import annotations
import os
import pygame

from src.ui.sprite import Sprite as SpriteSheet


class SpriteManager:
    """Caches loaded spritesheets and provides name-based frame lookup."""

    def __init__(self) -> None:
        """Initialise an empty sheet registry."""
        self._sheets: dict[str, SpriteSheet] = {}

    def load_sheet(
        self, entity_name: str, filepath: str, frame_width: int, frame_height: int
    ) -> None:
        """Load and cache a spritesheet image."""
        if not os.path.exists(filepath):
            print(f"Warning: Sprite file not found at {filepath}")
            return
        self._sheets[entity_name] = SpriteSheet(filepath, frame_width, frame_height)

    def get_sprite(
        self, entity_name: str, row: int, col: int
    ) -> pygame.Surface | None:
        """Get a specific frame from a cached spritesheet."""
        sheet = self._sheets.get(entity_name)
        if sheet:
            try:
                return sheet.get(row, col)
            except (IndexError, AttributeError):
                return None
        return None
