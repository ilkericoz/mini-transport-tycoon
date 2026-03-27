"""Map — the 2D grid of tiles."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator

from src.core.tile import Tile


@dataclass
class CityData:
    """Lightweight placement data for a city (no sprites)."""
    x: int
    y: int
    rows: int
    cols: int
    name: str
    population: int = 0
    demand: int = 100


@dataclass
class FacilityData:
    """Lightweight placement data for a facility (no sprites)."""
    x: int
    y: int
    rows: int
    cols: int
    name: str
    facility_type: str  # e.g. "farm", "mine", "steel_mill"
    demand: int = 50


class Map:
    """
    A 2D grid of Tiles representing the game world.

    Tiles are stored as a flat list but accessed via (x, y) coordinates.
    """

    def __init__(self, width: int = 64, height: int = 64) -> None:
        self._width = width
        self._height = height
        self._tiles: list[list[Tile]] = []
        self._cities: list[CityData] = []
        self._facilities: list[FacilityData] = []

    # ── Properties ──────────────────────────────────────────────

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    @property
    def tiles(self) -> list[list[Tile]]:
        return self._tiles

    @property
    def cities(self) -> list[CityData]:
        return self._cities

    @property
    def facilities(self) -> list[FacilityData]:
        return self._facilities

    # ── Public methods ──────────────────────────────────────────

    def generate(self, seed: int | None = None) -> None:
        """Generate terrain using MapGenerator and populate the tile grid."""
        from src.core.map_generator import MapGenerator

        generator = MapGenerator(
            seed=seed,
            width=self._width,
            height=self._height,
        )
        self._tiles = generator.generate_terrain()
        generator.place_cities(self)
        generator.place_facilities(self)

    def get_tile(self, x: int, y: int) -> Tile | None:
        """
        Return the tile at grid position (x, y).
        Returns None if coordinates are out of bounds.
        """
        if not self.in_bounds(x, y):
            return None
        return self._tiles[y][x]

    def in_bounds(self, x: int, y: int) -> bool:
        """Check if (x, y) is within the map boundaries."""
        return 0 <= x < self._width and 0 <= y < self._height

    def get_neighbors(self, x: int, y: int) -> list[Tile]:
        """Return the 4 cardinal neighbors of tile (x, y)."""
        neighbors: list[Tile] = []
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            tile = self.get_tile(x + dx, y + dy)
            if tile is not None:
                neighbors.append(tile)
        return neighbors

    def __iter__(self) -> Iterator[Tile]:
        """Iterate over all tiles row by row."""
        for row in self._tiles:
            yield from row

    def __repr__(self) -> str:
        return f"Map({self._width}x{self._height}, {self._width * self._height} tiles)"
