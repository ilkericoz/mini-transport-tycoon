"""Additional view/controller coverage for `src.ui.game_window`."""

from __future__ import annotations

from types import SimpleNamespace

import pygame

from src.core.speed_type import SpeedType
from src.states import play_state as play_state_module
from src.ui import game_window as game_window_module
from src.ui.game_mode import GameMode
from src.ui.game_window import GameWindow


class DummyDisplaySurface:
    def __init__(self, size: tuple[int, int], flags: int = 0) -> None:
        self._surface = pygame.Surface(size, pygame.SRCALPHA)
        self._flags = flags

    def get_size(self) -> tuple[int, int]:
        return self._surface.get_size()

    def get_flags(self) -> int:
        return self._flags

    def fill(self, color) -> None:
        self._surface.fill(color)

    def blit(self, source, dest) -> None:
        self._surface.blit(source, dest)

    def get_at(self, pos: tuple[int, int]):
        return self._surface.get_at(pos)

    def get_bounding_rect(self):
        return self._surface.get_bounding_rect()


class DummyUIManager:
    def __init__(self, size: tuple[int, int], theme=None) -> None:
        self.window_resolution = size
        self.theme = theme
        self.processed_events: list[object] = []
        self.updated: list[float] = []
        self.draw_calls = 0

    def process_events(self, event) -> None:
        self.processed_events.append(event)

    def update(self, dt: float) -> None:
        self.updated.append(dt)

    def draw_ui(self, screen) -> None:
        self.draw_calls += 1

    def set_window_resolution(self, size: tuple[int, int]) -> None:
        self.window_resolution = size


class DummyButton:
    def __init__(self, relative_rect, text, manager, object_id=None) -> None:
        self.relative_rect = pygame.Rect(relative_rect)
        self.text = text
        self.manager = manager
        self.object_id = object_id
        self.selected = False
        self.killed = False

    def select(self) -> None:
        self.selected = True

    def unselect(self) -> None:
        self.selected = False

    def kill(self) -> None:
        self.killed = True


class DummyLabel:
    def __init__(self, relative_rect, text, manager, container=None) -> None:
        self.rect = pygame.Rect(relative_rect)
        self.text = text
        self.manager = manager
        self.container = container
        self.killed = False

    def kill(self) -> None:
        self.killed = True

    def set_dimensions(self, size: tuple[int, int]) -> None:
        self.rect.size = size

    def set_relative_position(self, pos: tuple[int, int]) -> None:
        self.rect.topleft = pos


class DummySpriteManager:
    def __init__(self) -> None:
        self.load_calls: list[tuple[str, str, int, int]] = []

    def load_sheet(self, entity_name: str, filepath: str, frame_width: int, frame_height: int) -> None:
        self.load_calls.append((entity_name, filepath, frame_width, frame_height))


