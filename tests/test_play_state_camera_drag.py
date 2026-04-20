from __future__ import annotations

from types import SimpleNamespace

import pygame
import pytest

from src.states import play_state as play_state_module
from src.ui.camera import Camera
from src.ui.game_mode import GameMode
from src.ui.map_renderer import MapRenderer


class DummyUIManager:
    def __init__(self) -> None:
        self.hovering = False

    def get_hovering_any_element(self) -> bool:
        return self.hovering


class DummyButton:
    def __init__(self, relative_rect, text, manager, object_id=None) -> None:
        self.relative_rect = relative_rect
        self.text = text
        self.manager = manager
        self.object_id = object_id
        self.killed = False

    def kill(self) -> None:
        self.killed = True


class DummyPanel:
    def __init__(self, *args, **kwargs) -> None:
        self.visible = False
        self.route_picker_open = False

    def toggle(self) -> None:
        self.visible = not self.visible

    def on_resize(self, *args, **kwargs) -> None:
        pass

    def rebuild(self, *args, **kwargs) -> None:
        pass

    def hide(self) -> None:
        self.visible = False

    def update(self, *args, **kwargs) -> None:
        pass

    def _close_route_picker(self) -> None:
        self.route_picker_open = False


class DummyTooltip:
    def __init__(self, *args, **kwargs) -> None:
        pass

    def render(self, *args, **kwargs) -> None:
        pass


class DummyScreen:
    def __init__(self, size: tuple[int, int]) -> None:
        self._size = size

    def get_size(self) -> tuple[int, int]:
        return self._size


class DummyMinimap:
    def __init__(self, rect: pygame.Rect) -> None:
        self._rect = rect

    def contains_point(
        self,
        screen_x: int,
        screen_y: int,
        screen_size: tuple[int, int],
    ) -> bool:
        return self._rect.collidepoint(screen_x, screen_y)


class DummyWindow:
    def __init__(
        self,
        mode: GameMode,
        screen_size: tuple[int, int] = (200, 200),
        map_size: tuple[int, int] = (100, 100),
    ) -> None:
        self._screen = DummyScreen(screen_size)
        self._ui_manager = DummyUIManager()
        self._camera = Camera(
            map_width_px=map_size[0] * MapRenderer.TILE_SIZE,
            map_height_px=map_size[1] * MapRenderer.TILE_SIZE,
            screen_width=screen_size[0],
            screen_height=screen_size[1],
        )
        self._minimap = DummyMinimap(pygame.Rect(screen_size[0] - 50, 10, 40, 40))
        self._bottom_panel_height = 50
        self._mode = mode
        self.feedback_messages: list[tuple[str, float]] = []
        self.resize_callbacks: list = []
        self._map_size = map_size

    @property
    def mode(self) -> GameMode:
        return self._mode

    def handle_event(self, event) -> None:
        pass

    def handle_minimap_click(self, pos: tuple[int, int]) -> bool:
        return self._minimap.contains_point(*pos, self._screen.get_size())

    def screen_to_tile(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        mx, my = pos
        if self._minimap.contains_point(mx, my, self._screen.get_size()):
            return None

        cam_x, cam_y = self._camera.get_offset()
        tx = int((mx + cam_x) // MapRenderer.TILE_SIZE)
        ty = int((my + cam_y) // MapRenderer.TILE_SIZE)

        if 0 <= tx < self._map_size[0] and 0 <= ty < self._map_size[1]:
            return (tx, ty)
        return None

    def add_resize_callback(self, cb) -> None:
        self.resize_callbacks.append(cb)

    def show_feedback_label(self, text: str, duration: float = 2.0) -> None:
        self.feedback_messages.append((text, duration))


class DummyGame:
    def __init__(self, window: DummyWindow) -> None:
        self._window = window
        self._game_state = SimpleNamespace(owned_vehicles=[], routes=[])
        self._map = SimpleNamespace(width=100, height=100)
        self._terrain = SimpleNamespace()
        self.state_changes: list[object] = []

    def change_state(self, new_state) -> None:
        self.state_changes.append(new_state)


def _patch_play_state_ui(monkeypatch) -> None:
    monkeypatch.setattr(play_state_module.pygame_gui.elements, "UIButton", DummyButton)
    monkeypatch.setattr(play_state_module, "VehicleShopPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "FleetPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "RoutePanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "InspectPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "FinancesPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "HoverTooltip", DummyTooltip)


def _make_play_state(monkeypatch, mode: GameMode = GameMode.NORMAL):
    _patch_play_state_ui(monkeypatch)
    window = DummyWindow(mode=mode)
    game = DummyGame(window)
    state = play_state_module.PlayState(game, screen_size=window._screen.get_size())
    return state, window


def test_right_drag_moves_camera_with_grab_direction(monkeypatch):
    state, window = _make_play_state(monkeypatch)
    window._camera.move(200, 150)

    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": 3, "pos": (100, 100)},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            {"pos": (130, 80)},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONUP,
            {"button": 3, "pos": (130, 80)},
        )
    )

    assert window._camera._x == 170.0
    assert window._camera._y == 170.0
    assert state._camera_drag_button is None


def test_middle_drag_camera_clamps_at_map_edges(monkeypatch):
    state, window = _make_play_state(monkeypatch)
    window._camera._x = 5.0
    window._camera._y = 7.0

    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": 2, "pos": (60, 60)},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            {"pos": (110, 110)},
        )
    )

    assert window._camera._x == 0.0
    assert window._camera._y == 0.0


def test_right_click_route_confirm_still_works_without_drag(monkeypatch):
    state, _window = _make_play_state(monkeypatch, mode=GameMode.ROUTE_BUILD)
    confirm_calls: list[str] = []
    state._route_build_confirm = lambda: confirm_calls.append("confirm")

    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": 3, "pos": (80, 80)},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONUP,
            {"button": 3, "pos": (80, 80)},
        )
    )

    assert confirm_calls == ["confirm"]


def test_right_drag_does_not_confirm_route_when_mouse_moved(monkeypatch):
    state, _window = _make_play_state(monkeypatch, mode=GameMode.ROUTE_BUILD)
    confirm_calls: list[str] = []
    state._route_build_confirm = lambda: confirm_calls.append("confirm")

    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": 3, "pos": (80, 80)},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            {"pos": (60, 60)},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            {"pos": (80, 80)},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONUP,
            {"button": 3, "pos": (80, 80)},
        )
    )

    assert confirm_calls == []


@pytest.mark.parametrize(
    ("start_pos", "hovering_ui"),
    [
        ((170, 20), False),
        ((60, 170), False),
        ((80, 80), True),
    ],
)
def test_camera_drag_ignores_minimap_toolbar_and_hovered_ui(
    monkeypatch,
    start_pos: tuple[int, int],
    hovering_ui: bool,
):
    state, window = _make_play_state(monkeypatch)
    window._camera.move(120, 130)
    window._ui_manager.hovering = hovering_ui

    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"button": 3, "pos": start_pos},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEMOTION,
            {"pos": (40, 40)},
        )
    )
    state.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONUP,
            {"button": 3, "pos": (40, 40)},
        )
    )

    assert window._camera._x == 120.0
    assert window._camera._y == 130.0
    assert state._camera_drag_button is None
