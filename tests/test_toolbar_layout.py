"""Tests for toolbar layout math on resize."""

from src.ui.game_window import GameWindow


class TestToolbarLayout:
    NUM = 7  # matches current toolbar button count

    def _fits(self, screen_w: int) -> tuple[int, int]:
        return GameWindow._toolbar_layout(screen_w, self.NUM)

    def test_all_buttons_fit_at_default_width(self):
        start_x, w = self._fits(1024)
        end_x = start_x + self.NUM * (w + 5) - 5
        assert end_x <= 1024

    def test_all_buttons_fit_when_maximized(self):
        start_x, w = self._fits(1920)
        end_x = start_x + self.NUM * (w + 5) - 5
        assert end_x <= 1920

    def test_buttons_shrink_when_window_narrow(self):
        _, w_wide = self._fits(1600)
        _, w_narrow = self._fits(900)
        assert w_narrow < w_wide

    def test_button_width_never_below_min(self):
        _, w = self._fits(400)
        assert w >= 55

    def test_start_x_clears_left_reserved_zone(self):
        start_x, _ = self._fits(1600)
        assert start_x >= 235

    def test_toolbar_centered_in_available_space(self):
        screen_w = 1600
        start_x, w = self._fits(screen_w)
        total = self.NUM * (w + 5) - 5
        left_gap = start_x - 235
        right_gap = screen_w - (start_x + total)
        assert abs(left_gap - right_gap) <= 10
