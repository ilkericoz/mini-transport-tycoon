"""Tests for route creation, modification, and deletion."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from src.core.route import Route
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from tests.helpers import make_mock_surface


def _make_map(width: int = 8, height: int = 8) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=0.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


def _add_horizontal_road(game_map: Map, y: int, start_x: int, end_x: int) -> None:
    for x in range(start_x, end_x + 1):
        game_map.get_tile(x, y).has_road = True


def _make_stop(x: int, y: int):
    from src.core.stop import Stop

    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        return Stop(x, y, 32, 32)


def _place_stop(game_map: Map, x: int, y: int):
    stop = _make_stop(x, y)
    game_map.get_tile(x, y).set_content(stop)
    return stop


class TestRoutes:
    def test_create_route_requires_at_least_two_stops(self):
        game_map = _make_map()
        state = GameState(game_map=game_map)
        stop = _make_stop(1, 1)

        route, message = state.create_route([stop])

        assert route is None
        assert message == "A route needs at least 2 stops"

    def test_create_route_builds_circular_path(self):
        game_map = _make_map(width=7, height=5)
        _add_horizontal_road(game_map, y=2, start_x=1, end_x=5)
        stops = [
            _place_stop(game_map, 1, 2),
            _place_stop(game_map, 3, 2),
            _place_stop(game_map, 5, 2),
        ]
        state = GameState(game_map=game_map)

        route, message = state.create_route(stops)

        assert route is not None
        assert message == "Route created"
        assert route.loop is True
        assert len(route.stops) == 3
        assert len(route.path_segments) == 3
        assert route.path_segments[-1] == [(5, 2), (4, 2), (3, 2), (2, 2), (1, 2)]
        assert all(stop.is_part_of_route() for stop in stops)

    def test_route_add_and_remove_stop_rebuilds_paths(self):
        game_map = _make_map(width=7, height=5)
        _add_horizontal_road(game_map, y=2, start_x=1, end_x=5)
        stop_a = _place_stop(game_map, 1, 2)
        stop_b = _place_stop(game_map, 3, 2)
        stop_c = _place_stop(game_map, 5, 2)

        route = Route([stop_a, stop_b], game_map=game_map, loop=True)
        route.add_stop(stop_c, game_map)

        assert route.stops == [stop_a, stop_b, stop_c]
        assert len(route.path_segments) == 3

        route.remove_stop(1, game_map)

        assert route.stops == [stop_a, stop_c]
        assert len(route.path_segments) == 2
        assert route.path_segments[0] == [(1, 2), (2, 2), (3, 2), (4, 2), (5, 2)]

    def test_delete_route_removes_it_unregisters_stops_and_clears_vehicle_assignment(self):
        game_map = _make_map(width=6, height=5)
        _add_horizontal_road(game_map, y=2, start_x=1, end_x=4)
        stop_a = _place_stop(game_map, 1, 2)
        stop_b = _place_stop(game_map, 4, 2)
        vehicle = SimpleNamespace(_route=None)
        state = GameState(game_map=game_map, owned_vehicles=[vehicle])

        route, _ = state.create_route([stop_a, stop_b])
        assigned, message = state.assign_vehicle_to_route(vehicle, route)

        assert assigned is True
        assert message == "Vehicle assigned"

        state.delete_route(route)

        assert route not in state.routes
        assert vehicle._route is None
        assert stop_a.is_part_of_route() is False
        assert stop_b.is_part_of_route() is False

    def test_update_route_replaces_stops_and_updates_stop_membership(self):
        game_map = _make_map(width=7, height=5)
        _add_horizontal_road(game_map, y=2, start_x=1, end_x=5)
        stop_a = _place_stop(game_map, 1, 2)
        stop_b = _place_stop(game_map, 3, 2)
        stop_c = _place_stop(game_map, 5, 2)
        state = GameState(game_map=game_map)

        route, _ = state.create_route([stop_a, stop_b])

        updated, message = state.update_route(route, [stop_a, stop_c])

        assert updated is True
        assert message == "Route updated"
        assert route.stops == [stop_a, stop_c]
        assert len(route.path_segments) == 2
        assert stop_a.is_part_of_route() is True
        assert stop_b.is_part_of_route() is False
        assert stop_c.is_part_of_route() is True
