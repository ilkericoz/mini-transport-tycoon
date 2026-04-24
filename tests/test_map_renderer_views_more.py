"""Additional coverage for `src.ui.map_renderer` as part of the view layer."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pygame

from src.core.map import CityData, FacilityData, Map
from src.core.tile import Plain, Tile, TileContent
from src.core.vehicle_state import VehicleState
from src.ui.camera import Camera
from src.ui.game_mode import GameMode
from src.ui.map_renderer import MapRenderer
from tests.helpers import make_mock_surface


class DummySpriteManager:
    def __init__(self, sprites: dict[str, pygame.Surface] | None = None) -> None:
        self.sprites = sprites or {}

    def get_sprite(self, entity_name: str, row: int, col: int):
        return self.sprites.get(entity_name)


class DummyOccupant(TileContent):
    def __init__(self, x: int, y: int, name: str = "depot") -> None:
        super().__init__(x, y, name=name)
        self.sprite_x = 0
        self.sprite_y = 0


class DummyVehicleSprite:
    def __init__(self, surface: pygame.Surface) -> None:
        self.surface = surface
        self.calls: list[tuple[int, int]] = []

    def get(self, row: int, col: int) -> pygame.Surface:
        self.calls.append((row, col))
        return self.surface


def _make_map(width: int = 8, height: int = 8) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = []
    for y in range(height):
        row = []
        for x in range(width):
            tile = Tile(x, y, height=float((x + y) % 4))
            tile.set_content(Plain(x, y))
            row.append(tile)
        game_map._tiles.append(row)
    return game_map


def _make_camera(width: int, height: int) -> Camera:
    tile_size = MapRenderer.TILE_SIZE
    return Camera(
        map_width_px=width * tile_size,
        map_height_px=height * tile_size,
        screen_width=width * tile_size,
        screen_height=height * tile_size,
    )


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_stop(x: int, y: int, _mock_load=None):
    from src.core.stop import Stop

    return Stop(x, y, 32, 32)


def test_map_renderer_renders_stop_badges_and_vehicle_sprites_with_cache_and_cargo_bar():
    renderer = MapRenderer(_make_map(), DummySpriteManager())
    camera = _make_camera(4, 4)

    stop = _make_stop(1, 1)
    stop.add_cargo("passenger", 3.0)
    empty_stop = _make_stop(2, 2)
    far_stop = _make_stop(99, 99)
    far_stop.add_cargo("rice", 5.0)

    stop_surface = pygame.Surface((128, 128), pygame.SRCALPHA)
    renderer.render_stop_cargo(stop_surface, camera, [stop, empty_stop, far_stop])
    assert stop_surface.get_bounding_rect().width > 0

    sprite_surface = pygame.Surface((32, 32), pygame.SRCALPHA)
    sprite_surface.fill((255, 255, 255))
    sprite = DummyVehicleSprite(sprite_surface)
    vehicle = SimpleNamespace(
        _state=VehicleState.NORMAL,
        _current_position=(1.0, 1.0),
        _sprite=sprite,
        _sprite_col=0,
        _cargo=SimpleNamespace(amount=6.0),
        _capacity=10,
    )
    offscreen_vehicle = SimpleNamespace(
        _state=VehicleState.NORMAL,
        _current_position=(40.0, 40.0),
        _sprite=sprite,
        _sprite_col=1,
        _cargo=None,
        _capacity=10,
    )

    vehicle_surface = pygame.Surface((128, 128), pygame.SRCALPHA)
    renderer.render_vehicles(vehicle_surface, camera, [vehicle, offscreen_vehicle])
    renderer.render_vehicles(vehicle_surface, camera, [vehicle])

    assert renderer._vehicle_sprite_cache
    assert sprite.calls == [(0, 0)]
    assert vehicle_surface.get_bounding_rect().width > 0


def test_map_renderer_road_sprite_city_masks_and_font_caches_cover_rotation_and_missing_sprites():
    game_map = _make_map()
    game_map.get_tile(2, 1).has_road = True
    game_map.get_tile(1, 2).has_road = True
    city = CityData(x=1, y=1, rows=2, cols=2, name="Testopolis", population=200)
    game_map.cities.append(city)

    road_sprite = pygame.Surface((48, 48), pygame.SRCALPHA)
    renderer = MapRenderer(game_map, DummySpriteManager({"roads": road_sprite}))

    assert renderer._get_label_font() is renderer._get_label_font()
    assert renderer._get_small_font() is renderer._get_small_font()
    assert renderer._city_has_road(city, city.x, city.y) in {True, False}
    assert renderer._city_or_map_has_road(city, 2, 1) is True
    assert renderer._get_city_road_mask(city, city.x, city.y) >= 0

    rotated = renderer._get_road_sprite(MapRenderer.ROAD_RIGHT | MapRenderer.ROAD_DOWN)
    assert isinstance(rotated, pygame.Surface)
    assert renderer._get_road_sprite(MapRenderer.ROAD_RIGHT | MapRenderer.ROAD_DOWN) is rotated

    missing_renderer = MapRenderer(game_map, DummySpriteManager())
    assert missing_renderer._get_road_sprite(0) is None


def test_map_renderer_overlay_keys_and_surfaces_cover_build_demolish_select_and_unknown():
    renderer = MapRenderer(_make_map(), DummySpriteManager())

    stop_valid_tile = Tile(0, 0, height=1.0)
    stop_valid_tile.has_road = True
    stop_valid_tile.set_content(Plain(0, 0))

    stop_invalid_tile = Tile(1, 0, height=1.0)
    stop_invalid_tile.has_road = True
    stop_invalid_tile.set_content(DummyOccupant(1, 0))

    demolish_tile = Tile(2, 0, height=1.0)
    demolish_tile.set_content(_make_stop(2, 0))

    select_tile = Tile(3, 0, height=1.0)
    select_tile.set_content(DummyOccupant(3, 0))

    assert renderer._get_tile_overlay_key(stop_valid_tile, GameMode.STOP_PLACE) == "stop_valid"
    assert renderer._get_tile_overlay_key(stop_invalid_tile, GameMode.STOP_PLACE) == "stop_invalid"
    assert renderer._get_tile_overlay_key(demolish_tile, GameMode.DEMOLISH) == "demolish_target"
    assert renderer._get_tile_overlay_key(select_tile, GameMode.SELECT) == "select_entity"

    for key in ("stop_valid", "stop_invalid", "demolish_target", "select_entity", "unknown_overlay"):
        overlay = renderer._get_overlay_surface(key)
        assert isinstance(overlay, pygame.Surface)
        assert renderer._get_overlay_surface(key) is overlay


def test_map_renderer_render_cities_uses_sprites_or_fallbacks_and_labels():
    game_map = _make_map()
    city = CityData(x=1, y=1, rows=2, cols=2, name="Riverside", population=180)
    game_map.cities.append(city)
    camera = _make_camera(game_map.width, game_map.height)
    surface = pygame.Surface((256, 256), pygame.SRCALPHA)

    city_sprite = pygame.Surface((32, 32), pygame.SRCALPHA)
    city_sprite.fill((120, 40, 40))
    road_sprite = pygame.Surface((32, 32), pygame.SRCALPHA)
    road_sprite.fill((60, 60, 60))
    renderer = MapRenderer(game_map, DummySpriteManager({"city": city_sprite, "roads": road_sprite}))
    renderer._render_cities(surface, camera)
    assert surface.get_bounding_rect().width > 0

    fallback_surface = pygame.Surface((256, 256), pygame.SRCALPHA)
    fallback_renderer = MapRenderer(game_map, DummySpriteManager())
    fallback_renderer._render_cities(fallback_surface, camera)
    assert fallback_surface.get_bounding_rect().width > 0


def test_map_renderer_render_facilities_and_helpers_cover_glow_progress_badges_and_icons():
    game_map = _make_map()
    steel_mill = FacilityData(x=2, y=2, rows=2, cols=2, name="Mill", facility_type="steel_mill")
    steel_mill.storage["iron_ore"] = 4.0
    steel_mill.storage["steel"] = 1.0
    steel_mill.pulse_timer = 0.3
    game_map.facilities.append(steel_mill)

    icon_surface = pygame.Surface((16, 16), pygame.SRCALPHA)
    icon_surface.fill((200, 200, 200))
    sprite_manager = DummySpriteManager(
        {
            "factory": pygame.Surface((48, 48), pygame.SRCALPHA),
            "steel_small": icon_surface,
            "iron_small": icon_surface,
        }
    )
    renderer = MapRenderer(
        game_map,
        sprite_manager,
        game_state=SimpleNamespace(
            production_cycle_progress=0.5,
            get_facility_output_waiting=lambda facility: 2.5,
        ),
    )
    camera = _make_camera(game_map.width, game_map.height)
    surface = pygame.Surface((256, 256), pygame.SRCALPHA)

    renderer._render_facilities(surface, camera)
    assert surface.get_bounding_rect().width > 0

    empty_strip_surface = pygame.Surface((32, 32), pygame.SRCALPHA)
    renderer._render_facility_goods_strip(
        empty_strip_surface,
        0,
        0,
        [],
        sign="+",
        bg_color=renderer.FACILITY_STRIP_OUTPUT_BG,
        border_color=renderer.FACILITY_STRIP_OUTPUT_BORDER,
    )
    assert empty_strip_surface.get_bounding_rect().width == 0

    fallback_icon_surface = pygame.Surface((32, 32), pygame.SRCALPHA)
    renderer._blit_cargo_icon(fallback_icon_surface, "unknown", 0, 0, 12)
    assert fallback_icon_surface.get_bounding_rect().width > 0

    assert renderer._get_cargo_icon("steel", 12) is renderer._get_cargo_icon("steel", 12)
    assert renderer._get_cargo_icon("missing", 12) is None
    assert renderer._facility_output_color("steel") == renderer.CARGO_KEY_COLORS["steel"]
    assert renderer._facility_output_waiting(steel_mill) == 2.5
    assert MapRenderer._format_amount_label(1.0, hide_one=True) == ""
    assert MapRenderer._format_amount_label(2.0) == "2"
    assert MapRenderer._format_amount_label(2.25) == "2.2"

    fallback_renderer = MapRenderer(game_map, DummySpriteManager())
    steel_mill.storage["steel"] = 3.0
    assert fallback_renderer._facility_output_waiting(steel_mill) == 3.0


def test_map_renderer_render_main_path_covers_tile_none_and_occupant_sprite_branches(monkeypatch):
    game_map = _make_map(width=3, height=3)
    game_map.get_tile(1, 1).set_content(DummyOccupant(1, 1, name="depot"))
    game_map.get_tile(0, 0).has_road = True

    sprite_surface = pygame.Surface((32, 32), pygame.SRCALPHA)
    sprite_surface.fill((255, 0, 0))
    renderer = MapRenderer(
        game_map,
        DummySpriteManager({"depot": sprite_surface, "roads": sprite_surface}),
    )
    camera = _make_camera(game_map.width, game_map.height)
    surface = pygame.Surface((96, 96), pygame.SRCALPHA)

    original_get_tile = game_map.get_tile

    def flaky_get_tile(x: int, y: int):
        if (x, y) == (0, 0):
            return None
        return original_get_tile(x, y)

    monkeypatch.setattr(game_map, "get_tile", flaky_get_tile)
    renderer.render(surface, camera, GameMode.NORMAL)
    assert surface.get_bounding_rect().width > 0
