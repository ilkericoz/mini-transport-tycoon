"""GameWindow — Pygame window, event handling, and render loop."""

from __future__ import annotations

from dataclasses import dataclass

import pygame
import pygame_gui

from src.core.map import Map
from src.core.terrain import Terrain
from src.ui.camera import Camera
from src.ui.map_renderer import MapRenderer
from src.ui.minimap import Minimap
from src.ui.sprite_manager import SpriteManager
from src.ui.game_mode import GameMode
from src.core.game_state import GameState
from src.core.speed_type import SpeedType


@dataclass(frozen=True)
class BottomControlsLayout:
    """Pre-computed pixel rects for the bottom toolbar and speed buttons."""

    panel_height: int
    toolbar_rects: dict[GameMode, pygame.Rect]
    speed_rects: dict[SpeedType, pygame.Rect]

class GameWindow:
    """
    The main Pygame window — handles display setup, input, and rendering.
    """

    SCREEN_WIDTH = 1024
    SCREEN_HEIGHT = 768
    FPS = 60
    TITLE = "Mini Transport Tycoon"
    BG_COLOR = (20, 20, 30)

    # HUD
    FONT_SIZE = 16
    HUD_COLOR = (236, 240, 244)
    HUD_MUTED_COLOR = (154, 165, 177)
    HUD_PANEL_BG_COLOR = (18, 23, 30, 210)
    HUD_PANEL_BORDER_COLOR = (255, 255, 255, 45)
    HUD_ACCENT_COLOR = (196, 210, 223)
    HUD_LOW_FUNDS_COLOR = (255, 220, 80)
    HUD_CRITICAL_FUNDS_COLOR = (255, 95, 95)
    HUD_PANEL_PADDING = 12
    HUD_PANEL_GAP = 6
    HUD_PANEL_CORNER_RADIUS = 12
    HUD_LABEL_FONT_SIZE = 13
    HUD_BALANCE_FONT_SIZE = 28
    HUD_META_FONT_SIZE = 16
    HUD_ROW_FONT_SIZE = 15

    #tool panel
    BOTTOM_PANEL_HEIGHT = 50
    PANEL_PADDING = 8
    PANEL_GAP = 6
    TOOLBAR_BUTTON_HEIGHT = 36
    TOOLBAR_BUTTON_PREFERRED_WIDTH = 108
    TOOLBAR_BUTTON_MIN_SHARED_WIDTH = 78
    TOOLBAR_BUTTON_WRAP_TARGET_WIDTH = 84
    SPEED_BUTTON_HEIGHT = 36
    SPEED_BUTTON_PREFERRED_WIDTH = 52

    def __init__(self, game_map: Map, terrain: Terrain,game_state: GameState) -> None:
        """Initialise the display, sprite manager, renderer, camera, and UI."""
        pygame.init()
        pygame.display.set_caption(self.TITLE)

        # Reuse the current display size when a window already exists so
        # recreating GameWindow (e.g. reset/load_game/demo) doesn't snap
        # the player back to 1024x768 or out of fullscreen.
        existing = pygame.display.get_surface()
        if existing is not None:
            screen_w, screen_h = existing.get_size()
            is_fullscreen = bool(existing.get_flags() & pygame.FULLSCREEN)
        else:
            screen_w, screen_h = self.SCREEN_WIDTH, self.SCREEN_HEIGHT
            is_fullscreen = False
        display_flags = pygame.FULLSCREEN if is_fullscreen else pygame.RESIZABLE

        self._screen = pygame.display.set_mode(
            (screen_w, screen_h), display_flags
        )
        self._clock = pygame.time.Clock()
        self._running = True

        self._map = game_map
        self._terrain = terrain
        
        # Setup sprites
        self._sprite_manager = SpriteManager()
        self._sprite_manager.load_sheet("roads", "game/assets/images/roads.png", 48, 48)
        self._sprite_manager.load_sheet("city", "game/assets/images/city.png", 46, 46)
        self._sprite_manager.load_sheet("factory", "game/assets/images/factory.png", 92, 93)
        self._sprite_manager.load_sheet("farm", "game/assets/images/farm.png", 92, 92)
        self._sprite_manager.load_sheet("mine", "game/assets/images/mine.png", 92, 92)
        self._sprite_manager.load_sheet("stop", "game/assets/images/stop.png", 46, 48)
        self._sprite_manager.load_sheet("bus_small", "game/assets/images/bus_small.png", 100, 100)
        self._sprite_manager.load_sheet("rice_small", "game/assets/images/rice_small.png", 100, 100)
        self._sprite_manager.load_sheet("iron_small", "game/assets/images/iron_small.png", 100, 100)
        self._sprite_manager.load_sheet("steel_small", "game/assets/images/steel_small.png", 100, 100)

        self._renderer = MapRenderer(
            game_map,
            self._sprite_manager,
            terrain,
            game_state=game_state,
        )
        self._camera = Camera(
            map_width_px=game_map.width * MapRenderer.TILE_SIZE,
            map_height_px=game_map.height * MapRenderer.TILE_SIZE,
            screen_width=screen_w,
            screen_height=screen_h,
        )
        self._minimap = Minimap(
            game_map,
            self._camera,
            bottom_padding=self.BOTTOM_PANEL_HEIGHT,
        )

        hud_font_name = "trebuchetms"
        self._hud_label_font = pygame.font.SysFont(
            hud_font_name, self.HUD_LABEL_FONT_SIZE, bold=True
        )
        self._hud_balance_font = pygame.font.SysFont(
            hud_font_name, self.HUD_BALANCE_FONT_SIZE, bold=True
        )
        self._hud_meta_font = pygame.font.SysFont(
            hud_font_name, self.HUD_META_FONT_SIZE
        )
        self._hud_row_font = pygame.font.SysFont(
            hud_font_name, self.HUD_ROW_FONT_SIZE
        )

        # Tile under mouse cursor
        self._hover_tile: tuple[int, int] | None = None

        self._game_state = game_state
        self._ui_manager = pygame_gui.UIManager((screen_w, screen_h), 'game/assets/theme.json')
        self._mode = GameMode.NORMAL
        self._speed = SpeedType.NORMAL
        self._toolbar_buttons = {}
        self._speed_buttons = {}
        self._bottom_panel_height = self.BOTTOM_PANEL_HEIGHT
        self._create_toolbar()
        self._feedback_label = None
        self._feedback_label_text: str | None = None
        self._feedback_timer = 0.0

        self._create_speed_controls()

        self._resize_callbacks: list = []
        self._is_fullscreen = is_fullscreen
        self._windowed_size: tuple[int, int] | None = None

    # ── Public ──────────────────────────────────────────────────

    @property
    def running(self) -> bool:
        """False after a QUIT event is received."""
        return self._running

    @property
    def mode(self):
        """The currently active GameMode (toolbar selection)."""
        return self._mode

    def handle_event(self, event) -> None:
        """Handle QUIT, resize, F11 fullscreen, mouse hover, and toolbar clicks."""
        self._ui_manager.process_events(event)
        if event.type == pygame.QUIT:
            self._running = False

        elif event.type == pygame.VIDEORESIZE:
            self._apply_resize(event.w, event.h)

        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self._toggle_fullscreen()

        elif event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            self._hover_tile = self.screen_to_tile((mx, my))
        elif event.type == pygame_gui.UI_BUTTON_PRESSED:
            for mode, button in self._toolbar_buttons.items():
                if event.ui_element == button:
                    self.set_mode(mode)
                    break
            for speed, button in self._speed_buttons.items():
                if event.ui_element == button:
                    self.set_speed(speed)
                    break

    def handle_input(self) -> None:
        """Process all pending events and continuous key presses."""
        # Continuous key-held movement
        keys = pygame.key.get_pressed()
        speed = self._camera.speed
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self._camera.move(-speed, 0)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self._camera.move(speed, 0)
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self._camera.move(0, -speed)
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self._camera.move(0, speed)

    def _toggle_fullscreen(self) -> None:
        """Swap between RESIZABLE window and borderless fullscreen.

        Remembers the windowed size so F11 twice round-trips back to the
        same layout instead of leaving the player on a 1024x768 default.
        """
        if self._is_fullscreen:
            w, h = self._windowed_size or (self.SCREEN_WIDTH, self.SCREEN_HEIGHT)
            self._is_fullscreen = False
            self._apply_resize(w, h)
        else:
            self._windowed_size = self._screen.get_size()
            info = pygame.display.Info()
            self._is_fullscreen = True
            self._apply_resize(info.current_w, info.current_h)

    def _apply_resize(self, width: int, height: int) -> None:
        """Handle window resize — update screen surface, camera, and UI."""
        flags = pygame.FULLSCREEN if self._is_fullscreen else pygame.RESIZABLE
        self._screen = pygame.display.set_mode(
            (width, height), flags
        )
        self._camera.update_screen_size(width, height)
        self._ui_manager.set_window_resolution((width, height))

        # Only rebuild the buttons we manage here — do NOT call
        # clear_and_reset(), which would silently kill buttons owned by
        # the active State (shop/fleet/finances) without them knowing.
        for btn in self._toolbar_buttons.values():
            btn.kill()
        self._toolbar_buttons.clear()
        self._create_toolbar()
        for btn in self._speed_buttons.values():
            btn.kill()
        self._speed_buttons.clear()
        self._create_speed_controls()

        for cb in list(self._resize_callbacks):
            cb(width, height)

    def add_resize_callback(self, cb) -> None:
        """Register a callable invoked with (w, h) after every window resize."""
        self._resize_callbacks.append(cb)

    def remove_resize_callback(self, cb) -> None:
        """Unregister a previously added resize callback."""
        if cb in self._resize_callbacks:
            self._resize_callbacks.remove(cb)

    def _sync_screen_size(self) -> None:
        """Ensure camera matches the actual display surface size.

        Catches resize changes that bypass VIDEORESIZE (e.g. maximize on
        some platforms, DPI scaling mismatches on WSL/Windows).
        """
        actual = self._screen.get_size()
        if actual != (self._camera._screen_width, self._camera._screen_height):
            self._apply_resize(*actual)

    def render(self) -> None:
        """Draw everything to the screen.

        Convenience wrapper around render_world + render_ui for callers
        that don't need to insert world-space overlays between the two.
        """
        self.render_world()
        self.render_ui()

    def render_world(self) -> None:
        """Draw the world layer: background, map, stops, vehicles, minimap, HUD.

        Called first so state-level overlays (route lines, floating text,
        drag previews) can draw on top of the world but still sit under
        the pygame_gui toolbar drawn by render_ui.
        """
        self._sync_screen_size()
        self._screen.fill(self.BG_COLOR)

        self._renderer.render(self._screen, self._camera, self._mode)
        self._renderer.render_stop_cargo(
            self._screen, self._camera, self._game_state.stops,
        )
        self._renderer.render_vehicles(
            self._screen, self._camera, self._game_state.owned_vehicles,
        )
        self._minimap.render(self._screen)

        self._draw_hud()

    def render_ui(self) -> None:
        """Draw the UI layer on top of whatever is already on the screen."""
        self._draw_bottom_panel_bg()
        self._ui_manager.draw_ui(self._screen)

    def render_minimap_overlay(self) -> None:
        """Redraw the minimap on top of any overlays drawn by the state.

        Called by State.render() after route/floating-text overlays so that
        world-space lines don't visually cross the minimap frame.
        """
        self._minimap.render(self._screen)

    def screen_to_tile(self, pos) -> tuple[int, int] | None:
        """Convert a screen pixel position to a map tile coordinate, or None if over UI."""
        mx, my = pos
        if self._minimap.contains_point(mx, my, self._screen.get_size()):
            return None
        return self._renderer.screen_to_tile(mx,my,self._camera)

    def handle_minimap_click(self, pos: tuple[int, int]) -> bool:
        """Forward a screen click to the minimap; return True if consumed."""
        return self._minimap.handle_click(*pos)

    def set_speed(self,speed) -> None:
        """Set simulation speed, highlight the matching button, and pause/run the sim."""
        self._speed = speed
        for s, btn in self._speed_buttons.items():
            if s == speed:
                btn.select()
            else:
                btn.unselect()
        if speed == SpeedType.PAUSE:
            self._game_state.pause()
        else:
            self._game_state.run()
            self._game_state.set_speed(speed)

    def set_mode(self, mode) -> None:
        """Activate mode and update toolbar button selection highlights."""
        self._mode = mode

        for m, btn in self._toolbar_buttons.items():
            if m == mode:
                btn.select()
            else:
                btn.unselect()

    def update(self, dt) -> None:
        """Tick UI manager, show city-growth banners, and manage feedback label lifetime."""
        self._ui_manager.update(dt)
        for city in self._game_state.consume_city_growth():
            self.show_feedback_label(
                f"{city.name} grew! Pop: {int(city.population)}",
                duration=2.0
            )
        if self._feedback_label:
            self._feedback_timer -= dt
            if self._feedback_timer <= 0:
                self._feedback_label.kill()
                self._feedback_label = None
            else:
                self._recenter_feedback_label()

    def show_feedback_label(self, text, duration=2.0) -> None:
        """Display a centred feedback banner for duration seconds."""
        if self._feedback_label:
            self._feedback_label.kill()
        rect = self._feedback_label_rect(text)
        self._feedback_label = pygame_gui.elements.UILabel(
            relative_rect=rect, text=text, manager=self._ui_manager
        )
        self._feedback_label_text = text
        self._feedback_timer = duration

    def _feedback_label_rect(self, text: str) -> pygame.Rect:
        """Compute a centred Rect for the feedback label based on text length."""
        screen_w, screen_h = self._screen.get_size()
        font = pygame.font.Font(None, 24)
        text_w, text_h = font.size(text)
        padding_x, padding_y = 40, 12
        max_w = max(120, screen_w - 40)
        width = min(text_w + padding_x, max_w)
        height = text_h + padding_y
        return pygame.Rect(
            (screen_w - width) // 2, screen_h // 2, width, height
        )

    def _recenter_feedback_label(self) -> None:
        """Reposition or resize the feedback label after a window resize."""
        text = getattr(self, "_feedback_label_text", None)
        if text is None:
            return
        rect = self._feedback_label_rect(text)
        if rect.size != self._feedback_label.rect.size:
            self._feedback_label.set_dimensions(rect.size)
        self._feedback_label.set_relative_position(rect.topleft)

    # ── Private ─────────────────────────────────────────────────

    def _hud_balance_color(self, capital: int) -> tuple[int, int, int]:
        """Return red/yellow/white depending on how close the player is to bankruptcy."""
        if capital < GameState.CRITICAL_FUNDS_THRESHOLD:
            return self.HUD_CRITICAL_FUNDS_COLOR
        if capital < GameState.LOW_FUNDS_THRESHOLD:
            return self.HUD_LOW_FUNDS_COLOR
        return self.HUD_COLOR

    def _hud_rows(self) -> list[tuple[str, str]]:
        """Return (label, value) pairs displayed in the HUD info section."""
        return [
            ("Mode", self._mode.label),
            ("Vehicles", str(len(self._game_state.owned_vehicles))),
            ("Active routes", str(self._game_state.active_route_count)),
        ]

    def _draw_hud(self) -> None:
        """Draw a player-facing HUD panel in the top-left corner."""
        capital = self._game_state.player_capital
        header_label = self._hud_label_font.render(
            "Balance", True, self.HUD_MUTED_COLOR
        )
        balance_value = self._hud_balance_font.render(
            f"${capital:,.0f}",
            True,
            self._hud_balance_color(capital),
        )
        time_value = self._hud_meta_font.render(
            self._game_state.formatted_game_time,
            True,
            self.HUD_ACCENT_COLOR,
        )

        rendered_rows = [
            (
                self._hud_row_font.render(label, True, self.HUD_MUTED_COLOR),
                self._hud_row_font.render(value, True, self.HUD_COLOR),
            )
            for label, value in self._hud_rows()
        ]

        row_width = max(
            (
                label_surf.get_width()
                + self.HUD_PANEL_GAP * 4
                + value_surf.get_width()
                for label_surf, value_surf in rendered_rows
            ),
            default=0,
        )
        panel_width = max(
            header_label.get_width(),
            balance_value.get_width(),
            time_value.get_width(),
            row_width,
        ) + self.HUD_PANEL_PADDING * 2

        panel_height = (
            self.HUD_PANEL_PADDING
            + header_label.get_height()
            + 2
            + balance_value.get_height()
            + 4
            + time_value.get_height()
            + self.HUD_PANEL_GAP * 2
            + 1
            + self.HUD_PANEL_GAP * 2
            + sum(
                max(label.get_height(), value.get_height())
                for label, value in rendered_rows
            )
            + self.HUD_PANEL_GAP * max(0, len(rendered_rows) - 1)
            + self.HUD_PANEL_PADDING
        )

        panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        panel_rect = panel_surface.get_rect(topleft=(12, 12))
        pygame.draw.rect(
            panel_surface,
            self.HUD_PANEL_BG_COLOR,
            panel_surface.get_rect(),
            border_radius=self.HUD_PANEL_CORNER_RADIUS,
        )
        pygame.draw.rect(
            panel_surface,
            self.HUD_PANEL_BORDER_COLOR,
            panel_surface.get_rect(),
            width=1,
            border_radius=self.HUD_PANEL_CORNER_RADIUS,
        )

        y_offset = self.HUD_PANEL_PADDING
        panel_surface.blit(header_label, (self.HUD_PANEL_PADDING, y_offset))
        y_offset += header_label.get_height() + 2
        panel_surface.blit(balance_value, (self.HUD_PANEL_PADDING, y_offset))
        y_offset += balance_value.get_height() + 4
        panel_surface.blit(time_value, (self.HUD_PANEL_PADDING, y_offset))
        y_offset += time_value.get_height() + self.HUD_PANEL_GAP * 2

        divider_y = y_offset
        pygame.draw.line(
            panel_surface,
            self.HUD_PANEL_BORDER_COLOR,
            (self.HUD_PANEL_PADDING, divider_y),
            (panel_width - self.HUD_PANEL_PADDING, divider_y),
            1,
        )
        y_offset += self.HUD_PANEL_GAP * 2

        for index, (label_surf, value_surf) in enumerate(rendered_rows):
            panel_surface.blit(label_surf, (self.HUD_PANEL_PADDING, y_offset))
            panel_surface.blit(
                value_surf,
                (
                    panel_width - self.HUD_PANEL_PADDING - value_surf.get_width(),
                    y_offset,
                ),
            )
            y_offset += max(label_surf.get_height(), value_surf.get_height())
            if index < len(rendered_rows) - 1:
                y_offset += self.HUD_PANEL_GAP

        self._screen.blit(panel_surface, panel_rect.topleft)
    
    @staticmethod
    def _row_rects(
        items: list,
        area_left: int,
        area_width: int,
        y: int,
        button_width: int,
        button_height: int,
        gap: int,
    ) -> dict:
        """Compute a centred row of equally spaced button rects for the given items."""
        row_width = len(items) * button_width + max(0, len(items) - 1) * gap
        start_x = area_left + max(0, (area_width - row_width) // 2)
        rects = {}
        for index, item in enumerate(items):
            rects[item] = pygame.Rect(
                start_x + index * (button_width + gap),
                y,
                button_width,
                button_height,
            )
        return rects

    def _build_bottom_controls_layout(self) -> BottomControlsLayout:
        """Compute pixel rects for all toolbar and speed buttons at the current window size."""
        screen_w, screen_h = self._screen.get_size()
        modes = [
            GameMode.NORMAL,
            GameMode.ROAD_BUILD,
            GameMode.TERRAFORM,
            GameMode.DEMOLISH,
            GameMode.SELECT,
            GameMode.STOP_PLACE,
            GameMode.ROUTE_BUILD,
        ]
        speeds = [
            SpeedType.PAUSE,
            SpeedType.NORMAL,
            SpeedType.FAST,
            SpeedType.VERY_FAST,
        ]
        padding = self.PANEL_PADDING
        gap = self.PANEL_GAP
        toolbar_h = self.TOOLBAR_BUTTON_HEIGHT
        speed_h = self.SPEED_BUTTON_HEIGHT
        full_width = max(1, screen_w - padding * 2)

        raw_speed_w = max(
            1,
            (full_width - gap * (len(speeds) - 1)) // len(speeds),
        )
        speed_button_w = min(self.SPEED_BUTTON_PREFERRED_WIDTH, raw_speed_w)
        speed_total_w = len(speeds) * speed_button_w + gap * (len(speeds) - 1)

        shared_left = padding + speed_total_w + gap
        shared_width = max(0, screen_w - shared_left - padding)
        shared_button_w = 0
        if shared_width > 0:
            shared_button_w = min(
                self.TOOLBAR_BUTTON_PREFERRED_WIDTH,
                max(
                    1,
                    (shared_width - gap * (len(modes) - 1)) // len(modes),
                ),
            )

        toolbar_rects: dict[GameMode, pygame.Rect]
        if shared_button_w >= self.TOOLBAR_BUTTON_MIN_SHARED_WIDTH:
            panel_height = max(self.BOTTOM_PANEL_HEIGHT, toolbar_h + padding * 2)
            row_y = screen_h - panel_height + (panel_height - toolbar_h) // 2
            toolbar_rects = self._row_rects(
                modes,
                shared_left,
                shared_width,
                row_y,
                shared_button_w,
                toolbar_h,
                gap,
            )
        else:
            columns = min(
                len(modes),
                max(
                    1,
                    (full_width + gap) // (self.TOOLBAR_BUTTON_WRAP_TARGET_WIDTH + gap),
                ),
            )
            toolbar_button_w = min(
                self.TOOLBAR_BUTTON_PREFERRED_WIDTH,
                max(1, (full_width - gap * (columns - 1)) // columns),
            )
            rows = (len(modes) + columns - 1) // columns
            toolbar_block_h = rows * toolbar_h + max(0, rows - 1) * gap
            panel_height = max(
                self.BOTTOM_PANEL_HEIGHT,
                padding + toolbar_block_h + gap + speed_h + padding,
            )
            toolbar_top = screen_h - panel_height + padding
            toolbar_rects = {}
            for row in range(rows):
                row_modes = modes[row * columns:(row + 1) * columns]
                toolbar_rects.update(
                    self._row_rects(
                        row_modes,
                        padding,
                        full_width,
                        toolbar_top + row * (toolbar_h + gap),
                        toolbar_button_w,
                        toolbar_h,
                        gap,
                    )
                )

        speed_y = screen_h - panel_height + panel_height - padding - speed_h
        speed_rects = {}
        for index, speed in enumerate(speeds):
            speed_rects[speed] = pygame.Rect(
                padding + index * (speed_button_w + gap),
                speed_y,
                speed_button_w,
                speed_h,
            )

        return BottomControlsLayout(
            panel_height=panel_height,
            toolbar_rects=toolbar_rects,
            speed_rects=speed_rects,
        )

    def _create_toolbar(self) -> None:
        """Instantiate toolbar mode-select buttons from the computed layout."""
        layout = self._build_bottom_controls_layout()
        self._bottom_panel_height = layout.panel_height
        self._minimap.set_bottom_padding(layout.panel_height)

        for mode, rect in layout.toolbar_rects.items():
            btn = pygame_gui.elements.UIButton(
                relative_rect=rect,
                text=mode.label,
                manager=self._ui_manager,
                object_id="#toolbar_button",
            )
            self._toolbar_buttons[mode] = btn
        self._toolbar_buttons[self._mode].select()

    def _create_speed_controls(self) -> None:
        """Instantiate speed-select buttons (Pause/Normal/Fast/VeryFast) from the layout."""
        layout = self._build_bottom_controls_layout()
        self._bottom_panel_height = layout.panel_height
        self._minimap.set_bottom_padding(layout.panel_height)

        for speed, rect in layout.speed_rects.items():
            btn = pygame_gui.elements.UIButton(
                relative_rect=rect,
                text=speed.label,
                manager=self._ui_manager,
            )
            self._speed_buttons[speed] = btn
        self._speed_buttons[self._speed].select()
    
    def _draw_bottom_panel_bg(self) -> None:
        """Render a semi-transparent dark strip behind the toolbar buttons."""
        screen_w, screen_h = self._screen.get_size()
        panel_rect = pygame.Rect(
            0,
            screen_h - self._bottom_panel_height,
            screen_w,
            self._bottom_panel_height,
        )

        s = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        s.fill((40, 40, 50, 220))  # semi-transparent dark panel
        self._screen.blit(s, panel_rect.topleft)
