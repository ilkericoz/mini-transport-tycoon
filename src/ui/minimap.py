"""Minimap overlay for quick navigation around the full map."""

from __future__ import annotations

import pygame

from src.core.map import Map
from src.ui.camera import Camera
from src.ui.map_renderer import MapRenderer


class Minimap:
    """Render a scaled-down overview of the world and handle click-to-jump."""

    MAX_SIZE = 150
    MARGIN = 12
    PADDING = 6

    FRAME_COLOR = (230, 230, 230)
    BG_COLOR = (12, 12, 18, 210)
    ROAD_COLOR = (30, 30, 30)
    CITY_COLOR = (220, 60, 60)
    FACILITY_COLOR = (230, 210, 70)
    VIEWPORT_COLOR = (255, 255, 255)

    def __init__(self, game_map: Map, camera: Camera, bottom_padding: int = 0) -> None:
        """Initialise with a map reference, camera, and optional bottom toolbar offset."""
        self._map = game_map
        self._camera = camera
        self._bottom_padding = bottom_padding

    def set_bottom_padding(self, bottom_padding: int) -> None:
        """Update the reserved height below the minimap (e.g. after toolbar resize)."""
        self._bottom_padding = max(0, bottom_padding)

    def render(self, surface: pygame.Surface) -> None:
        """Draw the minimap and current viewport indicator onto the screen."""
        frame_rect, map_rect = self._get_layout(surface.get_size())

        frame_surface = pygame.Surface(frame_rect.size, pygame.SRCALPHA)
        frame_surface.fill(self.BG_COLOR)
        surface.blit(frame_surface, frame_rect.topleft)

        minimap_surface = self._build_minimap_surface(map_rect.size)
        surface.blit(minimap_surface, map_rect.topleft)

        pygame.draw.rect(surface, self.FRAME_COLOR, frame_rect, 1)
        pygame.draw.rect(surface, self.FRAME_COLOR, map_rect, 1)
        viewport_rect = self._get_viewport_rect(map_rect, surface.get_size())
        pygame.draw.rect(surface, self.VIEWPORT_COLOR, viewport_rect, 1)

    def handle_click(self, screen_x: int, screen_y: int) -> bool:
        """Move the camera to the clicked minimap location."""
        display = pygame.display.get_surface()
        if display is None:
            return False

        frame_rect, map_rect = self._get_layout(display.get_size())
        if not frame_rect.collidepoint(screen_x, screen_y):
            return False

        clamped_x = min(max(screen_x, map_rect.left), map_rect.right - 1)
        clamped_y = min(max(screen_y, map_rect.top), map_rect.bottom - 1)

        width_denom = max(1, map_rect.width - 1)
        height_denom = max(1, map_rect.height - 1)
        rel_x = (clamped_x - map_rect.left) / width_denom
        rel_y = (clamped_y - map_rect.top) / height_denom

        map_width_px = self._map.width * MapRenderer.TILE_SIZE
        map_height_px = self._map.height * MapRenderer.TILE_SIZE
        screen_w, screen_h = display.get_size()

        target_x = rel_x * map_width_px - screen_w / 2
        target_y = rel_y * map_height_px - screen_h / 2

        current_x, current_y = self._camera.get_offset()
        self._camera.move(target_x - current_x, target_y - current_y)
        return True

    def contains_point(self, screen_x: int, screen_y: int, screen_size: tuple[int, int]) -> bool:
        """Return True when the point falls inside the minimap widget."""
        frame_rect, _ = self._get_layout(screen_size)
        return frame_rect.collidepoint(screen_x, screen_y)

    def _build_minimap_surface(self, size: tuple[int, int]) -> pygame.Surface:
        """Render a scaled-down map image with terrain, roads, and locations."""
        base_surface = pygame.Surface((self._map.width, self._map.height))

        for y in range(self._map.height):
            for x in range(self._map.width):
                tile = self._map.get_tile(x, y)
                if tile is None:
                    continue
                height_level = int(tile.height)
                color = MapRenderer.HEIGHT_COLORS.get(
                    height_level,
                    MapRenderer.HEIGHT_COLORS[0],
                )
                base_surface.set_at((x, y), color)

        self._draw_roads(base_surface)
        self._draw_locations(base_surface)

        return pygame.transform.scale(base_surface, size)

    def _draw_roads(self, surface: pygame.Surface) -> None:
        """Paint road pixels onto the base minimap surface."""
        for y in range(self._map.height):
            for x in range(self._map.width):
                tile = self._map.get_tile(x, y)
                if tile is None or not tile.has_road:
                    continue

                pygame.draw.rect(surface, self.ROAD_COLOR, (x, y, 1, 1))

                right = self._map.get_tile(x + 1, y)
                down = self._map.get_tile(x, y + 1)
                if right is not None and right.has_road:
                    pygame.draw.line(surface, self.ROAD_COLOR, (x, y), (x + 1, y), 1)
                if down is not None and down.has_road:
                    pygame.draw.line(surface, self.ROAD_COLOR, (x, y), (x, y + 1), 1)

    def _draw_locations(self, surface: pygame.Surface) -> None:
        """Paint city and facility pixels onto the base minimap surface."""
        for city in self._map.cities:
            for x, y in city.get_tiles():
                color = self.ROAD_COLOR if city.is_road(x, y) else self.CITY_COLOR
                surface.set_at((x, y), color)

        for facility in self._map.facilities:
            rect = pygame.Rect(
                facility.x,
                facility.y,
                max(1, facility.cols),
                max(1, facility.rows),
            )
            pygame.draw.rect(surface, self.FACILITY_COLOR, rect)

    def _get_viewport_rect(
        self,
        map_rect: pygame.Rect,
        screen_size: tuple[int, int],
    ) -> pygame.Rect:
        """Compute the viewport indicator rectangle clamped within map_rect."""
        cam_x, cam_y = self._camera.get_offset()
        map_width_px = max(1, self._map.width * MapRenderer.TILE_SIZE)
        map_height_px = max(1, self._map.height * MapRenderer.TILE_SIZE)
        screen_w, screen_h = screen_size

        left = map_rect.left + (cam_x / map_width_px) * map_rect.width
        top = map_rect.top + (cam_y / map_height_px) * map_rect.height
        width = (screen_w / map_width_px) * map_rect.width
        height = (screen_h / map_height_px) * map_rect.height

        viewport = pygame.Rect(
            int(round(left)),
            int(round(top)),
            min(map_rect.width, max(2, int(round(width)))),
            min(map_rect.height, max(2, int(round(height)))),
        )
        return viewport.clamp(map_rect)

    def _get_layout(self, screen_size: tuple[int, int]) -> tuple[pygame.Rect, pygame.Rect]:
        """Return (frame_rect, map_rect) for the minimap widget at the given screen size."""
        screen_w, screen_h = screen_size

        max_width = max(1, min(self.MAX_SIZE, screen_w - self.MARGIN * 2))
        max_height = max(
            1,
            min(
                self.MAX_SIZE,
                screen_h - self._bottom_padding - self.MARGIN * 2,
            ),
        )

        scale = min(
            max_width / max(1, self._map.width),
            max_height / max(1, self._map.height),
        )
        map_width = max(1, int(round(self._map.width * scale)))
        map_height = max(1, int(round(self._map.height * scale)))

        frame_width = map_width + self.PADDING * 2
        frame_height = map_height + self.PADDING * 2
        frame_x = max(self.MARGIN, screen_w - frame_width - self.MARGIN)
        frame_y = max(
            self.MARGIN,
            screen_h - self._bottom_padding - frame_height - self.MARGIN,
        )

        frame_rect = pygame.Rect(frame_x, frame_y, frame_width, frame_height)
        map_rect = pygame.Rect(
            frame_rect.x + self.PADDING,
            frame_rect.y + self.PADDING,
            map_width,
            map_height,
        )
        return frame_rect, map_rect
