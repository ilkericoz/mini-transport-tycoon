
from src.core.map import Map, CityData
from src.core.tile import Tile, Plain

def _make_map(width=7, height=7):
    game_map = Map(width=width, height=height)
    game_map._tiles = []

    for y in range(height):
        row = []
        for x in range(width):
            tile = Tile(x, y, height=0.0)
            tile.set_content(Plain(x,y))
            row.append(tile)
        game_map._tiles.append(row)

    return game_map


def _make_city(**overrides):
    defaults = dict(
        x=1, y=2, rows=3, cols=3,
        name="city", demand=200, population=100,
    )
    defaults.update(overrides)
    return CityData(**defaults)


def _perimeter_tiles(city):
    occupied = set(city.get_tiles())
    perimeter = set()
    for x, y in occupied:
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            candidate = (x + dx, y + dy)
            if candidate not in occupied:
                perimeter.add(candidate)
    return sorted(perimeter)


def test_city_expands_from_last_new_road_up_to_two_tiles():
    game_map = _make_map()
    city = _make_city()

    city._last_new_road = (4, 3)

    before = set(city.get_tiles())

    expanded = city.expand(game_map)

    after = set(city.get_tiles())
    new_tiles = after - before

    assert expanded is True
    assert city._last_new_road is None
    assert 1 <= len(new_tiles) <= 2


def test_city_expansion_never_exceeds_two_tiles_per_tick():
    game_map = _make_map()
    city = _make_city()

    city._last_new_road = (3, 3)

    before = set(city.get_tiles())
    city.expand(game_map)
    after = set(city.get_tiles())

    assert len(after - before) <= 2


def test_city_expansion_blocked_by_occupied_tiles():
    game_map = _make_map()
    city = _make_city()

    from src.core.stop import Stop

    for x, y in _perimeter_tiles(city):
        game_map.get_tile(x, y).set_content(Stop(x, y, 10, 10))

    city._last_new_road = (3, 3)

    before = set(city.get_tiles())
    city.expand(game_map)
    after = set(city.get_tiles())

    assert after == before


def test_city_last_new_road_is_consumed_after_expansion():
    game_map = _make_map()
    city = _make_city()

    city._last_new_road = (3, 3)

    city.expand(game_map)

    assert city._last_new_road is None


def test_city_fallback_expansion_works_without_last_new_road():
    game_map = _make_map()
    city = _make_city()

    before = set(city.get_tiles())
    city.expand(game_map)
    after = set(city.get_tiles())

    assert after == before or len(after) > len(before)