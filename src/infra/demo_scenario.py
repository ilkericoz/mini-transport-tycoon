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

from src.core.map import FacilityData, Map

DEMO_SEED = 42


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
