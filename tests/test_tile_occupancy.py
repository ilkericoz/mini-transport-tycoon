"""Tests for tile occupancy rule — max 2 vehicles per tile, one per direction."""

from unittest.mock import patch, MagicMock

from src.core.game_state import GameState
from src.core.vehicle_state import VehicleState
from tests.helpers import make_mock_surface


@patch("src.ui.sprite.pygame.image.load")
def _make_vehicle(_mock_load, position=(0.5, 0.5), sprite_col=3, target=(1, 0)):
    _mock_load.return_value = make_mock_surface()
    from src.core.vehicle import Vehicle

    vehicle = Vehicle(
        speed=0.1,
        maintenance_cost=10,
        capacity=50,
        direction=0,
        gasoline_liters=100,
        gasoline_capacity=100,
        price=1000,
        age=0,
        name="test",
        sprite_size=(32, 32),
        current_position=position,
        maintenance_level=50,
        cargo_type=object,
    )
    vehicle._state = VehicleState.NORMAL
    vehicle._sprite_col = sprite_col

    next_stop = MagicMock()
    next_stop.x, next_stop.y = target
    route = MagicMock()
    route.stops = [next_stop]
    route.get_current_segment = MagicMock(return_value=None)
    route.get_next_stop.return_value = next_stop
    vehicle._route = route
    return vehicle


class TestTileOccupancy:
    def test_same_direction_blocked(self):
        state = GameState()
        follower = _make_vehicle(position=(0.5, 0.5), sprite_col=3, target=(1, 0))
        leader = _make_vehicle(position=(1.5, 0.5), sprite_col=3, target=(2, 0))
        state._owned_vehicles = [follower, leader]

        snapshot = state._build_occupancy_snapshot()

        assert state._can_vehicle_enter_target(follower, snapshot) is False

    def test_opposite_direction_allowed(self):
        state = GameState()
        eastbound = _make_vehicle(position=(0.5, 0.5), sprite_col=3, target=(1, 0))
        westbound = _make_vehicle(position=(1.5, 0.5), sprite_col=2, target=(0, 0))
        state._owned_vehicles = [eastbound, westbound]

        snapshot = state._build_occupancy_snapshot()

        assert state._can_vehicle_enter_target(eastbound, snapshot) is True

    def test_third_vehicle_blocked(self):
        state = GameState()
        east = _make_vehicle(position=(2.5, 2.5), sprite_col=3, target=(3, 2))
        west = _make_vehicle(position=(2.5, 2.5), sprite_col=2, target=(1, 2))
        newcomer = _make_vehicle(position=(2.5, 3.5), sprite_col=1, target=(2, 2))
        state._owned_vehicles = [east, west, newcomer]

        snapshot = state._build_occupancy_snapshot()

        assert state._can_vehicle_enter_target(newcomer, snapshot) is False

    def test_blocked_vehicle_does_not_advance_during_tick(self):
        state = GameState()
        follower = _make_vehicle(position=(0.5, 0.5), sprite_col=3, target=(1, 0))
        leader = _make_vehicle(position=(1.5, 0.5), sprite_col=3, target=(2, 0))
        state._owned_vehicles = [follower, leader]

        frozen_position = follower._current_position
        state.tick(delta_time=1.0)

        assert follower._current_position == frozen_position

    def test_empty_target_tile_allowed(self):
        state = GameState()
        lone = _make_vehicle(position=(0.5, 0.5), sprite_col=3, target=(1, 0))
        state._owned_vehicles = [lone]

        snapshot = state._build_occupancy_snapshot()

        assert state._can_vehicle_enter_target(lone, snapshot) is True

    def test_idle_vehicle_ignored_by_snapshot(self):
        state = GameState()
        mover = _make_vehicle(position=(0.5, 0.5), sprite_col=3, target=(1, 0))
        parked = _make_vehicle(position=(1.5, 0.5), sprite_col=3, target=(2, 0))
        parked._state = VehicleState.IN_GARAGE
        state._owned_vehicles = [mover, parked]

        snapshot = state._build_occupancy_snapshot()

        assert (1, 0) not in snapshot
        assert state._can_vehicle_enter_target(mover, snapshot) is True
