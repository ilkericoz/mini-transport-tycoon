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
from src.core.SpeedType import SpeedType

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
    HUD_COLOR = (220, 220, 220)
    HUD_BG_COLOR = (30, 30, 40, 180)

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

        self._font = pygame.font.SysFont("consolas", self.FONT_SIZE)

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
    #     for event in pygame.event.get():
    #         if event.type == pygame.QUIT:
    #             self._running = False
    #         elif event.type == pygame.KEYDOWN:
    #             if event.key == pygame.K_ESCAPE:
    #                 self._running = False
    #         elif event.type == pygame.MOUSEMOTION:
    #             mx, my = event.pos
    #             self._hover_tile = self._renderer.screen_to_tile(
    #                 mx, my, self._camera
    #             )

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
        self._ui_manager.clear_and_reset()

        for btn in self._toolbar_buttons.values():
            btn.kill()
        self._toolbar_buttons.clear()
        self._create_toolbar()
        for btn in self._speed_buttons.values():
            btn.kill()
        self._speed_buttons.clear()
        self._create_speed_controls()

    def _sync_screen_size(self) -> None:
        """Ensure camera matches the actual display surface size.

        Catches resize changes that bypass VIDEORESIZE (e.g. maximize on
        some platforms, DPI scaling mismatches on WSL/Windows).
        """
        actual = self._screen.get_size()
        if actual != (self._camera._screen_width, self._camera._screen_height):
            self._apply_resize(*actual)

    def render(self) -> None:
        """Draw everything to the screen."""
        self._sync_screen_size()
        self._screen.fill(self.BG_COLOR)

        # Map tiles
        self._renderer.render(self._screen, self._camera, self._mode)
        self._renderer.render_vehicles(
            self._screen, self._camera, self._game_state.owned_vehicles,
        )
        self._minimap.render(self._screen)

        # HUD overlay
        self._draw_hud()

        self._draw_bottom_panel_bg()
        self._ui_manager.draw_ui(self._screen)

        # pygame.display.flip()
        # self._clock.tick(self.FPS)
    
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
        """Draw a small info overlay in the top-left corner."""
        lines: list[str] = []

        # Camera position
        cx, cy = self._camera.get_offset()
        lines.append(f"Camera: ({cx:.0f}, {cy:.0f})")

        # Hovered tile info
        if self._hover_tile:
            tx, ty = self._hover_tile
            tile = self._map.get_tile(tx, ty)
            if tile is not None:
                can_build = self._terrain.can_build(tile)
                build_str = "Y" if can_build else "N"
                lines.append(f"Tile: ({tx}, {ty})  Height: {tile.height:.0f}  Build: {build_str}")
            else:
                lines.append(f"Tile: ({tx}, {ty})  [out of bounds]")

        lines.append(f"Map: {self._map.width}×{self._map.height}")
        lines.append("WASD/Arrows to pan | ESC to quit")
        capital = self._game_state.player_capital
        lines.append(f"Capital: ${capital:,.0f}")  # formatted with commas

        # Render text lines with a semi-transparent background
        y_offset = 8
        padding = 4
        for line in lines:
            text_surf = self._font.render(line, True, self.HUD_COLOR)
            bg_color = self.HUD_BG_COLOR
            if line.startswith("Capital:"):
                capital = self._game_state.player_capital
                if capital <= 0:
                    bg_color = (200, 0, 0, 180)         # semi-red background
                elif capital < 1000:
                    bg_color = (150, 0, 0, 170)         # darker semi-red background
            # Background rect
            bg_rect = pygame.Rect(
                8 - padding,
                y_offset - padding // 2,
                text_surf.get_width() + padding * 2,
                text_surf.get_height() + padding,
            )
            bg_surface = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
            bg_surface.fill(bg_color)
            self._screen.blit(bg_surface, bg_rect.topleft)
            self._screen.blit(text_surf, (8, y_offset))
            y_offset += text_surf.get_height() + 4
    
    def _create_toolbar(self) -> None:
        button_w = 100
        button_h = 40
        padding = 5
        modes = [GameMode.NORMAL, GameMode.ROAD_BUILD, GameMode.TERRAFORM, GameMode.DEMOLISH, GameMode.SELECT, GameMode.STOP_PLACE, GameMode.ROUTE_BUILD]
        screen_w, screen_h = self._screen.get_size()
        # num_buttons = len(modes)
        # total_width = num_buttons * button_w + (num_buttons - 1) * padding  # total width of toolbar
        start_x = screen_w//2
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
