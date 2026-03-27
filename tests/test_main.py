"""Tests for the main game loop wiring."""

import pytest
from unittest.mock import patch, MagicMock

from src.main import Game


class FakeClock:
    def __init__(self, delta_ms: int) -> None:
        self._delta_ms = delta_ms

    def tick(self, fps: int = 0) -> int:
        return self._delta_ms

    def get_time(self) -> int:
        return self._delta_ms


class FakeScreen:
    def fill(self, color):
        pass

    def blit(self, *args):
        pass


class FakeState:
    def __init__(self):
        self.event_calls = 0
        self.update_calls = 0
        self.render_calls = 0

    def handle_event(self, event):
        self.event_calls += 1

    def update(self, dt):
        self.update_calls += 1

    def render(self, screen):
        self.render_calls += 1


class FakeWindow:
    def __init__(self, delta_ms: int = 16) -> None:
        self.running = True
        self._clock = FakeClock(delta_ms)
        self._screen = FakeScreen()


class FakeGameState:
    def __init__(self) -> None:
        self.running = True

    def pause(self) -> None:
        self.running = False


@patch("pygame.event.get")
@patch("pygame.display.update")
def test_game_loop_processes_one_frame(mock_display_update, mock_event_get):
    """Game loop calls state.update and state.render each frame."""
    mock_event_get.return_value = []

    game = Game.__new__(Game)
    game._map = "test-map"
    game._window = FakeWindow(delta_ms=16)
    game._game_state = FakeGameState()
    game._state = FakeState()

    # Stop after one iteration
    call_count = 0
    original_running = True

    def stop_after_one(*args):
        nonlocal call_count
        call_count += 1
        if call_count >= 1:
            game._window.running = False

    game._state.render = stop_after_one

    game.run()

    assert game._state.update_calls == 1
    assert mock_display_update.called
