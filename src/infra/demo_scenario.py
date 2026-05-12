"""Demo scenario — a pre-configured multi-route starter network.

Used by the main-menu "Play Demo" button so the player can watch the
full economy loop (farm→city rice, mine→steel_mill iron, steel_mill→city
steel) without building everything from scratch. Not part of the
base-spec gameplay; it's a dev/testability aid that doubles as a
presentation-ready scenario.

Tuning: edit ROUTES_CONFIG to add, remove, or resize routes. Each entry
describes one loop — source entity → target entity, which truck variant
runs it, how many trucks, and an initial cargo seed so the first trip
isn't empty. `source`/`target` is a facility_type ("farm", "mine",
"steel_mill") or the literal "city".
"""

from __future__ import annotations

from dataclasses import dataclass

from src.core.action_stop_result import ActionStopResult
from src.core.game_state import GameState
from src.core.heavy_goods import HeavyGoods
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.map import CityData, FacilityData, Map
from src.core.place_road_result import PlaceRoadResult
from src.core.speed_type import SpeedType
from src.core.terrain import Terrain
from src.ui.game_window import GameWindow

DEMO_SEED = 42


@dataclass
class RouteSpec:
    """Descriptor for a pre-defined demo route (source, target, truck type, cargo)."""

    source: str                       # "farm" / "mine" / "steel_mill" / "city"
    target: str                       # same
    truck: HeavyGoodsType
    cargo_key: str                    # "rice" / "iron_ore" / "steel"
    truck_count: int = 1
    seed_cargo: float = 0.0           # pre-stocked at the source stop


# Edit this list to reshape the demo network.
ROUTES_CONFIG: list[RouteSpec] = [
    RouteSpec("farm",       "city",       HeavyGoodsType.RICE_SMALL,  "rice",     truck_count=2, seed_cargo=250.0),
    RouteSpec("mine",       "steel_mill", HeavyGoodsType.IRON_SMALL,  "iron_ore", truck_count=2, seed_cargo=300.0),
    RouteSpec("steel_mill", "city",       HeavyGoodsType.STEEL_SMALL, "steel",    truck_count=1, seed_cargo=120.0),
]


def build_demo_scenario(game) -> tuple[bool, str]:
    """Re-initialize `game` with a ready-to-play multi-route network.

    Returns (ok, message). On failure the map is still usable — the
    regeneration already happened — but some or all routes may be missing.
    """
    _reinit_world(game)

    if not game._map.cities or not game._map.facilities:
        return False, "Demo: map is missing cities or facilities"

    used_cities: set[int] = set()
    built = 0

    for spec in ROUTES_CONFIG:
        ok, err = _build_route(game, spec, used_cities)
        if not ok:
            return False, err
        built += 1

    game._game_state.pause()
    game._window.set_speed(SpeedType.PAUSE)

    return True, f"Demo ready: {built} routes running. Press NORMAL to start."


def _build_route(game, spec: RouteSpec, used_cities: set[int]) -> tuple[bool, str]:
    source = _resolve_entity(game._map, spec.source, used_cities, near=None)
    if source is None:
        return False, f"Demo: no {spec.source} for route"

    target = _resolve_entity(game._map, spec.target, used_cities, near=source)
    if target is None:
        return False, f"Demo: no {spec.target} for route"

    src_tile = _pick_adjacent_empty_tile(game._map, source, toward=_center(target))
    dst_tile = _pick_adjacent_empty_tile(game._map, target, toward=_center(source))
    if src_tile is None or dst_tile is None:
        return False, f"Demo: no adjacent tile for {spec.source}→{spec.target}"

    path = _l_path(src_tile, dst_tile)
    _flatten_path(game._map, path)

    for x, y in path:
        result = game._game_state.place_road(x, y)
        if result not in (PlaceRoadResult.SUCCESS, PlaceRoadResult.TILE_OCCUPIED):
            return False, f"Demo: road failed at ({x},{y}): {result.value}"

    src_res = game._game_state.place_stop(*src_tile)
    if src_res != ActionStopResult.SUCCESS:
        return False, f"Demo: source stop failed ({src_res.value})"
    dst_res = game._game_state.place_stop(*dst_tile)
    if dst_res != ActionStopResult.SUCCESS:
        return False, f"Demo: target stop failed ({dst_res.value})"

    stops = game._game_state.stops
    src_stop, dst_stop = stops[-2], stops[-1]

    route, msg = game._game_state.create_route([src_stop, dst_stop])
    if route is None:
        return False, f"Demo: route failed ({msg})"

    if spec.seed_cargo > 0:
        src_stop.add_cargo(spec.cargo_key, spec.seed_cargo)

    for _ in range(spec.truck_count):
        truck = HeavyGoods(
            direction=0,
            current_position=src_tile,
            vehicle_type=spec.truck,
        )
        bought, reason = game._game_state.purchase_vehicle(truck)
        if not bought:
            return False, f"Demo: can't buy {spec.truck.name} ({reason})"
        game._game_state.assign_vehicle_to_route(truck, route)
        src_stop.load_vehicle(truck)

    # Steel mills need iron_ore in storage before they produce steel, so
    # seed a buffer for any route whose source is a steel mill — otherwise
    # the steel→city leg stays empty until the feeder iron route catches up.
    if isinstance(source, FacilityData) and source.facility_type == "steel_mill":
        source.storage["iron_ore"] = source.storage.get("iron_ore", 0.0) + 20.0
        source.storage["steel"] = source.storage.get("steel", 0.0) + 10.0

    return True, ""


def _reinit_world(game) -> None:
    windowed_size = game._window._windowed_size if game._window else None
    game._map = Map(width=game.MAP_WIDTH, height=game.MAP_HEIGHT)
    game._map.generate(seed=DEMO_SEED)
    game._game_state = GameState(game_map=game._map)
    game._terrain = Terrain(game._map)
    game._window = GameWindow(game._map, game._terrain, game._game_state)
    game._window._windowed_size = windowed_size
    game.current_save_path = None


def _resolve_entity(game_map: Map, kind: str, used_cities: set[int], near):
    """Pick an entity of `kind`. Cities round-robin via `used_cities`;
    facilities pick the nearest matching `facility_type` to `near`."""
    if kind == "city":
        pool = list(game_map.cities)
        candidates = [c for c in pool if id(c) not in used_cities] or pool
    else:
        candidates = [f for f in game_map.facilities if f.facility_type == kind]

    if not candidates:
        return None

    if near is not None:
        candidates.sort(key=lambda e: _manhattan(e, near))

    chosen = candidates[0]
    if isinstance(chosen, CityData):
        used_cities.add(id(chosen))
    return chosen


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