class DummyRenderer:
    TILE_SIZE = 32

    def __init__(self, game_map, sprite_manager, terrain=None, game_state=None) -> None:
        self.game_map = game_map
        self.sprite_manager = sprite_manager
        self.terrain = terrain
        self.game_state = game_state
        self.render_calls: list[tuple] = []
        self.stop_cargo_calls: list[tuple] = []
        self.vehicle_calls: list[tuple] = []

    def render(self, surface, camera, mode) -> None:
        self.render_calls.append((surface, camera, mode))

    def render_stop_cargo(self, surface, camera, stops) -> None:
        self.stop_cargo_calls.append((surface, camera, list(stops)))

    def render_vehicles(self, surface, camera, vehicles) -> None:
        self.vehicle_calls.append((surface, camera, list(vehicles)))

    def screen_to_tile(self, mx: int, my: int, camera) -> tuple[int, int]:
        return (mx // 32, my // 32)


class DummyCamera:
    DEFAULT_SPEED = 8

    def __init__(self, map_width_px: int, map_height_px: int, screen_width: int, screen_height: int) -> None:
        self.map_width_px = map_width_px
        self.map_height_px = map_height_px
        self._screen_width = screen_width
        self._screen_height = screen_height
        self.speed = self.DEFAULT_SPEED
        self.moves: list[tuple[int, int]] = []
        self.update_calls: list[tuple[int, int]] = []
        self._offset = (0.0, 0.0)

    def move(self, dx: int, dy: int) -> None:
        self.moves.append((dx, dy))
        self._offset = (self._offset[0] + dx, self._offset[1] + dy)

    def update_screen_size(self, width: int, height: int) -> None:
        self._screen_width = width
        self._screen_height = height
        self.update_calls.append((width, height))

    def get_offset(self) -> tuple[float, float]:
        return self._offset

    def get_visible_tile_range(self, tile_size: int) -> tuple[int, int, int, int]:
        return (0, 0, 3, 3)


class DummyMinimap:
    def __init__(self, game_map, camera, bottom_padding: int = 0) -> None:
        self.game_map = game_map
        self.camera = camera
        self.bottom_padding = bottom_padding
        self.render_calls = 0
        self.contains_result = False
        self.handle_result = False

    def set_bottom_padding(self, bottom_padding: int) -> None:
        self.bottom_padding = bottom_padding

    def render(self, surface) -> None:
        self.render_calls += 1

    def contains_point(self, x: int, y: int, screen_size: tuple[int, int]) -> bool:
        return self.contains_result

    def handle_click(self, x: int, y: int) -> bool:
        return self.handle_result


def _patch_game_window(monkeypatch, *, existing_surface=None, existing_flags: int = 0):
    monkeypatch.setattr(game_window_module, "SpriteManager", DummySpriteManager)
    monkeypatch.setattr(game_window_module, "MapRenderer", DummyRenderer)
    monkeypatch.setattr(game_window_module, "Camera", DummyCamera)
    monkeypatch.setattr(game_window_module, "Minimap", DummyMinimap)
    monkeypatch.setattr(game_window_module.pygame_gui, "UIManager", DummyUIManager)
    monkeypatch.setattr(game_window_module.pygame_gui.elements, "UIButton", DummyButton)
    monkeypatch.setattr(game_window_module.pygame_gui.elements, "UILabel", DummyLabel)
    monkeypatch.setattr("src.ui.game_window.pygame.init", lambda: None)
    monkeypatch.setattr("src.ui.game_window.pygame.display.set_caption", lambda title: None)
    monkeypatch.setattr(
        "src.ui.game_window.pygame.display.set_mode",
        lambda size, flags=0: DummyDisplaySurface(size, flags),
    )
    if existing_surface is None:
        monkeypatch.setattr("src.ui.game_window.pygame.display.get_surface", lambda: None)
    else:
        existing_surface._flags = existing_flags
        monkeypatch.setattr("src.ui.game_window.pygame.display.get_surface", lambda: existing_surface)
    monkeypatch.setattr(
        "src.ui.game_window.pygame.display.Info",
        lambda: SimpleNamespace(current_w=1280, current_h=720),
    )


def _make_window(monkeypatch, *, existing_surface=None, existing_flags: int = 0) -> GameWindow:
    _patch_game_window(
        monkeypatch,
        existing_surface=existing_surface,
        existing_flags=existing_flags,
    )
    game_map = SimpleNamespace(width=20, height=12)
    return GameWindow(game_map, terrain=object(), game_state=SimpleNamespace())


def test_game_window_init_uses_default_or_existing_display_size_and_builds_controls(monkeypatch):
    window = _make_window(monkeypatch)
    assert window._screen.get_size() == (GameWindow.SCREEN_WIDTH, GameWindow.SCREEN_HEIGHT)
    assert len(window._sprite_manager.load_calls) == 10
    assert len(window._toolbar_buttons) == 7
    assert len(window._speed_buttons) == 4
    assert window._toolbar_buttons[GameMode.NORMAL].selected is True
    assert window._speed_buttons[SpeedType.NORMAL].selected is True

    existing = DummyDisplaySurface((800, 600))
    fullscreen_window = _make_window(
        monkeypatch,
        existing_surface=existing,
        existing_flags=pygame.FULLSCREEN,
    )
    assert fullscreen_window._screen.get_size() == (800, 600)
    assert fullscreen_window._is_fullscreen is True
    assert fullscreen_window._minimap.bottom_padding == fullscreen_window._bottom_panel_height


def test_game_window_handle_event_dispatches_quit_resize_toggle_hover_and_button_actions(monkeypatch):
    window = _make_window(monkeypatch)
    resize_calls: list[tuple[int, int]] = []
    mode_calls: list[GameMode] = []
    speed_calls: list[SpeedType] = []
    toggles: list[str] = []

    monkeypatch.setattr(window, "_apply_resize", lambda w, h: resize_calls.append((w, h)))
    monkeypatch.setattr(window, "_toggle_fullscreen", lambda: toggles.append("toggle"))
    monkeypatch.setattr(window, "set_mode", lambda mode: mode_calls.append(mode))
    monkeypatch.setattr(window, "set_speed", lambda speed: speed_calls.append(speed))
    monkeypatch.setattr(window, "screen_to_tile", lambda pos: (3, 4))

    toolbar_button = next(iter(window._toolbar_buttons.values()))
    speed_button = next(iter(window._speed_buttons.values()))

    window.handle_event(pygame.event.Event(pygame.QUIT))
    window.handle_event(pygame.event.Event(pygame.VIDEORESIZE, {"w": 900, "h": 700}))
    window.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_F11}))
    window.handle_event(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (96, 128)}))
    window.handle_event(
        pygame.event.Event(
            game_window_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": toolbar_button},
        )
    )
    window.handle_event(
        pygame.event.Event(
            game_window_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": speed_button},
        )
    )

    assert window.running is False
    assert resize_calls == [(900, 700)]
    assert toggles == ["toggle"]
    assert window._hover_tile == (3, 4)
    assert mode_calls == [next(iter(window._toolbar_buttons.keys()))]
    assert speed_calls == [next(iter(window._speed_buttons.keys()))]
    assert len(window._ui_manager.processed_events) == 6


