"""Tests for ui.map_renderer road mask and sprite variant selection."""

import pytest

from src.core.map import Map
from src.core.tile import Tile
from src.ui.map_renderer import MapRenderer


class DummySpriteManager:
    def get_sprite(self, entity_name: str, row: int, col: int):
        return None


def make_map(width: int, height: int, roads: set[tuple[int, int]]) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=0.0) for x in range(width)]
        for y in range(height)
    ]

    for x, y in roads:
        game_map.get_tile(x, y).has_road = True

    return game_map


def test_get_road_mask_uses_cardinal_neighbors():
    game_map = make_map(
        3,
        3,
        {
            (1, 1),
            (1, 0),
            (2, 1),
            (1, 2),
            (0, 1),
        },
    )
    renderer = MapRenderer(game_map, DummySpriteManager())

    assert renderer._get_road_mask(1, 1) == (
        MapRenderer.ROAD_UP
        | MapRenderer.ROAD_RIGHT
        | MapRenderer.ROAD_DOWN
        | MapRenderer.ROAD_LEFT
    )


def test_get_road_mask_ignores_diagonal_tiles():
    game_map = make_map(2, 2, {(0, 0), (1, 1)})
    renderer = MapRenderer(game_map, DummySpriteManager())

    assert renderer._get_road_mask(0, 0) == 0


def test_get_road_mask_handles_map_edges():
    game_map = make_map(2, 2, {(0, 0), (1, 0)})
    renderer = MapRenderer(game_map, DummySpriteManager())

    assert renderer._get_road_mask(0, 0) == MapRenderer.ROAD_RIGHT


@pytest.mark.parametrize(
    ("mask", "expected"),
    [
        (0, (0, 0, 0)),
        (MapRenderer.ROAD_LEFT | MapRenderer.ROAD_RIGHT, (0, 0, 0)),
        (MapRenderer.ROAD_UP | MapRenderer.ROAD_DOWN, (0, 1, 0)),
        (MapRenderer.ROAD_UP | MapRenderer.ROAD_RIGHT, (0, 2, 0)),
        (MapRenderer.ROAD_RIGHT | MapRenderer.ROAD_DOWN, (0, 2, 270)),
        (
            MapRenderer.ROAD_UP | MapRenderer.ROAD_RIGHT | MapRenderer.ROAD_DOWN,
            (1, 2, 0),
        ),
        (
            MapRenderer.ROAD_RIGHT | MapRenderer.ROAD_DOWN | MapRenderer.ROAD_LEFT,
            (1, 2, 270),
        ),
        (
            MapRenderer.ROAD_UP
            | MapRenderer.ROAD_RIGHT
            | MapRenderer.ROAD_DOWN
            | MapRenderer.ROAD_LEFT,
            (1, 3, 0),
        ),
    ],
)
def test_get_road_sprite_variant_returns_expected_frame(mask, expected):
    renderer = MapRenderer(make_map(1, 1, set()), DummySpriteManager())

    assert renderer._get_road_sprite_variant(mask) == expected
