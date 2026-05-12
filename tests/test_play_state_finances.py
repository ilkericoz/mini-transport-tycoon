"""Tests for PlayState finances refresh behavior."""

from __future__ import annotations

from types import SimpleNamespace

from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from src.core.vehicle_state import VehicleState
from src.states import play_state as play_state_module
from src.ui.game_mode import GameMode


class DummyUIManager:
    def get_hovering_any_element(self) -> bool:
        return False


class DummyButton:
    def __init__(self, relative_rect, text, manager, object_id=None) -> None:
        self.relative_rect = relative_rect
        self.text = text
        self.manager = manager
        self.object_id = object_id

    def kill(self) -> None:
        pass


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


class RecordingFinancesPanel(DummyPanel):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.rebuild_calls: list[tuple[int, dict[str, float]]] = []

    def rebuild(self, game_state) -> None:
        self.rebuild_calls.append(
            (game_state.player_capital, dict(game_state.expense_log))
        )


class DummyTooltip:
    def __init__(self, *args, **kwargs) -> None:
        pass


class DummyScreen:
    def __init__(self, size: tuple[int, int]) -> None:
        self._size = size

    def get_size(self) -> tuple[int, int]:
        return self._size


class DummyWindow:
    def __init__(self, screen_size: tuple[int, int] = (800, 600)) -> None:
        self._screen = DummyScreen(screen_size)
        self._ui_manager = DummyUIManager()
        self._mode = GameMode.NORMAL
        self.feedback_messages: list[tuple[str, float]] = []
        self.resize_callbacks: list = []

    @property
    def mode(self) -> GameMode:
        return self._mode

    def add_resize_callback(self, callback) -> None:
        self.resize_callbacks.append(callback)

    def handle_input(self) -> None:
        pass

    def update(self, dt) -> None:
        pass

    def handle_event(self, event) -> None:
        pass

    def handle_minimap_click(self, pos: tuple[int, int]) -> bool:
        return False

    def screen_to_tile(self, pos: tuple[int, int]) -> None:
        return None

    def show_feedback_label(self, text: str, duration: float = 2.0) -> None:
        self.feedback_messages.append((text, duration))


class DummyGame:
    def __init__(self, window: DummyWindow, game_state: GameState) -> None:
        self._window = window
        self._game_state = game_state
        self._map = game_state.game_map
        self._terrain = game_state.terrain
        self.state_changes: list[object] = []

    def change_state(self, new_state) -> None:
        self.state_changes.append(new_state)


def _patch_play_state_ui(monkeypatch) -> None:
    monkeypatch.setattr(play_state_module.pygame_gui.elements, "UIButton", DummyButton)
    monkeypatch.setattr(play_state_module, "VehicleShopPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "FleetPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "RoutePanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "InspectPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "FinancesPanel", RecordingFinancesPanel)
    monkeypatch.setattr(play_state_module, "HoverTooltip", DummyTooltip)


def _make_state(capital: int = 1000) -> GameState:
    game_map = Map(width=5, height=5)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(5)]
        for y in range(5)
    ]
    return GameState(game_map=game_map, player_capital=capital)


def test_visible_finances_panel_rebuilds_when_maintenance_changes_balance(monkeypatch):
    _patch_play_state_ui(monkeypatch)

    game_state = _make_state(capital=1000)
    game_state.owned_vehicles.append(
        SimpleNamespace(
            _state=VehicleState.IN_GARAGE,
            _maintenance_cost=6,
        )
    )

    window = DummyWindow()
    game = DummyGame(window, game_state)
    state = play_state_module.PlayState(game, screen_size=window._screen.get_size())

    state._finances_panel.visible = True
    state._finances_snapshot = state._finances_panel_state()
    state._finances_panel.rebuild_calls.clear()

    state.update(GameState.VEHICLE_MAINTENANCE_INTERVAL / GameState._SPEED_MULTIPLIERS[game_state.speed])

    assert game_state.player_capital == 994
    assert state._finances_panel.rebuild_calls == [
        (994, {"vehicle maintenance": 6})
    ]
