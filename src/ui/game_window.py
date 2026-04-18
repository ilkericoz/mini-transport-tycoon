"""GameWindow — Pygame window, event handling, and render loop."""

from __future__ import annotations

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
    HUD_VALUE_FONT_SIZE = 18
    HUD_LABEL_FONT_SIZE = 14
    HUD_BALANCE_FONT_SIZE = 30
    HUD_COLOR = (236, 239, 244)
    HUD_MUTED_COLOR = (150, 160, 176)
    HUD_BG_COLOR = (18, 22, 28, 210)
    HUD_BORDER_COLOR = (72, 83, 97, 235)
    HUD_DIVIDER_COLOR = (58, 68, 82, 235)
    HUD_HEALTHY_COLOR = (132, 232, 166)
    HUD_LOW_COLOR = (248, 214, 94)
    HUD_CRITICAL_COLOR = (255, 106, 106)

    #tool panel
    BOTTOM_PANEL_HEIGHT = 50

    def __init__(self, game_map: Map, terrain: Terrain,game_state: GameState) -> None:
        pygame.init()
        pygame.display.set_caption(self.TITLE)

        self._screen = pygame.display.set_mode(
            (self.SCREEN_WIDTH, self.SCREEN_HEIGHT), pygame.RESIZABLE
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

        self._renderer = MapRenderer(game_map, self._sprite_manager, terrain)
        self._camera = Camera(
            map_width_px=game_map.width * MapRenderer.TILE_SIZE,
            map_height_px=game_map.height * MapRenderer.TILE_SIZE,
            screen_width=self.SCREEN_WIDTH,
            screen_height=self.SCREEN_HEIGHT,
        )
        self._minimap = Minimap(
            game_map,
            self._camera,
            bottom_padding=self.BOTTOM_PANEL_HEIGHT,
        )

        self._hud_label_font = pygame.font.SysFont("consolas", self.HUD_LABEL_FONT_SIZE, bold=True)
        self._hud_value_font = pygame.font.SysFont("consolas", self.HUD_VALUE_FONT_SIZE)
        self._hud_balance_font = pygame.font.SysFont("consolas", self.HUD_BALANCE_FONT_SIZE, bold=True)

        # Tile under mouse cursor
        self._hover_tile: tuple[int, int] | None = None

        self._game_state = game_state
        self._ui_manager = pygame_gui.UIManager((self.SCREEN_WIDTH,self.SCREEN_HEIGHT), 'game/assets/theme.json')
        self._toolbar_buttons = {}
        self._create_toolbar()
        self._mode = GameMode.NORMAL
        self._feedback_label = None
        self._feedback_timer = 0.0

        self._speed = SpeedType.NORMAL
        self._speed_buttons = {}
        self._create_speed_controls()

        self._resize_callbacks: list = []

    # ── Public ──────────────────────────────────────────────────

    @property
    def running(self) -> bool:
        return self._running
    @property
    def mode(self):
        return self._mode
    
    def handle_event(self, event) -> None:
        self._ui_manager.process_events(event)
        if event.type == pygame.QUIT:
            self._running = False

        elif event.type == pygame.VIDEORESIZE:
            self._apply_resize(event.w, event.h)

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

    def _apply_resize(self, width: int, height: int) -> None:
        """Handle window resize — update screen surface, camera, and UI."""
        self._screen = pygame.display.set_mode(
            (width, height), pygame.RESIZABLE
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
        mx, my = pos
        if self._minimap.contains_point(mx, my, self._screen.get_size()):
            return None
        return self._renderer.screen_to_tile(mx,my,self._camera)

    def handle_minimap_click(self, pos: tuple[int, int]) -> bool:
        return self._minimap.handle_click(*pos)
    
    def set_speed(self,speed) -> None:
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
        self._mode = mode

        for m, btn in self._toolbar_buttons.items():
            if m == mode:
                btn.select()
            else:
                btn.unselect()
    def update(self, dt) -> None:
        self._ui_manager.update(dt)
        if self._feedback_label:
            self._feedback_timer -= dt
            if self._feedback_timer <=0:
                self._feedback_label.kill()
                self._feedback_label = None
    
    def show_feedback_label(self, text,duration=2.0) -> None:
        if self._feedback_label:
            self._feedback_label.kill()
        width, height = self._screen.get_size()
        rect = pygame.Rect(width//2-150, height//2,300,40)
        self._feedback_label = pygame_gui.elements.UILabel(relative_rect=rect,text=text, manager=self._ui_manager)
        self._feedback_timer=duration

    # ── Private ─────────────────────────────────────────────────

    def _draw_hud(self) -> None:
        """Draw the player-facing HUD panel in the top-left corner."""
        panel_margin = 12
        panel_padding = 14
        header_gap = 4
        section_gap = 12
        row_gap = 8
        row_value_gap = 24

        capital = self._game_state.player_capital
        if self._game_state.is_critical_funds:
            capital_color = self.HUD_CRITICAL_COLOR
        elif self._game_state.is_low_funds:
            capital_color = self.HUD_LOW_COLOR
        else:
            capital_color = self.HUD_HEALTHY_COLOR

        header_label = self._hud_label_font.render("BALANCE", True, self.HUD_MUTED_COLOR)
        balance_value = self._hud_balance_font.render(
            f"${capital:,.0f}",
            True,
            capital_color,
        )
        stat_rows = [
            (
                self._hud_label_font.render("TIME", True, self.HUD_MUTED_COLOR),
                self._hud_value_font.render(
                    self._game_state.formatted_game_time,
                    True,
                    self.HUD_COLOR,
                ),
            ),
            (
                self._hud_label_font.render("MODE", True, self.HUD_MUTED_COLOR),
                self._hud_value_font.render(
                    self._format_mode_label(self._mode),
                    True,
                    self.HUD_COLOR,
                ),
            ),
            (
                self._hud_label_font.render("FLEET", True, self.HUD_MUTED_COLOR),
                self._hud_value_font.render(
                    f"{len(self._game_state.owned_vehicles)} owned",
                    True,
                    self.HUD_COLOR,
                ),
            ),
            (
                self._hud_label_font.render("ROUTES", True, self.HUD_MUTED_COLOR),
                self._hud_value_font.render(
                    f"{self._game_state.active_route_count} active",
                    True,
                    self.HUD_COLOR,
                ),
            ),
        ]

        row_content_width = max(
            label.get_width() + row_value_gap + value.get_width()
            for label, value in stat_rows
        )
        panel_width = max(
            260,
            header_label.get_width() + panel_padding * 2,
            balance_value.get_width() + panel_padding * 2,
            row_content_width + panel_padding * 2,
        )
        stat_rows_height = sum(
            max(label.get_height(), value.get_height())
            for label, value in stat_rows
        )
        panel_height = (
            panel_padding * 2
            + header_label.get_height()
            + header_gap
            + balance_value.get_height()
            + section_gap
            + 1
            + section_gap
            + stat_rows_height
            + row_gap * (len(stat_rows) - 1)
        )

        panel_rect = pygame.Rect(panel_margin, panel_margin, panel_width, panel_height)
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(
            panel_surface,
            self.HUD_BG_COLOR,
            panel_surface.get_rect(),
            border_radius=12,
        )
        pygame.draw.rect(
            panel_surface,
            self.HUD_BORDER_COLOR,
            panel_surface.get_rect(),
            width=1,
            border_radius=12,
        )
        pygame.draw.rect(
            panel_surface,
            (*capital_color, 255),
            pygame.Rect(0, 0, panel_rect.width, 5),
            border_top_left_radius=12,
            border_top_right_radius=12,
        )

        y_offset = panel_padding
        panel_surface.blit(header_label, (panel_padding, y_offset))
        y_offset += header_label.get_height() + header_gap
        panel_surface.blit(balance_value, (panel_padding, y_offset))
        y_offset += balance_value.get_height() + section_gap

        divider_y = y_offset
        pygame.draw.line(
            panel_surface,
            self.HUD_DIVIDER_COLOR,
            (panel_padding, divider_y),
            (panel_rect.width - panel_padding, divider_y),
            1,
        )
        y_offset += section_gap

        for label_surf, value_surf in stat_rows:
            row_height = max(label_surf.get_height(), value_surf.get_height())
            label_y = y_offset + (row_height - label_surf.get_height()) // 2
            value_y = y_offset + (row_height - value_surf.get_height()) // 2
            value_x = panel_rect.width - panel_padding - value_surf.get_width()
            panel_surface.blit(label_surf, (panel_padding, label_y))
            panel_surface.blit(value_surf, (value_x, value_y))
            y_offset += row_height + row_gap

        self._screen.blit(panel_surface, panel_rect.topleft)

    @staticmethod
    def _format_mode_label(mode: GameMode) -> str:
        mode_labels = {
            GameMode.NORMAL: "Navigation",
            GameMode.ROAD_BUILD: "Road Build",
            GameMode.TERRAFORM: "Terraform",
            GameMode.DEMOLISH: "Demolish",
            GameMode.SELECT: "Select",
            GameMode.STOP_PLACE: "Place Stop",
            GameMode.ROUTE_BUILD: "Build Route",
        }
        return mode_labels.get(mode, mode.name.replace("_", " ").title())
    
    @staticmethod
    def _toolbar_layout(screen_w: int, num_buttons: int, padding: int = 5,
                        preferred_w: int = 100, min_w: int = 55,
                        left_reserved: int = 235) -> tuple[int, int]:
        """Return (start_x, button_width) so the toolbar centers in the space
        right of the reserved left zone and never overflows the screen."""
        available = max(1, screen_w - left_reserved - padding)
        button_w = preferred_w
        total = num_buttons * (button_w + padding) - padding
        if total > available:
            button_w = max(min_w, (available - (num_buttons - 1) * padding) // num_buttons)
            total = num_buttons * (button_w + padding) - padding
        start_x = left_reserved + max(0, (available - total) // 2)
        return start_x, button_w

    def _create_toolbar(self) -> None:
        button_h = 40
        padding = 5
        modes = [GameMode.NORMAL, GameMode.ROAD_BUILD, GameMode.TERRAFORM, GameMode.DEMOLISH, GameMode.SELECT, GameMode.STOP_PLACE, GameMode.ROUTE_BUILD]
        screen_w, screen_h = self._screen.get_size()
        start_x, button_w = self._toolbar_layout(screen_w, len(modes), padding=padding)
        y = screen_h - self.BOTTOM_PANEL_HEIGHT + (self.BOTTOM_PANEL_HEIGHT - button_h) // 2

        for i, mode in enumerate(modes):
            rect = pygame.Rect(start_x + i * (button_w + padding), y, button_w, button_h)
            btn = pygame_gui.elements.UIButton(
                relative_rect=rect,
                text=mode.name,
                manager=self._ui_manager
            )
            self._toolbar_buttons[mode] = btn
        self._toolbar_buttons[GameMode.NORMAL].select()

    def _create_speed_controls(self) -> None:
        button_w = 50
        button_h = 40
        padding = 5
        times = [SpeedType.PAUSE, SpeedType.NORMAL, SpeedType.FAST, SpeedType.VERY_FAST]
        y = self._screen.get_size()[1] - self.BOTTOM_PANEL_HEIGHT + (self.BOTTOM_PANEL_HEIGHT - button_h) // 2
        for i, speed in enumerate(times):
            rect = pygame.Rect(
                padding + i * (button_w + padding),
                y,
                button_w,
                button_h
            )
            btn = pygame_gui.elements.UIButton(
                relative_rect=rect,
                text=speed.label,
                manager=self._ui_manager
            )
            self._speed_buttons[speed] = btn
        self._speed_buttons[SpeedType.NORMAL].select()
    
    def _draw_bottom_panel_bg(self) -> None:
        screen_w, screen_h = self._screen.get_size()
        panel_rect = pygame.Rect(0, screen_h - self.BOTTOM_PANEL_HEIGHT, screen_w, self.BOTTOM_PANEL_HEIGHT)

        s = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        s.fill((40, 40, 50, 220))  # semi-transparent dark panel
        self._screen.blit(s, panel_rect.topleft)
