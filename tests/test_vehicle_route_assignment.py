"""Tests for vehicle-route assignment and travel — issue #49."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.vehicle_state import VehicleState
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from tests.helpers import make_mock_surface


def _make_vehicle(**overrides):
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        from src.core.vehicle import Vehicle
        defaults = dict(
            speed=0.1, maintenance_cost=10, capacity=50, direction=0,
            gasoline_liters=100, gasoline_capacity=100, price=1000, age=0,
            name="test_vehicle", sprite_size=(32, 32),
            current_position=(0, 0), maintenance_level=50,
            cargo_type=object,
        )
        defaults.update(overrides)
        return Vehicle(**defaults)


def _make_flat_map(width=20, height=20):
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    # Add roads along row 0 and column 0 for pathfinding
    for x in range(width):
        game_map.get_tile(x, 0).has_road = True
    for y in range(height):
        game_map.get_tile(0, y).has_road = True
    return game_map


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_stop(x, y, _m=None):
    from src.core.stop import Stop
    return Stop(x, y, 32, 32)


def _make_route_with_stops(game_map):
    """Create a route with two stops on road tiles."""
    from src.core.route import Route
    stop_a = _make_stop(0, 0)
    stop_b = _make_stop(5, 0)
    # Place stops on the map tiles
    game_map.get_tile(0, 0).set_content(stop_a)
    game_map.get_tile(5, 0).set_content(stop_b)
    route = Route([stop_a, stop_b], game_map=game_map, loop=True)
    return route, stop_a, stop_b


# ── Assignment tests ──────────────────────────────────────────────────────────


class TestAssignVehicleToRoute:
    def test_assign_sets_route_and_position(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, stop_a, stop_b = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle()
        state._owned_vehicles.append(v)

        ok, msg = state.assign_vehicle_to_route(v, route)
        assert ok is True
        assert v._route is route
        assert v._state == VehicleState.NORMAL
        assert v._current_position == (stop_a.x, stop_a.y)

    def test_assign_rejects_unowned_vehicle(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle()
        ok, msg = state.assign_vehicle_to_route(v, route)
        assert ok is False

    def test_assign_rejects_unknown_route(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)

        v = _make_vehicle()
        state._owned_vehicles.append(v)

        ok, msg = state.assign_vehicle_to_route(v, route)
        assert ok is False

    def test_assign_rejects_empty_route(self):
        from src.core.route import Route
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route = Route([], game_map=None, loop=True)
        state._routes.append(route)

        v = _make_vehicle()
        state._owned_vehicles.append(v)

        ok, msg = state.assign_vehicle_to_route(v, route)
        assert ok is False

    def test_assign_rejects_vehicle_that_is_not_idle(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle(state=VehicleState.NORMAL)
        state._owned_vehicles.append(v)

        ok, msg = state.assign_vehicle_to_route(v, route)
        assert ok is False
        assert msg == "Vehicle must be idle to assign"


# ── Unassign tests ────────────────────────────────────────────────────────────


class TestUnassignVehicle:
    def test_unassign_idles_vehicle(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle()
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        ok, msg = state.unassign_vehicle(v)
        assert ok is True
        assert v._route is None
        assert v._state == VehicleState.IN_GARAGE
        assert v._cargo is None

    def test_unassign_no_route(self):
        state = GameState()
        v = _make_vehicle()
        state._owned_vehicles.append(v)

        ok, msg = state.unassign_vehicle(v)
        assert ok is False

    def test_unassign_unowned(self):
        state = GameState()
        v = _make_vehicle()
        ok, msg = state.unassign_vehicle(v)
        assert ok is False


# ── Stop/Resume tests ────────────────────────────────────────────────────────


class TestStopResumeVehicle:
    def test_stop_vehicle(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle()
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        ok, msg = state.stop_vehicle(v)
        assert ok is True
        assert v._state == VehicleState.IN_GARAGE
        assert v._route is route  # route still assigned

    def test_stop_already_idle(self):
        state = GameState()
        v = _make_vehicle()
        state._owned_vehicles.append(v)

        ok, msg = state.stop_vehicle(v)
        assert ok is False

    def test_resume_vehicle(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle()
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)
        state.stop_vehicle(v)

        ok, msg = state.resume_vehicle(v)
        assert ok is True
        assert v._state == VehicleState.NORMAL

    def test_resume_no_route(self):
        state = GameState()
        v = _make_vehicle()
        state._owned_vehicles.append(v)

        ok, msg = state.resume_vehicle(v)
        assert ok is False

    def test_resume_already_traveling(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle()
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        ok, msg = state.resume_vehicle(v)
        assert ok is False  # already NORMAL


# ── Delete route idles vehicles ───────────────────────────────────────────────


class TestDeleteRouteIdlesVehicles:
    def test_delete_route_idles_assigned_vehicles(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle()
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        state.delete_route(route)
        assert v._route is None
        assert v._state == VehicleState.IN_GARAGE
        assert v._cargo is None
        assert route not in state.routes

    def test_delete_route_unaffects_other_vehicles(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v1 = _make_vehicle()
        v2 = _make_vehicle()
        state._owned_vehicles.extend([v1, v2])
        state.assign_vehicle_to_route(v1, route)

        state.delete_route(route)
        assert v2._state == VehicleState.IN_GARAGE  # unchanged
        assert v2._route is None  # was never assigned

    def test_update_route_resets_assigned_vehicle_progress(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(3, 0)
        stop_c = _make_stop(5, 0)
        game_map.get_tile(0, 0).set_content(stop_a)
        game_map.get_tile(3, 0).set_content(stop_b)
        game_map.get_tile(5, 0).set_content(stop_c)

        route, _ = state.create_route([stop_a, stop_b])
        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)
        v._current_position = (3.0, 0.0)

        updated, message = state.update_route(route, [stop_a, stop_c])
        target, _ = v._next_target()

        assert updated is True
        assert message == "Route updated"
        assert v._route is route
        assert v._current_position == (3.0, 0.0)
        assert v._route_index == 0
        assert target == (4.0, 0.0)


# ── Travel integration ────────────────────────────────────────────────────────


class TestVehicleTravelOnRoute:
    def test_vehicle_moves_after_assignment(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, stop_a, stop_b = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        initial_pos = v._current_position
        state.tick(1.0)
        assert v._current_position != initial_pos

    def test_stopped_vehicle_does_not_move(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)
        state.stop_vehicle(v)

        pos_before = v._current_position
        state.tick(1.0)
        assert v._current_position == pos_before
