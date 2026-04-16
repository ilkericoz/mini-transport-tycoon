"""Tests for stop placement and demolition."""

import pytest
from src.core.game_state import GameState
from src.core.map import Map, CityData, FacilityData
from src.core.terrain import Terrain
from src.core.action_stop_result import ActionStopResult
from src.core.stop import Stop
from src.core.tile import Tile


def _make_game_with_city():
    """Create a small map with a city and roads adjacent to it."""
    game_map = Map(width=10, height=10)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(10)]
        for y in range(10)
    ]
    city = CityData(x=3, y=3, rows=2, cols=2, name="TestCity", population=100)
    game_map._cities.append(city)

    # Place roads adjacent to the city
    for pos in [(2, 3), (2, 4), (5, 3), (5, 4), (3, 2), (4, 2), (3, 5), (4, 5)]:
        tile = game_map.get_tile(*pos)
        tile.has_road = True

    terrain = Terrain(game_map)
    gs = GameState(game_map, terrain=terrain, player_capital=10000)
    return gs


class TestStopPlacement:
    def test_place_stop_registers_with_game_state(self):
        gs = _make_game_with_city()
        assert len(gs.stops) == 0
        result = gs.place_stop(2, 3)
        assert result == ActionStopResult.SUCCESS
        assert len(gs.stops) == 1

    def test_place_stop_sets_tile_occupant(self):
        gs = _make_game_with_city()
        gs.place_stop(2, 3)
        tile = gs.map.get_tile(2, 3)
        assert isinstance(tile.occupant, Stop)

    def test_place_stop_deducts_cost(self):
        gs = _make_game_with_city()
        before = gs.player_capital
        gs.place_stop(2, 3)
        assert gs.player_capital == before - gs.STOP_CONSTRUCTION_COST

    def test_place_stop_no_road_fails(self):
        gs = _make_game_with_city()
        result = gs.place_stop(0, 0)
        assert result == ActionStopResult.NO_ROAD
        assert len(gs.stops) == 0

    def test_place_stop_not_near_city_fails(self):
        gs = _make_game_with_city()
        # Place a road far from city
        tile = gs.map.get_tile(0, 0)
        tile.has_road = True
        result = gs.place_stop(0, 0)
        assert result == ActionStopResult.NOT_NEAR_CITY_OR_FACILITY
        assert len(gs.stops) == 0

    def test_place_stop_insufficient_funds(self):
        gs = _make_game_with_city()
        gs._player_capital = 10
        result = gs.place_stop(2, 3)
        assert result == ActionStopResult.INSUFFICIENT_FUNDS

    def test_place_stop_sets_neighbour(self):
        gs = _make_game_with_city()
        gs.place_stop(2, 3)
        stop = gs.stops[0]
        assert stop.get_neighbour_object() is not None

    def test_demolish_stop_unregisters(self):
        gs = _make_game_with_city()
        gs.place_stop(2, 3)
        assert len(gs.stops) == 1
        gs.demolish_stop(2, 3)
        assert len(gs.stops) == 0

    def test_demolish_stop_clears_tile(self):
        gs = _make_game_with_city()
        gs.place_stop(2, 3)
        gs.demolish_stop(2, 3)
        tile = gs.map.get_tile(2, 3)
        assert not isinstance(tile.occupant, Stop)

    def test_cannot_demolish_stop_in_route(self):
        gs = _make_game_with_city()
        # Build a continuous road connecting the two stop positions
        for x in range(2, 6):
            tile = gs.map.get_tile(x, 3)
            tile.has_road = True
        gs.place_stop(2, 3)
        gs.place_stop(5, 3)
        route, msg = gs.create_route([gs.stops[0], gs.stops[1]])
        assert route is not None, f"Route creation failed: {msg}"
        result = gs.demolish_stop(2, 3)
        assert result == ActionStopResult.CANT_REMOVE_IN_ROUTE
        assert len(gs.stops) == 2

    def test_multiple_stops_registered(self):
        gs = _make_game_with_city()
        gs.place_stop(2, 3)
        gs.place_stop(5, 3)
        assert len(gs.stops) == 2
