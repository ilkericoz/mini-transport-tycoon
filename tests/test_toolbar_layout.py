"""Tests for responsive bottom-toolbar layout behavior."""

from __future__ import annotations

from src.ui.game_window import GameWindow


class DummyScreen:
    def __init__(self, size: tuple[int, int]) -> None:
        self._size = size

    def get_size(self) -> tuple[int, int]:
        return self._size


class TestToolbarLayout:
    def _layout(self, screen_w: int):
        window = object.__new__(GameWindow)
        window._screen = DummyScreen((screen_w, 768))
        return GameWindow._build_bottom_controls_layout(window)

    def test_all_buttons_fit_at_default_width(self):
        layout = self._layout(1024)
        rects = list(layout.toolbar_rects.values()) + list(layout.speed_rects.values())

        assert all(rect.left >= 0 for rect in rects)
        assert all(rect.right <= 1024 for rect in rects)

    def test_all_buttons_fit_when_maximized(self):
        layout = self._layout(1920)
        rects = list(layout.toolbar_rects.values()) + list(layout.speed_rects.values())

        assert all(rect.left >= 0 for rect in rects)
        assert all(rect.right <= 1920 for rect in rects)

    def test_toolbar_wraps_when_window_narrow(self):
        wide_layout = self._layout(1600)
        narrow_layout = self._layout(320)

        wide_rows = {rect.y for rect in wide_layout.toolbar_rects.values()}
        narrow_rows = {rect.y for rect in narrow_layout.toolbar_rects.values()}

        assert len(wide_rows) == 1
        assert len(narrow_rows) > 1

    def test_bottom_panel_grows_when_layout_stacks(self):
        wide_layout = self._layout(1600)
        stacked_layout = self._layout(640)

        assert stacked_layout.panel_height > wide_layout.panel_height
        assert stacked_layout.panel_height > GameWindow.BOTTOM_PANEL_HEIGHT

    def test_toolbar_clears_speed_controls_at_wide_width(self):
        layout = self._layout(1600)

        toolbar_left = min(rect.left for rect in layout.toolbar_rects.values())
        speed_right = max(rect.right for rect in layout.speed_rects.values())

        assert toolbar_left > speed_right

    def test_toolbar_row_is_centered_in_available_space(self):
        screen_w = 1600
        layout = self._layout(screen_w)
        toolbar_left = min(rect.left for rect in layout.toolbar_rects.values())
        toolbar_right = max(rect.right for rect in layout.toolbar_rects.values())
        speed_right = max(rect.right for rect in layout.speed_rects.values())
        available_left = speed_right + GameWindow.PANEL_GAP
        available_right = screen_w - GameWindow.PANEL_PADDING
        left_gap = toolbar_left - available_left
        right_gap = available_right - toolbar_right

        assert abs(left_gap - right_gap) <= GameWindow.PANEL_GAP
