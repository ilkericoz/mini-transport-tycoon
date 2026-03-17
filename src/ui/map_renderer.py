"""
MapRenderer — draws the tile grid onto the Pygame surface.
"""

from __future__ import annotations

import pygame

from src.core.map import Map
from src.ui.camera import Camera
from src.ui.sprite_manager import SpriteManager


class MapRenderer:
    """
    Renders the Map as a colored tile grid.

    Height levels are mapped to terrain colors:
      0 → deep water / low green
      1 → grass
      2 → light grass
      3 → dirt / hills
      4 → stone / mountains
      5 → snow / peaks
    """

    TILE_SIZE = 32

    # Color palette — height level to RGB
    HEIGHT_COLORS: dict[int, tuple[int, int, int]] = {
        0: (56, 124, 68),     # dark green — lowlands
        1: (72, 156, 72),     # green — plains
        2: (116, 180, 84),    # light green — gentle hills
        3: (168, 152, 100),   # tan — hills
        4: (136, 128, 120),   # gray — mountains
        5: (200, 200, 210),   # light gray — peaks
    }

    GRID_COLOR = (40, 40, 40)  # subtle dark grid lines
    GRID_ALPHA = 60             # semi-transparent

    def __init__(self, game_map: Map, sprite_manager: SpriteManager) -> None:
        self._map = game_map
        self._sprite_manager = sprite_manager

    # ── Public ──────────────────────────────────────────────────

    def render(self, surface: pygame.Surface, camera: Camera) -> None:
        """
        Draw visible tiles onto the surface.
        Only renders tiles within the camera viewport (frustum culling).
        """
        ts = self.TILE_SIZE
        cam_x, cam_y = camera.get_offset()
        x_start, y_start, x_end, y_end = camera.get_visible_tile_range(ts)

        # Clamp to map bounds
        x_end = min(x_end, self._map.width)
        y_end = min(y_end, self._map.height)

        for y in range(y_start, y_end):
            for x in range(x_start, x_end):
                tile = self._map.get_tile(x, y)
                if tile is None:
                    continue

                # Screen position
                sx = int(x * ts - cam_x)
                sy = int(y * ts - cam_y)

                # Fill with height-based color (terrain)
                height_level = int(tile.height)
                color = self.HEIGHT_COLORS.get(height_level, self.HEIGHT_COLORS[0])
                pygame.draw.rect(surface, color, (sx, sy, ts, ts))

                # Draw road if present
                if tile.has_road:
                    # Just an example using the first frame of roads.png
                    road_sprite = self._sprite_manager.get_sprite("roads", 0, 0)
                    if road_sprite:
                        surface.blit(road_sprite, (sx, sy))

                # Draw occupant if present
                occ = tile.occupant
                if occ and occ.name not in ("", "plain"):
                    # Entities like 'Stop' or 'MultiTile' might have sprites
                    sprite_x = getattr(occ, "sprite_x", 0)
                    sprite_y = getattr(occ, "sprite_y", 0)
                    occ_sprite = self._sprite_manager.get_sprite(occ.name, sprite_y, sprite_x)
                    if occ_sprite:
                        surface.blit(occ_sprite, (sx, sy))

                # Grid line (right and bottom edges only, to avoid double-drawing)
                pygame.draw.line(
                    surface,
                    self.GRID_COLOR,
                    (sx + ts - 1, sy),
                    (sx + ts - 1, sy + ts - 1),
                )
                pygame.draw.line(
                    surface,
                    self.GRID_COLOR,
                    (sx, sy + ts - 1),
                    (sx + ts - 1, sy + ts - 1),
                )

    def screen_to_tile(self, screen_x: int, screen_y: int, camera: Camera) -> tuple[int, int]:
        """Convert screen pixel coordinates to tile grid coordinates."""
        cam_x, cam_y = camera.get_offset()
        tile_x = int((screen_x + cam_x) // self.TILE_SIZE)
        tile_y = int((screen_y + cam_y) // self.TILE_SIZE)
        return (tile_x, tile_y)
