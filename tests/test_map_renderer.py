"""Tests for ui.map_renderer road mask and sprite variant selection."""

import pygame
import pytest

from src.core.map import Map
from src.core.tile import Tile
from src.ui.camera import Camera
from src.ui.game_mode import GameMode
from src.ui.map_renderer import MapRenderer


class DummySpriteManager:
    def get_sprite(self, entity_name: str, row: int, col: int):
        return None


class SolidRoadSpriteManager(DummySpriteManager):
    def __init__(self, color: tuple[int, int, int] = (120, 120, 120)) -> None:
        self._road_sprite = pygame.Surface((48, 48), pygame.SRCALPHA)
        self._road_sprite.fill(color)

    def get_sprite(self, entity_name: str, row: int, col: int):
        if entity_name == "roads":
            return self._road_sprite
        return None


def make_map(
    width: int,
    height: int,
    roads: set[tuple[int, int]],
    heights: dict[tuple[int, int], float] | None = None,
) -> Map:
    height_map = heights or {}
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=height_map.get((x, y), 0.0)) for x in range(width)]
        for y in range(height)
    ]

    for x, y in roads:
        game_map.get_tile(x, y).has_road = True

    return game_map


def make_camera(width: int, height: int) -> Camera:
    tile_size = MapRenderer.TILE_SIZE
    return Camera(
        map_width_px=width * tile_size,
        map_height_px=height * tile_size,
        screen_width=width * tile_size,
        screen_height=height * tile_size,
    )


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


def test_get_tile_overlay_key_marks_buildable_tiles_in_road_build_mode():
    game_map = make_map(2, 1, {(1, 0)})
    renderer = MapRenderer(game_map, DummySpriteManager())

    valid_tile = game_map.get_tile(0, 0)
    invalid_tile = game_map.get_tile(1, 0)

    assert valid_tile is not None
    assert invalid_tile is not None
    assert (
        renderer._get_tile_overlay_key(valid_tile, GameMode.ROAD_BUILD)
        == MapRenderer.ROAD_BUILD_VALID_OVERLAY
    )
    assert (
        renderer._get_tile_overlay_key(invalid_tile, GameMode.ROAD_BUILD)
        == MapRenderer.ROAD_BUILD_INVALID_OVERLAY
    )


@pytest.mark.parametrize(
    ("center_height", "neighbor_height", "expected"),
    [
        (2.0, 2.0, MapRenderer.TERRAFORM_BOTH_OVERLAY),
        (0.0, 2.0, MapRenderer.TERRAFORM_RAISE_OVERLAY),
        (2.0, 0.0, MapRenderer.TERRAFORM_LOWER_OVERLAY),
    ],
)
def test_get_tile_overlay_key_marks_terraform_actions(
    center_height: float,
    neighbor_height: float,
    expected: str,
):
    game_map = make_map(
        3,
        3,
        set(),
        heights={
            (0, 0): neighbor_height,
            (1, 0): neighbor_height,
            (2, 0): neighbor_height,
            (0, 1): neighbor_height,
            (1, 1): center_height,
            (2, 1): neighbor_height,
            (0, 2): neighbor_height,
            (1, 2): neighbor_height,
            (2, 2): neighbor_height,
        },
    )
    renderer = MapRenderer(game_map, DummySpriteManager())
    center_tile = game_map.get_tile(1, 1)

    assert center_tile is not None
    assert renderer._get_tile_overlay_key(center_tile, GameMode.TERRAFORM) == expected


def test_get_tile_overlay_key_marks_blocked_terraform_tiles():
    game_map = make_map(1, 1, {(0, 0)}, heights={(0, 0): 1.0})
    renderer = MapRenderer(game_map, DummySpriteManager())
    tile = game_map.get_tile(0, 0)

    assert tile is not None
    assert (
        renderer._get_tile_overlay_key(tile, GameMode.TERRAFORM)
        == MapRenderer.TERRAFORM_BLOCKED_OVERLAY
    )


def test_get_overlay_surface_splits_raise_and_lower_guides():
    renderer = MapRenderer(make_map(1, 1, set()), DummySpriteManager())
    overlay = renderer._get_overlay_surface(MapRenderer.TERRAFORM_BOTH_OVERLAY)
    ts = MapRenderer.TILE_SIZE

    top = overlay.get_at((ts // 2, ts // 4))
    bottom = overlay.get_at((ts // 2, (ts * 3) // 4))

    assert top.g > top.b
    assert bottom.b > bottom.g


def test_get_contour_color_darkens_as_height_difference_grows():
    renderer = MapRenderer(make_map(1, 1, set()), DummySpriteManager())

    gentle = renderer._get_contour_color(2, 3)
    steep = renderer._get_contour_color(2, 5)

    assert sum(steep) < sum(gentle)


def test_render_draws_darker_contour_between_different_heights():
    flat_map = make_map(2, 1, set(), heights={(0, 0): 1.0, (1, 0): 1.0})
    slope_map = make_map(2, 1, set(), heights={(0, 0): 1.0, (1, 0): 4.0})
    camera = make_camera(2, 1)
    ts = MapRenderer.TILE_SIZE

    flat_surface = pygame.Surface((ts * 2, ts))
    slope_surface = pygame.Surface((ts * 2, ts))

    MapRenderer(flat_map, DummySpriteManager()).render(flat_surface, camera, GameMode.NORMAL)
    MapRenderer(slope_map, DummySpriteManager()).render(
        slope_surface,
        camera,
        GameMode.NORMAL,
    )

    flat_boundary = flat_surface.get_at((ts - 1, ts // 2))
    slope_boundary = slope_surface.get_at((ts - 1, ts // 2))

    assert sum(slope_boundary[:3]) < sum(flat_boundary[:3])


def test_render_applies_road_build_overlay_above_road_sprites():
    game_map = make_map(1, 1, {(0, 0)})
    camera = make_camera(1, 1)
    ts = MapRenderer.TILE_SIZE
    renderer = MapRenderer(game_map, SolidRoadSpriteManager())

    normal_surface = pygame.Surface((ts, ts))
    build_surface = pygame.Surface((ts, ts))

    renderer.render(normal_surface, camera, GameMode.NORMAL)
    renderer.render(build_surface, camera, GameMode.ROAD_BUILD)

    normal_pixel = normal_surface.get_at((ts // 2, ts // 2))
    build_pixel = build_surface.get_at((ts // 2, ts // 2))

    assert build_pixel.r > normal_pixel.r
    assert build_pixel.g < normal_pixel.g
