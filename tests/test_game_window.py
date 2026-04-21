from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.core.speed_type import SpeedType
from src.ui.game_mode import GameMode
from src.ui.game_window import GameWindow


class DummyScreen:
    def __init__(self, size: tuple[int, int]) -> None:
        self._size = size

    def get_size(self) -> tuple[int, int]:
        return self._size


class DummyMinimap:
    def __init__(self) -> None:
        self.bottom_padding = 0

    def set_bottom_padding(self, bottom_padding: int) -> None:
        self.bottom_padding = bottom_padding


class DummyButton:
    def __init__(self, relative_rect, text, manager, object_id=None) -> None:
        self.relative_rect = relative_rect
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


def _make_window(size: tuple[int, int] = (1024, 768)):
    window = object.__new__(GameWindow)
    window._screen = DummyScreen(size)
    window._ui_manager = object()
    window._mode = GameMode.SELECT
    window._speed = SpeedType.FAST
    window._toolbar_buttons = {}
    window._speed_buttons = {}
    window._minimap = DummyMinimap()
    window._bottom_panel_height = GameWindow.BOTTOM_PANEL_HEIGHT
    return window


@pytest.mark.parametrize(
    ("mode", "expected_label"),
    [
        (GameMode.NORMAL, "Select"),
        (GameMode.ROAD_BUILD, "Roads"),
        (GameMode.TERRAFORM, "Terraform"),
        (GameMode.DEMOLISH, "Demolish"),
        (GameMode.SELECT, "Inspect"),
        (GameMode.STOP_PLACE, "Stops"),
        (GameMode.ROUTE_BUILD, "Routes"),
    ],
)
def test_game_mode_labels_are_player_facing(mode: GameMode, expected_label: str):
    assert mode.label == expected_label


def test_bottom_controls_layout_keeps_single_row_toolbar_at_default_width():
    window = _make_window((1024, 768))

    layout = GameWindow._build_bottom_controls_layout(window)

    toolbar_rows = {rect.y for rect in layout.toolbar_rects.values()}
    toolbar_left = min(rect.left for rect in layout.toolbar_rects.values())
    speed_right = max(rect.right for rect in layout.speed_rects.values())

    assert len(toolbar_rows) == 1
    assert toolbar_left > speed_right
    assert layout.panel_height >= GameWindow.BOTTOM_PANEL_HEIGHT


@pytest.mark.parametrize("width", [320, 480, 640])
def test_bottom_controls_layout_stays_on_screen_when_resized(width: int):
    window = _make_window((width, 768))

    layout = GameWindow._build_bottom_controls_layout(window)
    rects = list(layout.toolbar_rects.values()) + list(layout.speed_rects.values())

    assert all(rect.left >= 0 for rect in rects)
    assert all(rect.right <= width for rect in rects)
    assert layout.panel_height >= GameWindow.BOTTOM_PANEL_HEIGHT


def test_bottom_controls_layout_wraps_toolbar_on_small_width():
    window = _make_window((320, 768))

    layout = GameWindow._build_bottom_controls_layout(window)

    toolbar_rows = {rect.y for rect in layout.toolbar_rects.values()}

    assert len(toolbar_rows) > 1
    assert layout.panel_height > GameWindow.BOTTOM_PANEL_HEIGHT


def test_create_toolbar_uses_labels_and_marks_active_mode(monkeypatch):
    monkeypatch.setattr(
        "src.ui.game_window.pygame_gui.elements.UIButton",
        DummyButton,
    )
    window = _make_window((1024, 768))

    GameWindow._create_toolbar(window)

    assert [button.text for button in window._toolbar_buttons.values()] == [
        mode.label for mode in window._toolbar_buttons
    ]
    assert all(
        button.object_id == "#toolbar_button"
        for button in window._toolbar_buttons.values()
    )
    assert window._toolbar_buttons[GameMode.SELECT].selected is True
    assert all(
        button.selected is False
        for mode, button in window._toolbar_buttons.items()
        if mode != GameMode.SELECT
    )
    assert window._minimap.bottom_padding == window._bottom_panel_height


def test_hud_rows_show_player_facing_summary_stats():
    window = _make_window((1024, 768))
    window._game_state = SimpleNamespace(
        owned_vehicles=[object(), object(), object()],
        active_route_count=2,
    )

    assert GameWindow._hud_rows(window) == [
        ("Mode", "Inspect"),
        ("Vehicles", "3"),
        ("Active routes", "2"),
    ]


@pytest.mark.parametrize(
    ("capital", "expected_color"),
    [
        (5_000, GameWindow.HUD_COLOR),
        (999, GameWindow.HUD_LOW_FUNDS_COLOR),
        (499, GameWindow.HUD_CRITICAL_FUNDS_COLOR),
    ],
)
def test_hud_balance_color_uses_requested_thresholds(capital, expected_color):
    window = _make_window((1024, 768))

    assert GameWindow._hud_balance_color(window, capital) == expected_color
