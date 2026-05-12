from __future__ import annotations

from collections import deque
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.map import Map

from src.core.stop import CARGO_CLASS_TO_KEY, Stop
from src.core.map import CityData

MINIMUM_STOPS = 2
BFS_DIRECTIONS = ((0,1), (0,-1), (1,0), (-1,0))

class Route:
    """A circular route connecting an ordered list of stops.

    The route stores the stop sequence and the full tile-level path
    (list of (x, y) waypoints along road tiles) between consecutive stops.
    """

    _next_id: int = 1

    def __init__(self, stops: list[Stop], game_map: Map | None = None, loop: bool = True) -> None:
        """Assign a unique id, store stops, and compute BFS path segments if map is given."""
        self.id: int = Route._next_id
        Route._next_id += 1

        self.stops: list[Stop] = list(stops)
        self.loop: bool = loop
        self.current_index: int = 0
        self._game_map: Map | None = game_map
        self._path_segments: list[list[tuple[int, int]]] = []
        self._full_path: list[tuple[int, int]] = []

        if game_map is not None and len(self.stops) >= MINIMUM_STOPS:
            self._build_paths(game_map)

    # ── path building ───────────────────────────────────────────

    def _normalize_index(self, index: int | None) -> int:
        if not self.stops:
            return 0
        if index is None:
            index = self.current_index
        return max(0, min(int(index), len(self.stops) - 1))

    def _build_paths(self, game_map: Map) -> None:
        """Compute road-tile paths between consecutive stops."""
        self._game_map = game_map
        self._path_segments = []
        self._full_path = []

        pairs = list(zip(self.stops, self.stops[1:]))
        if self.loop and len(self.stops) >= MINIMUM_STOPS:
            pairs.append((self.stops[-1], self.stops[0]))

        for src, dst in pairs:
            segment = find_road_path(game_map, (src.x, src.y), (dst.x, dst.y))
            self._path_segments.append(segment)
            # Avoid duplicating the junction tile between segments
            if self._full_path and segment:
                self._full_path.extend(segment[1:])
            else:
                self._full_path.extend(segment)

    def rebuild_paths(self, game_map: Map) -> None:
        """Re-compute all path segments (call after map changes)."""
        self._build_paths(game_map)

    # ── stop traversal (used by Vehicle.travel) ──────────────────

    def get_current_stop(self, index: int | None = None) -> Stop | None:
        """Return the stop at the given (or current) route index."""
        if not self.stops:
            return None
        return self.stops[self._normalize_index(index)]

    def get_next_stop(self, index: int | None = None) -> Stop | None:
        """Return the stop after the given (or current) index, wrapping for loop routes."""
        if len(self.stops) < MINIMUM_STOPS:
            return None
        current_index = self._normalize_index(index)
        if current_index + 1 < len(self.stops):
            return self.stops[current_index + 1]
        return self.stops[0] if self.loop else None

    def advance(self) -> None:
        """Move the route's current index forward by one stop."""
        self.current_index = self.advance_index(self.current_index)

    def advance_index(self, index: int) -> int:
        """Return the next index after the given one, wrapping if looping."""
        if not self.stops:
            return 0
        current_index = self._normalize_index(index)
        if current_index + 1 < len(self.stops):
            return current_index + 1
        return 0 if self.loop else current_index

    def get_current_segment(self, index: int | None = None) -> list[tuple[int, int]]:
        """Return the road-tile waypoints for the leg to the next stop."""
        if not self._path_segments:
            return []
        current_index = self._normalize_index(index)
        if 0 <= current_index < len(self._path_segments):
            return self._path_segments[current_index]
        return []

    # ── queries ─────────────────────────────────────────────────

    @property
    def path_segments(self) -> list[list[tuple[int, int]]]:
        """Per-leg road-tile waypoint lists (one list per stop-to-stop leg)."""
        return self._path_segments

    @property
    def full_path(self) -> list[tuple[int, int]]:
        """Concatenated road-tile waypoints for the entire route."""
        return self._full_path

    @property
    def is_valid(self) -> bool:
        """A route is valid when it has 2+ stops and all segments are connected."""
        if len(self.stops) < MINIMUM_STOPS:
            return False
        return all(len(seg) > 0 for seg in self._path_segments)

    def add_stop(self, stop: Stop, game_map: Map) -> None:
        """Append a stop to the route and rebuild road paths."""
        self.stops.append(stop)
        if len(self.stops) >= MINIMUM_STOPS:
            self._build_paths(game_map)

    def remove_stop(self, index: int, game_map: Map) -> None:
        """Remove the stop at the given index and rebuild road paths."""
        if 0 <= index < len(self.stops):
            self.stops.pop(index)
            if len(self.stops) >= MINIMUM_STOPS:
                self._build_paths(game_map)
            else:
                self._path_segments = []
                self._full_path = []
                self.current_index = 0

    def replace_stops(self, stops: list[Stop], game_map: Map | None) -> None:
        """Replace the entire stop list and rebuild road paths."""
        self.stops = list(stops)
        self._game_map = game_map
        if not self.stops:
            self.current_index = 0
            self._path_segments = []
            self._full_path = []
            return

        self.current_index = min(self.current_index, len(self.stops) - 1)
        if game_map is not None and len(self.stops) >= MINIMUM_STOPS:
            self._build_paths(game_map)
        else:
            self._path_segments = []
            self._full_path = []

    def is_cargo_compatible(self, cargo_class: type) -> bool:
        return RouteValidator.accepts_cargo(self, cargo_class)

    def __repr__(self) -> str:
        """Return a debug string with route id, stop positions, and validity."""
        stop_names = [f"({s.x},{s.y})" for s in self.stops]
        return f"Route(id={self.id}, stops={stop_names}, valid={self.is_valid})"


