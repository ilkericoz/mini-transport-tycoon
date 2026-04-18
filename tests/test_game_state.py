"""Tests for core.game_state."""

import pytest

from src.core.speed_type import SpeedType
from src.core.vehicle_state import VehicleState
from src.core.game_state import GameState
from src.core.place_road_result import PlaceRoadResult
from src.core.map import CityData, Map
from src.core.stop import Stop
from src.core.tile import Plain, Tile, TileContent


def _make_map(width: int = 3, height: int = 2) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=float(x + y)) for x in range(width)]
        for y in range(height)
    ]
    return game_map


def _make_flat_map(width: int = 8, height: int = 8, tile_height: float = 2.0) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=tile_height) for x in range(width)]
        for y in range(height)
    ]
    return game_map


class RecordingVehicle:
    def __init__(self) -> None:
        self.travel_calls: list[float] = []
        self._state = VehicleState.NORMAL
        self._route = None
        self._current_position = (0, 0)

    def travel(self, game_speed: float = 1) -> bool:
        self.travel_calls.append(game_speed)
        return True


class DummyFacility(TileContent):
    """Non-plain tile content used to represent occupied tiles in tests."""

    def __init__(self, x: int, y: int) -> None:
        super().__init__(x, y, name="facility")


class TestGameState:
    def test_defaults(self):
        state = GameState()
        assert state.player_capital == GameState.INITIAL_CAPITAL
        assert state.road_construction_cost == GameState.ROAD_CONSTRUCTION_COST
        assert state.terraform_raise_cost == GameState.TERRAFORM_RAISE_COST
        assert state.terraform_lower_cost == GameState.TERRAFORM_LOWER_COST
        assert state.speed == SpeedType.NORMAL
        assert state.running is True
        assert state.is_over is False
        assert state.tick_count == 0
        assert state.formatted_game_time == "Day 1  08:00"
        assert state.game_map.width == 0

    def test_spend_deducts_capital_when_funds_are_available(self):
        state = GameState(player_capital=250)

        result = state.spend(100)

        assert result is True
        assert state.player_capital == 150
        assert state.is_over is False

    def test_spend_rejects_insufficient_funds(self):
        state = GameState(player_capital=50)

        result = state.spend(100)

        assert result is False
        assert state.player_capital == 50
        assert state.is_over is False

    def test_negative_capital_marks_game_over(self):
        state = GameState(player_capital=-1)

        assert state.player_capital == -1
        assert state.is_over is True

    def test_pause_and_run(self):
        state = GameState(running=False)
        state.run()
        assert state.running is True
        state.pause()
        assert state.running is False

    def test_set_speed(self):
        state = GameState()
        state.set_speed(SpeedType.FAST)
        assert state.speed == SpeedType.FAST

    @pytest.mark.parametrize(
        ("speed", "expected_game_speed"),
        [
            (SpeedType.NORMAL, 0.5),
            (SpeedType.FAST, 1.0),
            (SpeedType.VERY_FAST, 2.0),
        ],
    )
    def test_tick_scales_vehicle_travel_by_speed(
        self, speed: SpeedType, expected_game_speed: float
    ):
        vehicle = RecordingVehicle()
        state = GameState(owned_vehicles=[vehicle], speed=speed)

        state.tick(0.5)

        assert vehicle.travel_calls == pytest.approx([expected_game_speed])

    def test_tick_skips_vehicle_travel_when_paused(self):
        vehicle = RecordingVehicle()
        state = GameState(owned_vehicles=[vehicle], speed=SpeedType.PAUSE)

        state.tick(0.5)

        assert vehicle.travel_calls == []

    def test_tick_tracks_elapsed_game_time_and_tick_count(self):
        state = GameState(speed=SpeedType.FAST)

        state.tick(0.5)

        assert state.elapsed_game_time == pytest.approx(1.0)
        assert state.tick_count == 1
        assert state.formatted_game_time == "Day 1  08:01"

    def test_to_dict_serializes_map_state(self):
        game_map = _make_map()
        tile = game_map.get_tile(1, 1)
        assert tile is not None
        tile.has_road = True
        tile.set_content(Plain(1, 1))

        state = GameState(
            game_map=game_map,
            player_capital=1250,
            built_roads=[[1, 1]],
            demands=["steel"],
            elapsed_game_time=17.5,
            tick_count=12,
        )

        payload = state.to_dict()

        assert payload["player_capital"] == 1250
        assert payload["built_roads"] == [[1, 1]]
        assert payload["speed"] == "NORMAL"
        assert payload["elapsed_game_time"] == pytest.approx(17.5)
        assert payload["tick_count"] == 12
        assert payload["map"]["width"] == 3
        assert payload["map"]["tiles"][1][1]["has_road"] is True
        assert payload["map"]["tiles"][1][1]["occupant"]["type"] == "Plain"

    def test_from_dict_restores_map_state(self):
        payload = {
            "player_capital": 900,
            "owned_vehicles": [],
            "built_roads": [[0, 0]],
            "demands": ["rice"],
            "running": False,
            "speed": "VERY_FAST",
            "is_over": False,
            "elapsed_game_time": 32.0,
            "tick_count": 9,
            "map": {
                "width": 2,
                "height": 1,
                "tiles": [
                    [
                        {
                            "x": 0,
                            "y": 0,
                            "height": 3.0,
                            "has_road": True,
                            "occupant": {"type": "Plain", "x": 0, "y": 0},
                        },
                        {
                            "x": 1,
                            "y": 0,
                            "height": 1.0,
                            "has_road": False,
                            "occupant": None,
                        },
                    ]
                ],
            },
        }

        state = GameState.from_dict(payload)
        tile = state.game_map.get_tile(0, 0)

        assert state.player_capital == 900
        assert state.running is False
        assert state.speed == SpeedType.VERY_FAST
        assert state.elapsed_game_time == pytest.approx(32.0)
        assert state.tick_count == 9
        assert state.formatted_game_time == "Day 1  08:32"
        assert tile is not None
        assert tile.has_road is True
        assert isinstance(tile.occupant, Plain)

    def test_from_dict_restores_stop_inventory_target_and_registry(self):
        game_map = _make_map(width=2, height=1)
        city = CityData(x=0, y=0, rows=1, cols=1, name="Ankara", population=900)
        game_map._cities.append(city)

        tile = game_map.get_tile(1, 0)
        assert tile is not None
        tile.has_road = True

        stop = Stop(1, 0, 32, 32)
        stop.add_cargo("rice", 2.5)
        stop.set_neighbour_object(city)
        tile.set_content(stop)

        state = GameState(game_map=game_map)
        state.add_stop(stop)

        loaded = GameState.from_dict(state.to_dict())
        loaded_tile = loaded.game_map.get_tile(1, 0)

        assert loaded_tile is not None
        loaded_stop = loaded_tile.occupant
        assert isinstance(loaded_stop, Stop)
        assert loaded_stop.inventory == {"rice": 2.5}
        assert loaded.stops == [loaded_stop]
        assert loaded_stop.get_neighbour_object() is loaded.game_map.cities[0]

    def test_place_road_success(self):
        game_map = _make_flat_map()
        game_state = GameState(game_map=game_map, player_capital=250)

        result = game_state.place_road(3, 3)
        tile = game_map.get_tile(3, 3)

        assert result is PlaceRoadResult.SUCCESS
        assert tile is not None
        assert tile.has_road is True
        assert game_state.player_capital == 150
        assert game_state.built_roads == [[3, 3]]

    def test_place_road_rejects_occupied_tile(self):
        game_map = _make_flat_map()
        tile = game_map.get_tile(3, 3)
        assert tile is not None
        tile.set_content(DummyFacility(3, 3))

        game_state = GameState(game_map=game_map, player_capital=250)

        result = game_state.place_road(3, 3)

        assert result is PlaceRoadResult.TILE_OCCUPIED
        assert tile.has_road is False
        assert game_state.player_capital == 250

    def test_place_road_rejects_steep_terrain(self):
        game_map = _make_flat_map(tile_height=0.0)
        tile = game_map.get_tile(3, 3)
        assert tile is not None
        tile.height = 3.0

        game_state = GameState(game_map=game_map, player_capital=250)

        result = game_state.place_road(3, 3)

        assert result is PlaceRoadResult.TERRAIN_TOO_STEEP
        assert tile.has_road is False
        assert game_state.player_capital == 250

    def test_place_road_rejects_insufficient_funds(self):
        game_map = _make_flat_map()
        game_state = GameState(game_map=game_map, player_capital=50)

        result = game_state.place_road(3, 3)
        tile = game_map.get_tile(3, 3)

        assert result is PlaceRoadResult.INSUFFICIENT_FUNDS
        assert tile is not None
        assert tile.has_road is False
        assert game_state.player_capital == 50
