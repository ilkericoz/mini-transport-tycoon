"""Tests for route path data used by visualization."""

import pytest
from src.core.game_state import GameState
from src.core.map import Map, CityData
from src.core.terrain import Terrain
from src.core.tile import Tile
from src.core.route import Route, find_road_path


def _make_game_with_roads():
    """Create a map with two cities connected by roads and stops."""
    game_map = Map(width=20, height=10)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(20)]
        for y in range(10)
    ]
    city1 = CityData(x=2, y=2, rows=2, cols=2, name="CityA", population=100)
    city2 = CityData(x=10, y=2, rows=2, cols=2, name="CityB", population=100)
    game_map._cities.extend([city1, city2])

    # Road from (1,2) to (12,2)
    for x in range(1, 13):
        game_map.get_tile(x, 2).has_road = True

    terrain = Terrain(game_map)
    gs = GameState(game_map, terrain=terrain, player_capital=50000)
    return gs


class TestRouteVisualization:
    def test_route_has_full_path(self):
        gs = _make_game_with_roads()
        gs.place_stop(1, 2)
        gs.place_stop(12, 2)
        route, _ = gs.create_route([gs.stops[0], gs.stops[1]])
        assert route is not None
        assert len(route.full_path) > 2

    def test_route_path_connects_stops(self):
        gs = _make_game_with_roads()
        gs.place_stop(1, 2)
        gs.place_stop(12, 2)
        route, _ = gs.create_route([gs.stops[0], gs.stops[1]])
        path = route.full_path
        # Path starts at first stop and includes second stop
        assert path[0] == (1, 2)
        assert (12, 2) in path

    def test_multiple_routes_have_unique_ids(self):
        gs = _make_game_with_roads()
        # All stops must be adjacent to cities
        gs.place_stop(1, 2)   # near CityA
        gs.place_stop(4, 2)   # near CityA (still within adjacency)
        gs.place_stop(12, 2)  # near CityB
        assert len(gs.stops) == 3
        r1, _ = gs.create_route([gs.stops[0], gs.stops[1]])
        r2, _ = gs.create_route([gs.stops[1], gs.stops[2]])
        assert r1 is not None and r2 is not None
        assert r1.id != r2.id

    def test_route_colors_cycle(self):
        """Verify the color palette has enough entries."""
        from src.states.play_state import PlayState
        assert len(PlayState.ROUTE_COLORS) >= 4

    def test_route_stops_have_positions(self):
        gs = _make_game_with_roads()
        gs.place_stop(1, 2)
        gs.place_stop(12, 2)
        route, _ = gs.create_route([gs.stops[0], gs.stops[1]])
        for stop in route.stops:
            assert hasattr(stop, 'x')
            assert hasattr(stop, 'y')

    def test_find_road_path_returns_path(self):
        gs = _make_game_with_roads()
        path = find_road_path(gs.map, (1, 2), (12, 2))
        assert len(path) == 12  # 1 to 12 inclusive

    def test_route_is_valid(self):
        gs = _make_game_with_roads()
        gs.place_stop(1, 2)
        gs.place_stop(12, 2)
        route, _ = gs.create_route([gs.stops[0], gs.stops[1]])
        assert route.is_valid
