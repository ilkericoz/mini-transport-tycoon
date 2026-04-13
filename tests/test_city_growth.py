"""Unit tests for city traffic-sensitive growth behavior."""

from unittest.mock import MagicMock, patch

from src.core.entities import Rice
from src.core.game_state import GameState
from src.core.map import Map
from src.core.map import CityData
from src.core.tile import Tile


def _make_mock_surface():
    surf = MagicMock()
    surf.get_size.return_value = (256, 256)
    surf.convert_alpha.return_value = surf
    sub = MagicMock()
    sub.get_height.return_value = 32
    sub.get_width.return_value = 32
    surf.subsurface.return_value = sub
    return surf


def _make_map(width=7, height=7):
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=0.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
def _make_city(_mock_load, **overrides):
    from src.core.City import City

    defaults = dict(
        x=2,
        y=2,
        frame_height=32,
        frame_width=32,
        name="city",
        rows_occupied=3,
        columns_occupied=3,
        demand=200,
        population=100,
    )
    defaults.update(overrides)
    return City(**defaults)


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
def _fill_perimeter_with_stops(_mock_load, game_map, city):
    from src.core.Stop import Stop

    for x, y in _perimeter_tiles(city):
        game_map.get_tile(x, y).set_content(Stop(x, y, 32, 32))


def _perimeter_tiles(city):
    occupied = set(city.get_tiles())
    perimeter = set()
    for x, y in occupied:
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            candidate = (x + dx, y + dy)
            if candidate not in occupied:
                perimeter.add(candidate)
    return sorted(perimeter)


def test_city_growth_increases_with_traffic_and_stalls_without_it():
    city_with_traffic = _make_city(population=100)
    city_without_traffic = _make_city(population=100)

    city_with_traffic.grow(traffic_level=1.0)
    city_without_traffic.grow(traffic_level=0.0)

    assert city_with_traffic._population == 101.0
    assert city_without_traffic._population == 100.0


def test_city_expands_into_adjacent_tile_when_traffic_exists():
    game_map = _make_map()
    city = _make_city()

    with patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface()):
        expanded = city.grow(traffic_level=1.0, game_map=game_map)

    assert expanded is True
    assert len(city.get_tiles()) == 10
    assert (3, 1) in city.get_tiles()
    assert city.is_road(3, 1) is True


def test_city_expansion_is_blocked_by_player_roads():
    game_map = _make_map()
    city = _make_city()
    for x, y in _perimeter_tiles(city):
        game_map.get_tile(x, y).has_road = True

    expanded = city.grow(traffic_level=1.0, game_map=game_map)

    assert expanded is False
    assert len(city.get_tiles()) == 9


def test_city_expansion_is_blocked_by_player_stops():
    game_map = _make_map()
    city = _make_city()
    _fill_perimeter_with_stops(game_map=game_map, city=city)

    expanded = city.grow(traffic_level=1.0, game_map=game_map)

    assert expanded is False
    assert len(city.get_tiles()) == 9


def test_tick_applies_slow_idle_growth_to_city_data():
    game_map = _make_map()
    city = CityData(x=2, y=2, rows=3, cols=3, name="Town", population=100, demand=200)
    game_map.cities.append(city)
    state = GameState(game_map=game_map)

    state.tick(GameState.PRODUCTION_INTERVAL)

    assert city.population > 100
    assert len(city.get_tiles()) == 9


def test_tick_expands_city_data_with_delivery_traffic():
    game_map = _make_map()
    city = CityData(x=2, y=2, rows=3, cols=3, name="Town", population=100, demand=200)
    game_map.cities.append(city)
    state = GameState(game_map=game_map)
    city.receive_cargo(Rice(10))

    state.tick(GameState.PRODUCTION_INTERVAL)

    assert len(city.get_tiles()) == 10
    assert (3, 1) in city.get_tiles()
    assert city.is_road(3, 1) is True


def test_tick_city_growth_scales_with_delivery_traffic():
    idle_map = _make_map()
    idle_city = CityData(x=2, y=2, rows=3, cols=3, name="Idle", population=100, demand=200)
    idle_map.cities.append(idle_city)
    idle_state = GameState(game_map=idle_map)

    traffic_map = _make_map()
    traffic_city = CityData(x=2, y=2, rows=3, cols=3, name="Busy", population=100, demand=200)
    traffic_map.cities.append(traffic_city)
    traffic_state = GameState(game_map=traffic_map)

    traffic_city.receive_cargo(Rice(10))
    traffic_population_before_tick = traffic_city.population

    idle_state.tick(GameState.PRODUCTION_INTERVAL)
    traffic_state.tick(GameState.PRODUCTION_INTERVAL)

    idle_growth = idle_city.population - 100
    traffic_growth = traffic_city.population - traffic_population_before_tick

    assert traffic_growth > idle_growth


def test_tick_city_data_expansion_is_blocked_by_player_roads():
    game_map = _make_map()
    city = CityData(x=2, y=2, rows=3, cols=3, name="Town", population=100, demand=200)
    game_map.cities.append(city)
    for x, y in _perimeter_tiles(city):
        game_map.get_tile(x, y).has_road = True

    state = GameState(game_map=game_map)
    city.receive_cargo(Rice(10))
    state.tick(GameState.PRODUCTION_INTERVAL)

    assert len(city.get_tiles()) == 9
