"""Focused edge-case coverage for `src.core.map_generator`."""

from __future__ import annotations

from src.core.map import Map
from src.core.map_generator import MapGenerator
from src.core.tile import Plain, Tile, TileContent


def _make_map(width: int = 4, height: int = 4) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = []
    for y in range(height):
        row = []
        for x in range(width):
            tile = Tile(x, y, height=1.0)
            tile.set_content(Plain(x, y))
            row.append(tile)
        game_map._tiles.append(row)
    return game_map


class DummyOccupant(TileContent):
    def __init__(self, x: int, y: int) -> None:
        super().__init__(x, y, name="dummy")


def test_map_generator_seed_property_and_area_buildability_edge_cases():
    generator = MapGenerator(seed=123, width=4, height=4)
    assert generator.seed == 123

    game_map = _make_map()
    assert generator._area_is_buildable(game_map, 3, 3, 2, 2) is False

    game_map = _make_map()
    game_map.get_tile(0, 0).has_road = True
    assert generator._area_is_buildable(game_map, 0, 0, 1, 1) is False

    game_map = _make_map()
    game_map.get_tile(1, 1).set_content(DummyOccupant(1, 1))
    assert generator._area_is_buildable(game_map, 1, 1, 1, 1) is False
