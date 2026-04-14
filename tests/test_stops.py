"""Tests for stop placement and demolition rules."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.action_stop_result import ActionStopResult
from src.core.game_state import GameState
from src.core.map import CityData, FacilityData, Map
from src.core.tile import Tile


def _make_mock_surface():
    surf = MagicMock()
    surf.get_size.return_value = (32, 32)
    surf.convert_alpha.return_value = surf
    surf.subsurface.return_value = surf
    return surf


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
    from src.core.Stop import Stop

    with patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface()):
        return Stop(x, y, 32, 32)


class TestStops:
    def test_place_stop_rejects_tile_without_road(self):
        game_map = _make_map()
        game_map.cities.append(CityData(x=2, y=2, rows=3, cols=3, name="Town"))
        state = GameState(game_map=game_map, player_capital=1000)

        result = state.place_stop(1, 3)

        assert result is ActionStopResult.NO_ROAD
        assert game_map.get_tile(1, 3).occupant is None
        assert state.player_capital == 1000

    def test_place_stop_rejects_road_not_adjacent_to_city_or_facility(self):
        game_map = _make_map()
        game_map.get_tile(0, 0).has_road = True
        state = GameState(game_map=game_map, player_capital=1000)

        result = state.place_stop(0, 0)

        assert result is ActionStopResult.NOT_NEAR_CITY_OR_FACILITY
        assert game_map.get_tile(0, 0).occupant is None
        assert state.player_capital == 1000

    @pytest.mark.parametrize(
        ("location_kind", "target", "stop_position"),
        [
            ("city", CityData(x=2, y=2, rows=3, cols=3, name="Town"), (1, 3)),
            (
                "facility",
                FacilityData(x=3, y=3, rows=2, cols=2, name="Farm", facility_type="farm"),
                (2, 3),
            ),
        ],
    )
    @patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
    def test_place_stop_accepts_road_adjacent_to_city_or_facility(
        self, _mock_load, location_kind, target, stop_position
    ):
        game_map = _make_map()
        x, y = stop_position
        game_map.get_tile(x, y).has_road = True
        if location_kind == "city":
            game_map.cities.append(target)
        else:
            game_map.facilities.append(target)

        state = GameState(game_map=game_map, player_capital=1000)

        result = state.place_stop(x, y)
        tile = game_map.get_tile(x, y)

        assert result is ActionStopResult.SUCCESS
        assert tile is not None
        assert tile.occupant is not None
        assert tile.occupant.name == "stop"
        assert state.player_capital == 800

    def test_demolish_stop_is_blocked_when_stop_is_part_of_active_route(self):
        game_map = _make_map(width=6, height=5)
        _add_horizontal_road(game_map, y=2, start_x=1, end_x=4)

        stop_a = _make_stop(1, 2)
        stop_b = _make_stop(4, 2)
        game_map.get_tile(1, 2).set_content(stop_a)
        game_map.get_tile(4, 2).set_content(stop_b)

        state = GameState(game_map=game_map)
        route, message = state.create_route([stop_a, stop_b])

        assert route is not None
        assert message == "Route created"
        assert stop_a.is_part_of_route() is True

        result = state.demolish_stop(1, 2)

        assert result is ActionStopResult.CANT_REMOVE_IN_ROUTE
        assert game_map.get_tile(1, 2).occupant is stop_a