# ── pathfinding (BFS on road tiles) ────────────────────────────

def find_road_path(
    game_map: Map,
    start: tuple[int, int],
    goal: tuple[int, int],
) -> list[tuple[int, int]]:
    """BFS shortest path from *start* to *goal* along road tiles.

    Stops sit on road tiles, so both start and goal must be road tiles
    (or tiles with a stop occupant). Returns an empty list when no path
    exists.
    """
    if start == goal:
        return [start]

    visited: set[tuple[int, int]] = {start}
    parent: dict[tuple[int, int], tuple[int, int]] = {}
    queue: deque[tuple[int, int]] = deque([start])

    while queue:
        cx, cy = queue.popleft()

        for dx, dy in BFS_DIRECTIONS:
            nx, ny = cx + dx, cy + dy
            if (nx, ny) in visited:
                continue
            tile = game_map.get_tile(nx, ny)
            if tile is None:
                continue
            # Allow traversal on road tiles or tiles that host a stop
            if not tile.has_road and not _is_stop_tile(tile):
                continue

            visited.add((nx, ny))
            parent[(nx, ny)] = (cx, cy)

            if (nx, ny) == goal:
                return _reconstruct(parent, start, goal)

            queue.append((nx, ny))

    return []  # no path


def _is_stop_tile(tile) -> bool:
    """Check whether a tile's occupant is a Stop."""
    return isinstance(tile.occupant, Stop)


def _reconstruct(
    parent: dict[tuple[int, int], tuple[int, int]],
    start: tuple[int, int],
    goal: tuple[int, int],
) -> list[tuple[int, int]]:
    """Walk parent pointers from goal back to start and return the path."""
    path = [goal]
    current = goal
    while current != start:
        current = parent[current]
        path.append(current)
    path.reverse()
    return path


class RouteValidator:
    @staticmethod
    def accepts_cargo(route: "Route", cargo_class: type) -> bool:
        """Whether any stop on specified route can source or sink ``cargo_class``.

        Returns True for unknown cargo classes or when no stop has a
        neighbour yet, so callers only reject cases where we can positively
        prove no stop handles the cargo (e.g., a rice truck on a passenger
        route).
        """

        key = CARGO_CLASS_TO_KEY.get(cargo_class)
        if key is None:
            return True

        neighbours = [
            stop.get_neighbour_object()
            for stop in route.stops
            if stop.get_neighbour_object() is not None
        ]

        if not neighbours:
            return True

        for target in neighbours:
            if key == "passenger":
                if isinstance(target, CityData):
                    return True
            else:
                if callable(getattr(target, "produces", None)) and key in target.produces():
                    return True
                if callable(getattr(target, "consumes", None)) and key in target.consumes():
                    return True

        return False
    
    # ── validation helper ──────────────────────────────────────────
    @staticmethod
    def validate(stops: list[Stop], game_map: Map) -> tuple[bool, str]:
        """Check whether a set of stops can form a valid route.

        Returns (ok, message).
        """
        if len(stops) < MINIMUM_STOPS:
            return False, "A route needs at least 2 stops"

        for i, (a, b) in enumerate(zip(stops, stops[1:])):
            path = find_road_path(game_map, (a.x, a.y), (b.x, b.y))
            if not path:
                return False, f"No road connection between stop {i+1} and stop {i+2}"

        path = find_road_path(game_map, (stops[-1].x, stops[-1].y),
                                         (stops[0].x, stops[0].y))
        if not path:
            return False, "No road connection to close the loop"

        return True, "OK"