"""Floating text effect for delivery income feedback."""

from __future__ import annotations

import pygame


class FloatingText:
    """A short-lived text that floats upward and fades out."""

    DURATION = 1.8  # seconds
    FLOAT_SPEED = 30.0  # pixels per second

    def __init__(self, text: str, world_x: float, world_y: float, color: tuple[int, int, int] = (120, 255, 120)) -> None:
        """Initialise a floating label at the given world tile coordinates."""
        self.text = text
        self.world_x = world_x
        self.world_y = world_y
        self.color = color
        self.age = 0.0

    @property
    def alive(self) -> bool:
        """True while the text has not yet exceeded its display duration."""
        return self.age < self.DURATION

    def update(self, dt: float) -> None:
        """Advance the age timer by dt seconds."""
        self.age += dt

    def render(self, surface: pygame.Surface, font: pygame.font.Font, cam_x: float, cam_y: float, tile_size: int) -> None:
        """Draw the fading, rising label at its world position mapped to screen space."""
        if not self.alive:
            return

        lift = self.age * self.FLOAT_SPEED
        alpha = max(0, int(255 * (1 - self.age / self.DURATION)))

        sx = int((self.world_x + 0.5) * tile_size - cam_x)
        sy = int((self.world_y + 0.5) * tile_size - cam_y - lift)

        text_surf = font.render(self.text, True, self.color)
        text_surf.set_alpha(alpha)

        bg = pygame.Surface((text_surf.get_width() + 6, text_surf.get_height() + 2), pygame.SRCALPHA)
        bg.fill((20, 20, 30, int(alpha * 0.7)))

        surface.blit(bg, (sx - text_surf.get_width() // 2 - 3, sy - text_surf.get_height() // 2 - 1))
        surface.blit(text_surf, (sx - text_surf.get_width() // 2, sy - text_surf.get_height() // 2))