def test_game_window_handle_input_moves_camera_for_pressed_keys(monkeypatch):
    window = _make_window(monkeypatch)

    class KeyState:
        def __getitem__(self, key: int) -> bool:
            return key in {pygame.K_LEFT, pygame.K_w}

    monkeypatch.setattr("src.ui.game_window.pygame.key.get_pressed", lambda: KeyState())
    window.handle_input()

    assert window._camera.moves == [(-window._camera.speed, 0), (0, -window._camera.speed)]


def test_game_window_toggle_fullscreen_apply_resize_and_sync_screen_size(monkeypatch):
    window = _make_window(monkeypatch)
    resize_calls: list[tuple[int, int]] = []
    monkeypatch.setattr(window, "_apply_resize", lambda w, h: resize_calls.append((w, h)))

    window._screen = DummyDisplaySurface((800, 600))
    window._is_fullscreen = False
    window._toggle_fullscreen()
    assert window._windowed_size == (800, 600)
    assert window._is_fullscreen is True
    assert resize_calls[-1] == (1280, 720)

    window._is_fullscreen = True
    window._windowed_size = (640, 480)
    window._toggle_fullscreen()
    assert window._is_fullscreen is False
    assert resize_calls[-1] == (640, 480)

    sync_calls: list[tuple[int, int]] = []
    monkeypatch.setattr(window, "_apply_resize", lambda w, h: sync_calls.append((w, h)))
    window._screen = DummyDisplaySurface((700, 500))
    window._camera._screen_width = 10
    window._camera._screen_height = 10
    window._sync_screen_size()
    assert sync_calls == [(700, 500)]


def test_game_window_apply_resize_rebuilds_controls_and_notifies_callbacks(monkeypatch):
    window = _make_window(monkeypatch)
    old_toolbar = list(window._toolbar_buttons.values())
    old_speed = list(window._speed_buttons.values())
    resized: list[tuple[int, int]] = []
    window.add_resize_callback(lambda w, h: resized.append((w, h)))
    window.add_resize_callback(lambda w, h: resized.append((w + 1, h + 1)))
    removable = lambda w, h: None
    window.add_resize_callback(removable)
    window.remove_resize_callback(removable)

    window._apply_resize(640, 480)

    assert window._screen.get_size() == (640, 480)
    assert window._camera.update_calls[-1] == (640, 480)
    assert window._ui_manager.window_resolution == (640, 480)
    assert all(button.killed for button in old_toolbar + old_speed)
    assert resized == [(640, 480), (641, 481)]
    assert len(window._toolbar_buttons) == 7
    assert len(window._speed_buttons) == 4


