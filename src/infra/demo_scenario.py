"""Demo scenario — a pre-configured farm→city rice delivery.

Used by the main-menu "Play Demo" button so the player can watch the
economy loop without building everything from scratch. Not part of the
base-spec gameplay; it's a dev/testability aid that doubles as a
presentation-ready scenario.

The setup picks a farm and its nearest city on a fixed-seed map, forces
a flat L-corridor between their edges, lays roads through the corridor,
places a stop at each end, and registers a circular route between the
two stops. The game starts paused so the player can read what's there.
"""

from __future__ import annotations

from src.core.action_stop_result import ActionStopResult
from src.core.game_state import GameState
from src.core.heavy_goods import HeavyGoods
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.map import FacilityData, Map
from src.core.place_road_result import PlaceRoadResult
from src.core.speed_type import SpeedType
from src.core.terrain import Terrain
from src.ui.game_window import GameWindow

DEMO_SEED = 42


def build_demo_scenario(game) -> tuple[bool, str]:
    """Re-initialize `game` with a ready-to-play farm→city route.

    Returns (ok, message). On failure the game is still usable — the
    map regeneration already happened — but the route won't exist.
    """
    _reinit_world(game)

    farm = _find_facility(game._map, "farm")
    if farm is None or not game._map.cities:
        return False, "Demo: map is missing a farm or city"

    city = min(game._map.cities, key=lambda c: _manhattan(farm, c))

    farm_tile = _pick_adjacent_empty_tile(game._map, farm, toward=_center(city))
    city_tile = _pick_adjacent_empty_tile(game._map, city, toward=_center(farm))
    if farm_tile is None or city_tile is None:
        return False, "Demo: no free tile next to farm or city"

    path = _l_path(farm_tile, city_tile)
    _flatten_path(game._map, path)

    for x, y in path:
        result = game._game_state.place_road(x, y)
        if result not in (PlaceRoadResult.SUCCESS, PlaceRoadResult.TILE_OCCUPIED):
            return False, f"Demo: road failed at ({x},{y}): {result.value}"

    farm_res = game._game_state.place_stop(*farm_tile)
    if farm_res != ActionStopResult.SUCCESS:
        return False, f"Demo: farm stop failed ({farm_res.value})"
    city_res = game._game_state.place_stop(*city_tile)
    if city_res != ActionStopResult.SUCCESS:
        return False, f"Demo: city stop failed ({city_res.value})"

    stops = list(game._game_state.stops)
    route, msg = game._game_state.create_route(stops)
    if route is None:
        return False, f"Demo: route failed ({msg})"

    # HeavyGoods derives cargo_type from vehicle_type.cargo_class since
    # #94, so RICE_SMALL already maps to Rice without passing cargo_type.
    truck = HeavyGoods(
        direction=0,
        current_position=farm_tile,
        vehicle_type=HeavyGoodsType.RICE_SMALL,
    )
    bought, _ = game._game_state.purchase_vehicle(truck)
    if bought:
        game._game_state.assign_vehicle_to_route(truck, route)
        # Pre-seed the farm stop and load on trip start so the first
        # leg is a real delivery, not an empty shake-down run.
        stops[0].add_cargo("rice", 5.0)
        stops[0].load_vehicle(truck)

    game._game_state.pause()
    game._window.set_speed(SpeedType.PAUSE)

    return True, f"Demo ready: {farm.name.title()} → {city.name} (rice). Press NORMAL to start."


def _reinit_world(game) -> None:
    windowed_size = game._window._windowed_size if game._window else None
    game._map = Map(width=game.MAP_WIDTH, height=game.MAP_HEIGHT)
    game._map.generate(seed=DEMO_SEED)
    game._game_state = GameState(game_map=game._map)
    game._terrain = Terrain(game._map)
    game._window = GameWindow(game._map, game._terrain, game._game_state)
    game._window._windowed_size = windowed_size
    game.current_save_path = None


def _find_facility(game_map: Map, facility_type: str) -> FacilityData | None:
    for f in game_map.facilities:
        if f.facility_type == facility_type:
            return f
    return None


def _center(entity) -> tuple[float, float]:
    return (entity.x + entity.cols / 2.0, entity.y + entity.rows / 2.0)


def _manhattan(a, b) -> float:
    ax, ay = _center(a)
    bx, by = _center(b)
    return abs(ax - bx) + abs(ay - by)


def _pick_adjacent_empty_tile(
    game_map: Map,
    entity,
    toward: tuple[float, float],
) -> tuple[int, int] | None:
    """Return an empty cardinal-neighbor tile of `entity`, preferring
    the side facing `toward`. Returns None if none are empty."""
    tx, ty = toward
    candidates: list[tuple[float, int, int]] = []
    for ex, ey in entity.get_tiles():
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = ex + dx, ey + dy
            tile = game_map.get_tile(nx, ny)
            if tile is None or not tile.is_empty():
                continue
            distance_to_target = abs(nx - tx) + abs(ny - ty)
            candidates.append((distance_to_target, nx, ny))
    if not candidates:
        return None
    candidates.sort()
    return candidates[0][1], candidates[0][2]


def _l_path(start: tuple[int, int], end: tuple[int, int]) -> list[tuple[int, int]]:
    """L-shaped path: horizontal first, then vertical. Inclusive."""
    sx, sy = start
    ex, ey = end
    x_step = 1 if ex >= sx else -1
    y_step = 1 if ey >= sy else -1
    path = [(x, sy) for x in range(sx, ex + x_step, x_step)]
    path.extend((ex, y) for y in range(sy + y_step, ey + y_step, y_step))
    return path


def _flatten_path(game_map: Map, path: list[tuple[int, int]]) -> None:
    """Force every tile in `path` (and its cardinal neighbors) to the
    median path height, bypassing the normal terraform rules. Demo
    setup only — not a player-accessible action."""
    heights = [
        game_map.get_tile(x, y).height
        for x, y in path
        if game_map.get_tile(x, y) is not None
    ]
    if not heights:
        return
    target = round(sum(heights) / len(heights))

    to_flatten: set[tuple[int, int]] = set()
    for x, y in path:
        to_flatten.add((x, y))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            to_flatten.add((x + dx, y + dy))

    for x, y in to_flatten:
        tile = game_map.get_tile(x, y)
        if tile is None or not tile.is_empty():
            continue
        tile.height = float(target)
