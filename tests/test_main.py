"""Tests for the main game loop wiring."""

import pytest

from src.main import Game


class FakeClock:
    def __init__(self, delta_ms: int) -> None:
        self._delta_ms = delta_ms

    def get_time(self) -> int:
        return self._delta_ms


class FakeWindow:
    def __init__(self, delta_ms: int = 16) -> None:
        self.running = True
        self._clock = FakeClock(delta_ms)
        self.handle_input_calls = 0
        self.render_calls = 0

    def handle_input(self) -> None:
        self.handle_input_calls += 1

    def render(self) -> None:
        self.render_calls += 1
        self.running = False


class FakeGameState:
    def __init__(self) -> None:
        self.running = True
        self.run_calls = 0
        self.tick_calls: list[float] = []

    def run(self) -> None:
        self.run_calls += 1

    def tick(self, delta_time: float) -> None:
        self.tick_calls.append(delta_time)

    def pause(self) -> None:
        self.running = False


def test_game_run_ticks_game_state_with_window_clock_delta():
    game = Game.__new__(Game)
    game._map = "test-map"
    game._window = FakeWindow(delta_ms=16)
    game._game_state = FakeGameState()
    game.quit = lambda: None

    game.run()

    assert game._game_state.run_calls == 1
    assert game._window.handle_input_calls == 1
    assert game._window.render_calls == 1
    assert game._game_state.tick_calls == pytest.approx([0.016])
