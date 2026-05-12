"""
MapRenderer — draws the tile grid onto the Pygame surface.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import pygame

from src.core.map import Map
from src.core.terrain import Terrain
from src.core.tile import Tile
from src.ui.camera import Camera
from src.ui.game_mode import GameMode
from src.ui.sprite_manager import SpriteManager

if TYPE_CHECKING:
    from src.core.game_state import GameState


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
    CONTOUR_MIN_WIDTH = 2
    CONTOUR_MAX_WIDTH = 4
    OVERLAY_OUTLINE_WIDTH = 2

    ROAD_BUILD_VALID_OVERLAY = "road_build_valid"
    ROAD_BUILD_INVALID_OVERLAY = "road_build_invalid"
    TERRAFORM_RAISE_OVERLAY = "terraform_raise"
    TERRAFORM_LOWER_OVERLAY = "terraform_lower"
    TERRAFORM_BOTH_OVERLAY = "terraform_both"
    TERRAFORM_BLOCKED_OVERLAY = "terraform_blocked"

    ROAD_BUILD_VALID_COLOR = (54, 150, 70, 58)
    ROAD_BUILD_INVALID_COLOR = (170, 68, 68, 58)
    TERRAFORM_RAISE_COLOR = (58, 152, 86, 64)
    TERRAFORM_LOWER_COLOR = (64, 112, 178, 64)
    TERRAFORM_BLOCKED_COLOR = (142, 64, 64, 52)

    # City/facility label colors
    CITY_LABEL_COLOR = (255, 255, 255)
    CITY_LABEL_BG = (40, 40, 60, 180)
    FACILITY_LABEL_COLOR = (255, 220, 150)
    FACILITY_LABEL_COLORS: dict[str, tuple[int, int, int]] = {
        "farm": (150, 230, 120),
        "mine": (220, 180, 130),
        "steel_mill": (200, 200, 220),
    }

    # Fallback colors when sprites are missing
    CITY_COLOR = (180, 80, 80)        # reddish for cities
    FACILITY_COLORS: dict[str, tuple[int, int, int]] = {
        "farm": (200, 180, 50),       # yellow
        "mine": (140, 100, 70),       # brown
        "steel_mill": (100, 100, 120),  # steel gray
    }
    FACILITY_SPRITE_KEYS: dict[str, str] = {
        "farm": "farm",
        "mine": "mine",
        "steel_mill": "factory",
    }
    FACILITY_PROGRESS_BG = (22, 24, 28)
    FACILITY_PROGRESS_IDLE = (88, 92, 102)
    FACILITY_PROGRESS_BORDER = (220, 220, 228)
    FACILITY_STRIP_OUTPUT_BG = (30, 58, 36, 210)
    FACILITY_STRIP_OUTPUT_BORDER = (100, 208, 124)
    FACILITY_STRIP_INPUT_BG = (78, 56, 28, 210)
    FACILITY_STRIP_INPUT_BORDER = (236, 188, 106)
    FACILITY_BADGE_BG = (20, 22, 26, 220)
    FACILITY_BADGE_TEXT = (255, 255, 255)
    FACILITY_ICON_SIZE = 12
    FACILITY_GLOW_ALPHA = 144
    CARGO_KEY_COLORS: dict[str, tuple[int, int, int]] = {
        "passenger": (80, 180, 255),
        "rice": (200, 220, 100),
        "iron_ore": (180, 130, 90),
        "steel": (180, 180, 200),
    }
    CARGO_ICON_SPRITE_KEYS: dict[str, str] = {
        "passenger": "bus_small",
        "rice": "rice_small",
        "iron_ore": "iron_small",
        "steel": "steel_small",
    }

    ROAD_UP = 1
    ROAD_RIGHT = 2
    ROAD_DOWN = 4
    ROAD_LEFT = 8

    # The current road sheet loader exposes a compact set of base road shapes.
    # Rotate those bases to cover the remaining masks.
    ROAD_SPRITE_VARIANTS: dict[int, tuple[int, int, int]] = {
        0: (0, 0, 0),
        ROAD_UP: (0, 1, 0),
        ROAD_RIGHT: (0, 0, 0),
        ROAD_DOWN: (0, 1, 0),
        ROAD_LEFT: (0, 0, 0),
        ROAD_UP | ROAD_DOWN: (0, 1, 0),
        ROAD_LEFT | ROAD_RIGHT: (0, 0, 0),
        ROAD_UP | ROAD_RIGHT: (0, 2, 0),
        ROAD_RIGHT | ROAD_DOWN: (0, 2, 270),
        ROAD_DOWN | ROAD_LEFT: (0, 2, 180),
        ROAD_LEFT | ROAD_UP: (0, 2, 90),
        ROAD_UP | ROAD_RIGHT | ROAD_DOWN: (1, 2, 0),
        ROAD_RIGHT | ROAD_DOWN | ROAD_LEFT: (1, 2, 270),
        ROAD_DOWN | ROAD_LEFT | ROAD_UP: (1, 2, 180),
        ROAD_LEFT | ROAD_UP | ROAD_RIGHT: (1, 2, 90),
        ROAD_UP | ROAD_RIGHT | ROAD_DOWN | ROAD_LEFT: (1, 3, 0),
    }

    def __init__(
        self,
        game_map: Map,
        sprite_manager: SpriteManager,
        terrain: Terrain | None = None,
        game_state: GameState | None = None,
    ) -> None:
        """Initialise rendering caches, font slots, and references to map/terrain/state."""
        self._map = game_map
        self._sprite_manager = sprite_manager
        self._terrain = terrain if terrain is not None else Terrain(game_map)
        self._game_state = game_state
        self._label_font: pygame.font.Font | None = None
        self._small_font: pygame.font.Font | None = None
        self._road_sprite_cache: dict[int, pygame.Surface | None] = {}
        self._last_road_mask: dict[tuple[int, int], int] = {}
        self._overlay_cache: dict[str, pygame.Surface] = {}
        self._vehicle_sprite_cache: dict[tuple, pygame.Surface] = {}
        self._cargo_icon_cache: dict[tuple[str, int], pygame.Surface | None] = {}
        # Smooth pixel positions for vehicles: id → [world_px_x, world_px_y]
        self._vehicle_smooth_px: dict[int, list] = {}
        self._smooth_clock: float = time.monotonic()

    # ── Public ──────────────────────────────────────────────────

    def render(
        self,
        surface: pygame.Surface,
        camera: Camera,
        mode: GameMode = GameMode.NORMAL,
    ) -> None:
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
                    road_mask = self._get_road_mask(x, y)
                    if road_mask != 0:
                        self._last_road_mask[(x, y)] = road_mask
                    else:
                        road_mask = self._last_road_mask.get((x, y), 0)
                    road_sprite = self._get_road_sprite(road_mask)
                    if road_sprite:
                        surface.blit(road_sprite, (sx, sy))

                # Draw occupant if present
                occ = tile.occupant
                if occ and occ.name not in ("", "plain"):
                    sprite_x = getattr(occ, "sprite_x", 0)
                    sprite_y = getattr(occ, "sprite_y", 0)
                    occ_sprite = self._sprite_manager.get_sprite(occ.name, sprite_y, sprite_x)
                    if occ_sprite:
                        surface.blit(occ_sprite, (sx, sy))

                overlay_key = self._get_tile_overlay_key(tile, mode)
                if overlay_key is not None:
                    surface.blit(self._get_overlay_surface(overlay_key), (sx, sy))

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
                self._draw_height_contours(surface, x, y, sx, sy, height_level)

        # Draw cities and facilities on top of terrain
        self._render_cities(surface, camera)
        self._render_facilities(surface, camera)

    CARGO_DEFAULT_COLOR = (200, 200, 200)
    _CARGO_CLASS_KEY: dict[str, str] = {
        "Passenger": "passenger",
        "Rice": "rice",
        "IronOre": "iron_ore",
        "Steel": "steel",
    }

    def render_stop_cargo(
        self,
        surface: pygame.Surface,
        camera: Camera,
        stops,
    ) -> None:
        """Draw a small badge on stops that have cargo or passengers waiting."""
        ts = self.TILE_SIZE
        cam_x, cam_y = camera.get_offset()
        sw, sh = surface.get_size()
        font = self._get_label_font()

        for stop in stops:
            total = sum(v for v in stop.inventory.values() if v > 0)
            if total < 1:
                continue

            sx = int(stop.x * ts - cam_x)
            sy = int(stop.y * ts - cam_y)

            if sx + ts < 0 or sy + ts < 0 or sx > sw or sy > sh:
                continue

            badge_w = 18
            badge_h = 14
            bx = sx + ts - badge_w - 2
            by = sy + 2
            pygame.draw.rect(surface, (30, 30, 40), (bx, by, badge_w, badge_h))
            pygame.draw.rect(surface, (255, 220, 80), (bx, by, badge_w, badge_h), 1)

            text = font.render(str(int(total)), True, (255, 220, 80))
            surface.blit(text, (bx + (badge_w - text.get_width()) // 2, by))

    def render_vehicles(
        self,
        surface: pygame.Surface,
        camera: Camera,
        vehicles,
    ) -> None:
        """Draw owned vehicles at their interpolated map positions."""
        from src.core.vehicle_state import VehicleState

        ts = self.TILE_SIZE
        cam_x, cam_y = camera.get_offset()
        sw, sh = surface.get_size()

        now = time.monotonic()
        render_dt = min(now - self._smooth_clock, 0.1)
        self._smooth_clock = now

        live_ids: set[int] = set()
        for vehicle in vehicles:
            if vehicle._state == VehicleState.IN_GARAGE:
                continue

            vid = id(vehicle)
            live_ids.add(vid)
            lx, ly = vehicle._current_position
            target_px = lx * ts
            target_py = ly * ts

            if vid not in self._vehicle_smooth_px:
                self._vehicle_smooth_px[vid] = [target_px, target_py]

            spx, spy = self._vehicle_smooth_px[vid]
            dx = target_px - spx
            dy = target_py - spy
            dist_sq = dx * dx + dy * dy

            if dist_sq > (ts * 4) ** 2:
                # Too far behind (spawned / route reassigned) — snap
                spx, spy = target_px, target_py
            elif dist_sq > 1e-6:
                # Move smooth pos toward logical pos at the vehicle's real pixel
                # velocity.  Capped at dist so we never overshoot.
                speed = getattr(vehicle, '_speed', 0.6)
                px_per_s = speed * 8.0 * ts  # upper bound: VERY_FAST multiplier
                max_step = min(dist_sq ** 0.5, px_per_s * render_dt)
                frac = max_step / (dist_sq ** 0.5)
                spx += dx * frac
                spy += dy * frac

            self._vehicle_smooth_px[vid] = [spx, spy]
            sx = round(spx - cam_x)
            sy = round(spy - cam_y)

            # Frustum cull
            if sx + ts < 0 or sy + ts < 0 or sx > sw or sy > sh:
                continue

            sprite_col = getattr(vehicle, '_sprite_col', 0)
            cache_key = (id(vehicle._sprite), sprite_col)
            if cache_key not in self._vehicle_sprite_cache:
                frame = vehicle._sprite.get(0, sprite_col)
                if isinstance(frame, pygame.Surface):
                    frame = pygame.transform.scale(frame, (ts, ts))
                self._vehicle_sprite_cache[cache_key] = frame
            surface.blit(self._vehicle_sprite_cache[cache_key], (sx, sy))

            # Cargo indicator bar above vehicle
            cargo = getattr(vehicle, '_cargo', None)
            if cargo is not None:
                cargo_key = self._CARGO_CLASS_KEY.get(type(cargo).__name__, "")
                bar_color = self.CARGO_KEY_COLORS.get(cargo_key, self.CARGO_DEFAULT_COLOR)
                bar_w = ts - 4
                bar_h = 4
                bar_x = sx + 2
                bar_y = sy - 6
                pygame.draw.rect(surface, (30, 30, 40), (bar_x - 1, bar_y - 1, bar_w + 2, bar_h + 2))
                fill_ratio = min(1.0, cargo.amount / max(vehicle._capacity, 1))
                pygame.draw.rect(surface, bar_color, (bar_x, bar_y, int(bar_w * fill_ratio), bar_h))

        # Drop entries for vehicles no longer on screen (sold / garaged)
        for stale in [k for k in self._vehicle_smooth_px if k not in live_ids]:
            del self._vehicle_smooth_px[stale]

    def screen_to_tile(self, screen_x: int, screen_y: int, camera: Camera) -> tuple[int, int]:
        """Convert screen pixel coordinates to tile grid coordinates."""
        cam_x, cam_y = camera.get_offset()
        tile_x = int((screen_x + cam_x) // self.TILE_SIZE)
        tile_y = int((screen_y + cam_y) // self.TILE_SIZE)
        return (tile_x, tile_y)

    def _get_road_mask(self, x: int, y: int) -> int:
        """Return the 4-direction road adjacency mask for the tile at (x, y)."""
        mask = 0
        if self._has_road(x, y - 1):
            mask |= self.ROAD_UP
        if self._has_road(x + 1, y):
            mask |= self.ROAD_RIGHT
        if self._has_road(x, y + 1):
            mask |= self.ROAD_DOWN
        if self._has_road(x - 1, y):
            mask |= self.ROAD_LEFT
        return mask

    def _has_road(self, x: int, y: int) -> bool:
        """Return True if tile (x, y) exists and carries a road."""
        tile = self._map.get_tile(x, y)
        return tile is not None and tile.has_road

    def _city_has_road(self, city, x: int, y: int) -> bool:
        """Return True if (x, y) is an internal road tile of city."""
        return city.is_road(x, y)

    def _city_or_map_has_road(self, city, x: int, y: int) -> bool:
        """Return True if (x, y) has a map road or is a city road tile."""
        return self._has_road(x, y) or self._city_has_road(city, x, y)

    def _get_city_road_mask(self, city, x: int, y: int) -> int:
        """Build the 4-bit ROAD_* connectivity mask for a city tile at (x, y)."""
        mask = 0
        if self._city_or_map_has_road(city, x, y - 1):
            mask |= self.ROAD_UP
        if self._city_or_map_has_road(city, x + 1, y):
            mask |= self.ROAD_RIGHT
        if self._city_or_map_has_road(city, x, y + 1):
            mask |= self.ROAD_DOWN
        if self._city_or_map_has_road(city, x - 1, y):
            mask |= self.ROAD_LEFT
        return mask

    def _get_road_sprite_variant(self, mask: int) -> tuple[int, int, int]:
        """Return (row, col, rotation) for the sprite sheet tile matching mask."""
        return self.ROAD_SPRITE_VARIANTS.get(mask, self.ROAD_SPRITE_VARIANTS[0])

    def _get_road_sprite(self, mask: int) -> pygame.Surface | None:
        """Return a scaled and rotated road sprite for the given connectivity mask."""
        if mask in self._road_sprite_cache:
            return self._road_sprite_cache[mask]

        row, col, rotation = self._get_road_sprite_variant(mask)
        road_sprite = self._sprite_manager.get_sprite("roads", row, col)
        if road_sprite is None:
            self._road_sprite_cache[mask] = None
            return None

        if rotation:
            road_sprite = pygame.transform.rotate(road_sprite, rotation)

        road_sprite = pygame.transform.scale(road_sprite, (self.TILE_SIZE, self.TILE_SIZE))
        self._road_sprite_cache[mask] = road_sprite
        return road_sprite

    def _get_tile_overlay_key(self, tile: Tile, mode: GameMode) -> str | None:
        """Return the overlay identifier for a tile in the current build mode, or None."""
        if mode == GameMode.ROAD_BUILD:
            if self._terrain.can_build(tile):
                return self.ROAD_BUILD_VALID_OVERLAY
            return self.ROAD_BUILD_INVALID_OVERLAY

        if mode == GameMode.TERRAFORM:
            can_raise = self._terrain.can_terraform_raise(tile)
            can_lower = self._terrain.can_terraform_lower(tile)
            if can_raise and can_lower:
                return self.TERRAFORM_BOTH_OVERLAY
            if can_raise:
                return self.TERRAFORM_RAISE_OVERLAY
            if can_lower:
                return self.TERRAFORM_LOWER_OVERLAY
            return self.TERRAFORM_BLOCKED_OVERLAY

        if mode == GameMode.STOP_PLACE:
            if tile.has_road and (tile.occupant is None or getattr(tile.occupant, 'name', '') == 'plain'):
                return "stop_valid"
            if tile.has_road:
                return "stop_invalid"

        if mode == GameMode.DEMOLISH:
            from src.core.stop import Stop
            if isinstance(tile.occupant, Stop) or tile.has_road:
                return "demolish_target"

        if mode == GameMode.SELECT:
            occ = tile.occupant
            if occ and occ.name not in ("", "plain"):
                return "select_entity"

        return None

    def _get_overlay_surface(self, overlay_key: str) -> pygame.Surface:
        """Return a cached semi-transparent tile overlay Surface for overlay_key."""
        if overlay_key in self._overlay_cache:
            return self._overlay_cache[overlay_key]

        ts = self.TILE_SIZE
        overlay = pygame.Surface((ts, ts), pygame.SRCALPHA)
        rect = overlay.get_rect()
        if overlay_key == self.ROAD_BUILD_VALID_OVERLAY:
            overlay.fill(self.ROAD_BUILD_VALID_COLOR)
            pygame.draw.rect(overlay, (84, 196, 102, 128), rect, self.OVERLAY_OUTLINE_WIDTH)
        elif overlay_key == self.ROAD_BUILD_INVALID_OVERLAY:
            overlay.fill(self.ROAD_BUILD_INVALID_COLOR)
            pygame.draw.rect(overlay, (208, 102, 102, 128), rect, self.OVERLAY_OUTLINE_WIDTH)
        elif overlay_key == self.TERRAFORM_RAISE_OVERLAY:
            overlay.fill(self.TERRAFORM_RAISE_COLOR)
            pygame.draw.rect(overlay, (94, 204, 128, 132), (0, 0, ts, 6))
            pygame.draw.rect(overlay, (94, 204, 128, 148), rect, 1)
        elif overlay_key == self.TERRAFORM_LOWER_OVERLAY:
            overlay.fill(self.TERRAFORM_LOWER_COLOR)
            pygame.draw.rect(overlay, (94, 154, 224, 132), (0, ts - 6, ts, 6))
            pygame.draw.rect(overlay, (94, 154, 224, 148), rect, 1)
        elif overlay_key == self.TERRAFORM_BOTH_OVERLAY:
            half = ts // 2
            pygame.draw.rect(overlay, self.TERRAFORM_RAISE_COLOR, (0, 0, ts, half))
            pygame.draw.rect(
                overlay,
                self.TERRAFORM_LOWER_COLOR,
                (0, half, ts, ts - half),
            )
            pygame.draw.line(overlay, (214, 224, 236, 120), (0, half), (ts, half), 1)
            pygame.draw.rect(overlay, (214, 224, 236, 132), rect, 1)
        elif overlay_key == "stop_valid":
            overlay.fill((50, 180, 255, 40))
            pygame.draw.rect(overlay, (80, 200, 255, 160), rect, 2)
        elif overlay_key == "stop_invalid":
            overlay.fill((160, 60, 60, 30))
            pygame.draw.rect(overlay, (200, 90, 90, 100), rect, 1)
        elif overlay_key == "demolish_target":
            overlay.fill((255, 50, 50, 35))
            pygame.draw.rect(overlay, (255, 80, 80, 120), rect, 1)
        elif overlay_key == "select_entity":
            overlay.fill((255, 255, 100, 25))
            pygame.draw.rect(overlay, (255, 255, 150, 100), rect, 1)
        else:
            overlay.fill(self.TERRAFORM_BLOCKED_COLOR)
            pygame.draw.line(overlay, (190, 94, 94, 132), (5, 5), (ts - 6, ts - 6), 2)
            pygame.draw.line(overlay, (190, 94, 94, 132), (ts - 6, 5), (5, ts - 6), 2)
            pygame.draw.rect(overlay, (190, 94, 94, 128), rect, 1)

        self._overlay_cache[overlay_key] = overlay
        return overlay

    def _draw_height_contours(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        sx: int,
        sy: int,
        height_level: int,
    ) -> None:
        """Draw contour edges on the right and bottom sides of tile (x, y) where height changes."""
        right_tile = self._map.get_tile(x + 1, y)
        if right_tile is not None:
            self._draw_contour_edge(
                surface,
                sx + self.TILE_SIZE,
                sy,
                self.TILE_SIZE,
                True,
                height_level,
                int(right_tile.height),
            )

        bottom_tile = self._map.get_tile(x, y + 1)
        if bottom_tile is not None:
            self._draw_contour_edge(
                surface,
                sx,
                sy + self.TILE_SIZE,
                self.TILE_SIZE,
                False,
                height_level,
                int(bottom_tile.height),
            )

    def _draw_contour_edge(
        self,
        surface: pygame.Surface,
        edge_x: int,
        edge_y: int,
        length: int,
        vertical: bool,
        height_level: int,
        neighbor_height: int,
    ) -> None:
        """Draw a single shaded contour bar along one tile edge when heights differ."""
        height_diff = abs(height_level - neighbor_height)
        if height_diff < 1:
            return

        width = self._get_contour_width(height_diff)
        color = self._get_contour_color(height_level, neighbor_height)
        offset = width // 2
        if vertical:
            pygame.draw.rect(
                surface,
                color,
                (edge_x - offset, edge_y, width, length),
            )
            return

        pygame.draw.rect(
            surface,
            color,
            (edge_x, edge_y - offset, length, width),
        )

    def _get_contour_width(self, height_diff: int) -> int:
        """Return contour line width in pixels clamped to CONTOUR_MIN/MAX_WIDTH."""
        return min(self.CONTOUR_MAX_WIDTH, max(self.CONTOUR_MIN_WIDTH, height_diff + 1))

    def _get_contour_color(
        self,
        height_level: int,
        neighbor_height: int,
    ) -> tuple[int, int, int]:
        """Compute a shaded contour colour based on the higher tile's height level."""
        higher_level = max(height_level, neighbor_height)
        height_diff = abs(height_level - neighbor_height)
        base = self.HEIGHT_COLORS.get(higher_level, self.HEIGHT_COLORS[0])
        shade_factor = max(0.14, 0.28 - (0.04 * min(height_diff - 1, 3)))
        diff_penalty = 4 * min(height_diff, 3)
        return tuple(max(14, int(channel * shade_factor) - diff_penalty) for channel in base)

    # ── Private — city / facility rendering ───────────────────

    def _get_label_font(self) -> pygame.font.Font:
        """Return the lazily-initialised city/facility name label font."""
        if self._label_font is None:
            self._label_font = pygame.font.SysFont("consolas", 12)
        return self._label_font

    def _get_small_font(self) -> pygame.font.Font:
        """Return the lazily-initialised small bold font used for badge text."""
        if self._small_font is None:
            self._small_font = pygame.font.SysFont("consolas", 11, bold=True)
        return self._small_font

    def _render_cities(self, surface: pygame.Surface, camera: Camera) -> None:
        """Draw all cities — sprite tiles, road overlays, and name labels."""
        ts = self.TILE_SIZE
        cam_x, cam_y = camera.get_offset()

        for city in self._map.cities:
            city_tiles = list(city.get_tiles())
            if not city_tiles:
                continue

            xs = [x for x, _ in city_tiles]
            ys = [y for _, y in city_tiles]
            min_x, max_x = min(xs), max(xs)
            min_y, max_y = min(ys), max(ys)
            sx = int(min_x * ts - cam_x)
            sy = int(min_y * ts - cam_y)
            w = (max_x - min_x + 1) * ts
            h = (max_y - min_y + 1) * ts

            # Frustum cull
            if sx + w < 0 or sy + h < 0:
                continue
            sw, sh = surface.get_size()
            if sx > sw or sy > sh:
                continue

            city_sprite = self._sprite_manager.get_sprite("city", 0, 0)
            scaled_city_sprite = None
            if city_sprite:
                scaled_city_sprite = pygame.transform.scale(city_sprite, (ts, ts))

            for tx, ty in city_tiles:
                tile_sx = int(tx * ts - cam_x)
                tile_sy = int(ty * ts - cam_y)

                if self._city_has_road(city, tx, ty):
                    road_mask = self._get_city_road_mask(city, tx, ty)
                    road_sprite = self._get_road_sprite(road_mask)
                    if road_sprite:
                        surface.blit(road_sprite, (tile_sx, tile_sy))
                    else:
                        pygame.draw.rect(surface, (90, 90, 90), (tile_sx, tile_sy, ts, ts))
                elif scaled_city_sprite is not None:
                    surface.blit(scaled_city_sprite, (tile_sx, tile_sy))
                else:
                    pygame.draw.rect(surface, self.CITY_COLOR, (tile_sx, tile_sy, ts, ts))

                pygame.draw.rect(surface, (220, 220, 220), (tile_sx, tile_sy, ts, ts), 1)

            # Name label above the city
            font = self._get_label_font()
            label = font.render(city.name, True, self.CITY_LABEL_COLOR)
            lx = sx + (w - label.get_width()) // 2
            ly = sy - label.get_height() - 2
            # Label background
            bg = pygame.Surface(
                (label.get_width() + 4, label.get_height() + 2), pygame.SRCALPHA
            )
            bg.fill(self.CITY_LABEL_BG)
            surface.blit(bg, (lx - 2, ly))
            surface.blit(label, (lx, ly))

    def _render_facilities(self, surface: pygame.Surface, camera: Camera) -> None:
        """Draw all facilities — sprite tiles, progress bar, glow, badge, and name label."""
        ts = self.TILE_SIZE
        cam_x, cam_y = camera.get_offset()

        for fac in self._map.facilities:
            sx = int(fac.x * ts - cam_x)
            sy = int(fac.y * ts - cam_y)
            w = fac.cols * ts
            h = fac.rows * ts

            # Frustum cull
            if sx + w < 0 or sy + h < 0:
                continue
            sw, sh = surface.get_size()
            if sx > sw or sy > sh:
                continue

            # Pick sprite by facility type, fall back to factory
            sprite_key = self.FACILITY_SPRITE_KEYS.get(fac.facility_type, "factory")
            sprite = self._sprite_manager.get_sprite(sprite_key, 0, 0)
            if sprite is None:
                sprite = self._sprite_manager.get_sprite("factory", 0, 0)
            if sprite:
                scaled = pygame.transform.scale(sprite, (w, h))
                surface.blit(scaled, (sx, sy))
            else:
                color = self.FACILITY_COLORS.get(fac.facility_type, (150, 150, 150))
                pygame.draw.rect(surface, color, (sx, sy, w, h))

            self._render_facility_completion_glow(surface, fac, sx, sy, w, h)

            # Border
            pygame.draw.rect(surface, (200, 200, 150), (sx, sy, w, h), 1)
            self._render_facility_goods_strip(
                surface,
                sx + 4,
                sy + 4,
                list(fac.produces().items()),
                sign="+",
                bg_color=self.FACILITY_STRIP_OUTPUT_BG,
                border_color=self.FACILITY_STRIP_OUTPUT_BORDER,
            )
            self._render_facility_goods_strip(
                surface,
                sx + 4,
                sy + 20,
                list(fac.consumes().items()),
                sign="-",
                bg_color=self.FACILITY_STRIP_INPUT_BG,
                border_color=self.FACILITY_STRIP_INPUT_BORDER,
            )
            self._render_facility_stockpile_badge(surface, fac, sx, sy, w)
            self._render_facility_progress_bar(surface, fac, sx, sy, w, h)

            # Label above
            font = self._get_label_font()
            display_name = fac.facility_type.replace("_", " ").title()
            label_color = self.FACILITY_LABEL_COLORS.get(
                fac.facility_type, self.FACILITY_LABEL_COLOR
            )
            label = font.render(display_name, True, label_color)
            lx = sx + (w - label.get_width()) // 2
            ly = sy - label.get_height() - 2
            bg = pygame.Surface(
                (label.get_width() + 4, label.get_height() + 2), pygame.SRCALPHA
            )
            bg.fill(self.CITY_LABEL_BG)
            surface.blit(bg, (lx - 2, ly))
            surface.blit(label, (lx, ly))

    def _render_facility_completion_glow(
        self,
        surface: pygame.Surface,
        facility,
        sx: int,
        sy: int,
        width: int,
        height: int,
    ) -> None:
        """Flash a colour glow around a facility that just completed a production cycle."""
        pulse_timer = getattr(facility, "pulse_timer", 0.0)
        if pulse_timer <= 0:
            return

        pulse_ratio = min(1.0, pulse_timer / max(getattr(facility, "PULSE_DURATION", 1.0), 0.001))
        glow_color = self._facility_output_color(facility)
        padding = 6
        glow = pygame.Surface((width + padding * 2, height + padding * 2), pygame.SRCALPHA)
        inner_alpha = max(18, int(56 * pulse_ratio))
        outline_alpha = max(24, int(self.FACILITY_GLOW_ALPHA * pulse_ratio))
        pygame.draw.rect(
            glow,
            (*glow_color, inner_alpha),
            (padding, padding, width, height),
        )
        pygame.draw.rect(
            glow,
            (*glow_color, outline_alpha),
            glow.get_rect().inflate(-4, -4),
            3,
        )
        surface.blit(glow, (sx - padding, sy - padding))

    def _render_facility_progress_bar(
        self,
        surface: pygame.Surface,
        facility,
        sx: int,
        sy: int,
        width: int,
        height: int,
    ) -> None:
        """Draw a small production-cycle progress bar at the bottom edge of a facility."""
        bar_w = max(20, width - 8)
        bar_h = 6
        bar_x = sx + 4
        bar_y = sy + height - bar_h - 4
        active = self._game_state is not None and facility.can_produce()
        progress = self._game_state.production_cycle_progress if active else 0.0
        fill_color = self._facility_output_color(facility) if active else self.FACILITY_PROGRESS_IDLE

        pygame.draw.rect(surface, self.FACILITY_PROGRESS_BG, (bar_x, bar_y, bar_w, bar_h))
        if progress > 0:
            fill_w = max(1, int(bar_w * progress))
            pygame.draw.rect(surface, fill_color, (bar_x, bar_y, fill_w, bar_h))
            if fill_w > 2:
                pygame.draw.line(
                    surface,
                    (255, 255, 255),
                    (bar_x + fill_w - 1, bar_y),
                    (bar_x + fill_w - 1, bar_y + bar_h - 1),
                )
        pygame.draw.rect(surface, self.FACILITY_PROGRESS_BORDER, (bar_x, bar_y, bar_w, bar_h), 1)

    def _render_facility_stockpile_badge(
        self,
        surface: pygame.Surface,
        facility,
        sx: int,
        sy: int,
        width: int,
    ) -> None:
        """Render a small output-stock count badge in the top-right corner of a facility."""
        font = self._get_small_font()
        text_value = self._format_amount_label(
            self._facility_output_waiting(facility)
        )
        text_color = self._facility_output_color(facility)
        label = font.render(text_value, True, text_color)
        badge_w = max(18, label.get_width() + 8)
        badge_h = label.get_height() + 4
        badge_x = sx + width - badge_w - 4
        badge_y = sy + 4

        badge = pygame.Surface((badge_w, badge_h), pygame.SRCALPHA)
        badge.fill(self.FACILITY_BADGE_BG)
        pygame.draw.rect(badge, (*text_color, 255), badge.get_rect(), 1)
        badge.blit(
            label,
            ((badge_w - label.get_width()) // 2, (badge_h - label.get_height()) // 2),
        )
        surface.blit(badge, (badge_x, badge_y))

    def _render_facility_goods_strip(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        goods: list[tuple[str, float]],
        *,
        sign: str,
        bg_color: tuple[int, int, int, int],
        border_color: tuple[int, int, int],
    ) -> None:
        """Draw a row of cargo icons with amounts, prefixed by sign ('+' or '−')."""
        if not goods:
            return

        font = self._get_small_font()
        sign_label = font.render(sign, True, border_color)
        strip_h = self.FACILITY_ICON_SIZE + 4
        strip_w = 4 + sign_label.get_width() + 4
        amount_labels: list[str] = []
        for _, amount in goods:
            amount_label = self._format_amount_label(amount, hide_one=True)
            amount_labels.append(amount_label)
            strip_w += self.FACILITY_ICON_SIZE + 3
            if amount_label:
                strip_w += font.size(amount_label)[0] + 2

        strip = pygame.Surface((strip_w, strip_h), pygame.SRCALPHA)
        strip.fill(bg_color)
        pygame.draw.rect(strip, (*border_color, 255), strip.get_rect(), 1)
        strip.blit(sign_label, (3, (strip_h - sign_label.get_height()) // 2))

        cursor_x = 3 + sign_label.get_width() + 4
        icon_y = (strip_h - self.FACILITY_ICON_SIZE) // 2
        for (cargo_key, _), amount_label in zip(goods, amount_labels, strict=False):
            self._blit_cargo_icon(strip, cargo_key, cursor_x, icon_y, self.FACILITY_ICON_SIZE)
            cursor_x += self.FACILITY_ICON_SIZE + 2
            if amount_label:
                amount_surface = font.render(amount_label, True, (255, 255, 255))
                strip.blit(amount_surface, (cursor_x, (strip_h - amount_surface.get_height()) // 2))
                cursor_x += amount_surface.get_width() + 2
            cursor_x += 1

        surface.blit(strip, (x, y))

    def _blit_cargo_icon(
        self,
        surface: pygame.Surface,
        cargo_key: str,
        x: int,
        y: int,
        size: int,
    ) -> None:
        """Blit a cargo icon at (x, y); falls back to a coloured letter tile if no sprite."""
        icon = self._get_cargo_icon(cargo_key, size)
        if icon is not None:
            surface.blit(icon, (x, y))
            return

        fallback_rect = pygame.Rect(x, y, size, size)
        pygame.draw.rect(surface, self._facility_output_color(cargo_key), fallback_rect)
        pygame.draw.rect(surface, (20, 20, 20), fallback_rect, 1)
        label = cargo_key[:1].upper()
        font = self._get_small_font()
        text = font.render(label, True, (20, 20, 20))
        surface.blit(
            text,
            (
                fallback_rect.x + (size - text.get_width()) // 2,
                fallback_rect.y + (size - text.get_height()) // 2,
            ),
        )

    def _get_cargo_icon(self, cargo_key: str, size: int) -> pygame.Surface | None:
        """Return a cached scaled cargo icon Surface, or None if no sprite is registered."""
        sprite_key = self.CARGO_ICON_SPRITE_KEYS.get(cargo_key)
        if sprite_key is None:
            return None

        cache_key = (sprite_key, size)
        if cache_key not in self._cargo_icon_cache:
            sprite = self._sprite_manager.get_sprite(sprite_key, 0, 0)
            if sprite is None:
                self._cargo_icon_cache[cache_key] = None
            else:
                self._cargo_icon_cache[cache_key] = pygame.transform.smoothscale(
                    sprite,
                    (size, size),
                )
        return self._cargo_icon_cache[cache_key]

    def _facility_output_color(self, facility_or_cargo) -> tuple[int, int, int]:
        """Return the display colour for a facility or cargo key string."""
        if isinstance(facility_or_cargo, str):
            cargo_key = facility_or_cargo
        else:
            outputs = tuple(facility_or_cargo.produces())
            cargo_key = outputs[0] if outputs else ""
        return self.CARGO_KEY_COLORS.get(cargo_key, self.FACILITY_BADGE_TEXT)

    def _facility_output_waiting(self, facility) -> float:
        """Return output cargo waiting, preferring game_state for stop-level accuracy."""
        if self._game_state is not None:
            return self._game_state.get_facility_output_waiting(facility)
        return facility.output_stockpile()

    @staticmethod
    def _format_amount_label(amount: float, *, hide_one: bool = False) -> str:
        """Format an amount as a compact string; return '' for 1.0 when hide_one is True."""
        if hide_one and abs(amount - 1.0) < 0.05:
            return ""
        if abs(amount - round(amount)) < 0.05:
            return str(int(round(amount)))
        return f"{amount:.1f}"
