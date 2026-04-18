"""Tests for low funds warning — issue #73."""

from types import SimpleNamespace

from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from src.core.vehicle_state import VehicleState


def _make_state(capital=10000):
    game_map = Map(width=5, height=5)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(5)]
        for y in range(5)
    ]
    return GameState(game_map=game_map, player_capital=capital)


class TestLowFundsWarning:
    def test_no_warning_when_capital_healthy(self):
        state = _make_state(capital=10000)
        assert not state.is_low_funds
        assert not state.is_critical_funds
        assert state.check_low_funds_warning() is None

    def test_low_funds_detected(self):
        state = _make_state(capital=750)
        assert state.is_low_funds
        assert not state.is_critical_funds

    def test_critical_funds_detected(self):
        state = _make_state(capital=400)
        assert state.is_low_funds
        assert state.is_critical_funds

    def test_warning_fires_once(self):
        state = _make_state(capital=10000)
        assert state.check_low_funds_warning() is None

        # Drop below threshold
        state._player_capital = 400
        warning = state.check_low_funds_warning()
        assert warning is not None
        assert "Low funds" in warning

        # Second check should not warn again
        assert state.check_low_funds_warning() is None

    def test_warning_resets_after_recovery(self):
        state = _make_state(capital=400)
        # First warning
        assert state.check_low_funds_warning() is not None
        # No repeat
        assert state.check_low_funds_warning() is None

        # Recover
        state._player_capital = 1000
        assert state.check_low_funds_warning() is None

        # Drop again — should warn again
        state._player_capital = 300
        assert state.check_low_funds_warning() is not None

    def test_bankruptcy_still_triggers(self):
        state = _make_state(capital=-100)
        assert state.is_over

    def test_zero_capital_is_not_bankrupt(self):
        state = _make_state(capital=0)
        assert not state.is_over
        assert state.is_critical_funds

    def test_threshold_boundary(self):
        state = _make_state(capital=1000)
        assert not state.is_low_funds  # exactly at threshold is not low

        state._player_capital = 999
        assert state.is_low_funds
        assert not state.is_critical_funds

        state._player_capital = 500
        assert state.is_low_funds
        assert not state.is_critical_funds

        state._player_capital = 499
        assert state.is_critical_funds

    def test_idle_vehicle_maintenance_can_trigger_bankruptcy(self):
        vehicle = SimpleNamespace(
            _state=VehicleState.IN_GARAGE,
            _maintenance_cost=6,
        )
        state = _make_state(capital=5)
        state.owned_vehicles.append(vehicle)

        state.tick(GameState.VEHICLE_MAINTENANCE_INTERVAL)

        assert state.player_capital == -1
        assert state.is_over
