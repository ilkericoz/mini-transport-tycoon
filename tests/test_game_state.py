"""Tests for core.game_state."""

import pytest

from src.core.SpeedType import SpeedType
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Plain, Tile


def _make_map(width: int = 3, height: int = 2) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=float(x + y)) for x in range(width)]
        for y in range(height)
    ]
    return game_map


class RecordingVehicle:
    def __init__(self) -> None:
        self.travel_calls: list[float] = []

    def travel(self, game_speed: float = 1) -> bool:
        self.travel_calls.append(game_speed)
        return True


class TestGameState:
    def test_defaults(self):
        state = GameState()
        assert state.player_capital == 0
        assert state.speed == SpeedType.NORMAL
        assert state.running is True
        assert state.is_over is False
        assert state.game_map.width == 0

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
        )

        payload = state.to_dict()

        assert payload["player_capital"] == 1250
        assert payload["built_roads"] == [[1, 1]]
        assert payload["speed"] == "NORMAL"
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
        assert tile is not None
        assert tile.has_road is True
        assert isinstance(tile.occupant, Plain)