def test_game_window_render_paths_and_minimap_proxies(monkeypatch):
    window = _make_window(monkeypatch)
    window._game_state = SimpleNamespace(
        stops=[object()],
        owned_vehicles=[object()],
        player_capital=1_500,
        active_route_count=2,
        formatted_game_time="Day 3",
    )

    window.render_world()
    assert len(window._renderer.render_calls) == 1
    assert len(window._renderer.stop_cargo_calls) == 1
    assert len(window._renderer.vehicle_calls) == 1
    assert window._minimap.render_calls == 1
    assert window._screen.get_bounding_rect().width > 0

    window.render_ui()
    assert window._ui_manager.draw_calls == 1

    window.render()
    assert len(window._renderer.render_calls) == 2
    assert window._ui_manager.draw_calls == 2

    window.render_minimap_overlay()
    assert window._minimap.render_calls == 3

    window._minimap.contains_result = True
    assert window.screen_to_tile((10, 10)) is None
    window._minimap.contains_result = False
    assert window.screen_to_tile((64, 96)) == (2, 3)

    window._minimap.handle_result = True
    assert window.handle_minimap_click((5, 5)) is True


def test_game_window_set_speed_set_mode_feedback_and_update_paths(monkeypatch):
    window = _make_window(monkeypatch)

    class DummyState:
        def __init__(self) -> None:
            self.pause_calls = 0
            self.run_calls = 0
            self.speed_calls: list[SpeedType] = []
            self._growth_batches = [
                [SimpleNamespace(name="Hilltown", population=123)],
                [],
                [],
            ]

        def pause(self) -> None:
            self.pause_calls += 1

        def run(self) -> None:
            self.run_calls += 1

        def set_speed(self, speed: SpeedType) -> None:
            self.speed_calls.append(speed)

        def consume_city_growth(self):
            return self._growth_batches.pop(0)

    state = DummyState()
    window._game_state = state

    window.set_speed(SpeedType.PAUSE)
    assert state.pause_calls == 1
    assert window._speed_buttons[SpeedType.PAUSE].selected is True

    window.set_speed(SpeedType.FAST)
    assert state.run_calls == 1
    assert state.speed_calls == [SpeedType.FAST]
    assert window._speed_buttons[SpeedType.FAST].selected is True

    window.set_mode(GameMode.SELECT)
    assert window._toolbar_buttons[GameMode.SELECT].selected is True
    assert window._toolbar_buttons[GameMode.NORMAL].selected is False

    window.show_feedback_label("Hello", duration=1.5)
    first_label = window._feedback_label
    window.show_feedback_label("World", duration=2.0)
    assert first_label.killed is True
    assert window._feedback_label_text == "World"
    assert window._feedback_timer == 2.0

    window._feedback_label.rect.size = (10, 10)
    expected_rect = window._feedback_label_rect("World")
    window._recenter_feedback_label()
    assert window._feedback_label.rect.topleft == expected_rect.topleft
    assert window._feedback_label.rect.size == expected_rect.size

    growth_messages: list[tuple[str, float]] = []
    original_show = window.show_feedback_label
    monkeypatch.setattr(
        window,
        "show_feedback_label",
        lambda text, duration=2.0: growth_messages.append((text, duration)),
    )
    window._feedback_label = None
    window.update(0.25)
    assert growth_messages == [("Hilltown grew! Pop: 123", 2.0)]

    monkeypatch.setattr(window, "show_feedback_label", original_show)
    window._feedback_label = DummyLabel(pygame.Rect(0, 0, 30, 20), "Temp", window._ui_manager)
    window._feedback_label_text = "Temp"
    window._feedback_timer = 0.1
    window.update(0.2)
    assert window._feedback_label is None

    recentered: list[str] = []
    monkeypatch.setattr(window, "_recenter_feedback_label", lambda: recentered.append("recenter"))
    window._feedback_label = DummyLabel(pygame.Rect(0, 0, 30, 20), "Temp", window._ui_manager)
    window._feedback_label_text = "Temp"
    window._feedback_timer = 1.0
    window.update(0.2)
    assert recentered == ["recenter"]


def test_game_window_feedback_label_rect_and_bottom_panel_background_draw():
    window = object.__new__(GameWindow)
    window._screen = DummyDisplaySurface((320, 200))
    window._bottom_panel_height = 50

    rect = GameWindow._feedback_label_rect(window, "A fairly long message")
    assert rect.width <= 280
    assert rect.height > 0

    GameWindow._draw_bottom_panel_bg(window)
    assert window._screen.get_bounding_rect().width > 0
