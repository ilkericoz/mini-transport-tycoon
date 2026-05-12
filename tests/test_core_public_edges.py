"""Edge coverage for public core methods and convenience properties."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from src.core.entities import Passenger
from src.core.game_state import GameState
from src.core.map import FacilityData, Map
from src.core.route import Route, find_road_path,RouteValidator
from src.core.stop import Stop
from src.core.tile import Plain, Tile
from src.core.vehicle import Vehicle
from src.core.vehicle_state import VehicleState
from tests.helpers import make_mock_surface


def _make_map(width: int = 6, height: int = 2) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


def _make_stop(x: int, y: int) -> Stop:
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        return Stop(x, y, 32, 32)


def _make_vehicle(**overrides):
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        defaults = dict(
            speed=1.0,
            maintenance_cost=10,
            capacity=5,
            direction=0,
            gasoline_liters=10,
            gasoline_capacity=10,
            price=100,
            age=0,
            name="test_vehicle",
            sprite_size=(32, 32),
            current_position=(0, 0),
            maintenance_level=50,
            cargo_type=Passenger,
        )
        defaults.update(overrides)
        return Vehicle(**defaults)


def test_route_public_edge_cases_cover_empty_and_single_stop_behaviour():
    game_map = _make_map()
    for x in range(1, 5):
        game_map.get_tile(x, 0).has_road = True

    empty_route = Route([])
    assert empty_route.get_current_stop() is None
    assert empty_route.get_next_stop() is None
    assert empty_route.advance_index(0) == 0
    assert empty_route.get_current_segment() == []
    assert empty_route.is_valid is False

    stop_a = _make_stop(1, 0)
    stop_b = _make_stop(4, 0)
    route = Route([stop_a, stop_b], game_map=game_map, loop=False)
    route.remove_stop(0, game_map)
    assert route.stops == [stop_b]
    assert route.path_segments == []
    assert route.full_path == []
    assert route.current_index == 0

    route.replace_stops([], game_map)
    assert route.stops == []
    assert route.path_segments == []
    assert route.full_path == []

    route.replace_stops([stop_a], None)
    assert route.path_segments == []
    assert route.full_path == []


def test_route_pathfinding_helpers_cover_start_equals_goal_and_missing_path():
    game_map = _make_map(width=3, height=1)
    game_map.get_tile(0, 0).has_road = True

    stop = _make_stop(0, 0)
    assert find_road_path(game_map, (0, 0), (0, 0)) == [(0, 0)]
    assert find_road_path(game_map, (0, 0), (2, 0)) == []
    ok, message = RouteValidator.validate([stop, _make_stop(2, 0)], game_map)
    assert ok is False
    assert "No road connection" in message


def test_stop_load_vehicle_handles_already_loaded_invalid_and_empty_cases():
    stop = _make_stop(1, 1)
    loaded_vehicle = SimpleNamespace(_cargo=Passenger(1), _cargo_type=Passenger, _capacity=5)
    assert stop.load_vehicle(loaded_vehicle) is None

    no_capacity_vehicle = SimpleNamespace(_cargo=None, _cargo_type=Passenger, _capacity=0)
    assert stop.load_vehicle(no_capacity_vehicle) is None

    stop.restore_inventory({})
    passenger_vehicle = SimpleNamespace(
        _cargo=None,
        _cargo_type=Passenger,
        _capacity=5,
        load=lambda cargo: None,
    )
    assert stop.load_vehicle(passenger_vehicle) is None

    unknown_vehicle = SimpleNamespace(_cargo=None, _cargo_type=object, _capacity=5)
    assert stop.load_vehicle(unknown_vehicle) is None


def test_vehicle_public_edge_methods_cover_missing_target_and_slope_fallbacks():
    vehicle = _make_vehicle(gasoline_liters=0, current_position=(0, 0))
    vehicle._state = VehicleState.NORMAL
    route = MagicMock()
    route.stops = [object()]
    route.get_current_segment.return_value = []
    route.get_next_stop.return_value = None
    vehicle._route = route

    assert vehicle.travel() is False

    route.get_next_stop.return_value = SimpleNamespace(x=5, y=0)
    assert vehicle.travel() is False
    assert Vehicle.slope_factor_for_step(None, (0, 0), (1, 0)) == 1.0

    game_map = _make_map(width=2, height=1)
    game_map.get_tile(0, 0).height = "high"
    route._game_map = game_map
    route.stops = [object()]
    vehicle._route = route
    assert vehicle.get_slope_factor((1, 0)) == 1.0

    vehicle._route = None
    assert vehicle.get_slope_factor() == 1.0


def test_game_state_public_convenience_properties_and_queries():
    game_map = _make_map(width=6, height=1)
    facility = FacilityData(x=5, y=0, rows=1, cols=1, name="Farm", facility_type="farm")
    facility.storage["rice"] = 4.0
    game_map.facilities.append(facility)
    state = GameState(game_map=game_map)

    stop = _make_stop(4, 0)
    stop.add_cargo("rice", 2.0)
    state.add_stop(stop)
    route = SimpleNamespace(id=1, stops=[stop])
    state.routes.append(route)
    vehicle = SimpleNamespace(_route=route)
    state.owned_vehicles.append(vehicle)
    state._production_accumulator = GameState.PRODUCTION_INTERVAL / 2
    state._pending_city_growth = ["Town"]

    assert state.active_route_count == 1
    assert state.get_facility_output_waiting(facility) == pytest.approx(6.0)
    assert state.production_cycle_progress == pytest.approx(0.5)
    assert state.get_route_by_id(999) is None
    assert state.consume_city_growth() == ["Town"]
    assert state.consume_city_growth() == []


def test_game_state_public_guards_cover_negative_spend_and_demolish_checks():
    state = GameState(game_map=_make_map())

    with pytest.raises(ValueError):
        state.spend(-1)

    success, message = state.sell_vehicle(SimpleNamespace(_state=VehicleState.IN_GARAGE, _price=100))
    assert success is False
    assert message == "Vehicle not owned"

    assert state.can_demolish_stop(9, 9) == (False, state.can_demolish_stop(9, 9)[1])
    game_map = _make_map()
    no_stop_state = GameState(game_map=game_map)
    assert no_stop_state.can_demolish_stop(0, 0)[0] is False


def test_map_tile_and_content_repr_are_human_readable():
    game_map = _make_map(width=2, height=1)
    tile = game_map.get_tile(0, 0)
    assert tile is not None
    tile.has_road = True
    tile.set_content(Plain(0, 0))

    assert repr(game_map) == "Map(2x1, 2 tiles)"
    assert Plain(1, 2).height == 0.0
    assert repr(Plain(1, 2)) == "Plain(1, 2)"
    assert "road" in repr(tile)
