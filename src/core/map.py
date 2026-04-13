"""Map — the 2D grid of tiles."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import ClassVar, Iterator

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

    PASSENGER_RATE: ClassVar[float] = 0.5   # passengers generated per production tick per 100 pop
    MAX_PASSENGERS: ClassVar[float] = 20.0  # cap per tick

    def generate_passengers(self) -> float:
        """Return how many passengers this city produces this production tick."""
        if self.population <= 0:
            return 0.0
        return min(self.population / 100.0 * self.PASSENGER_RATE, self.MAX_PASSENGERS)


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
    storage: dict = field(default_factory=dict)  # cargo_type (str) -> float

    MAX_STORAGE: ClassVar[int] = 20
    _PRODUCTION: ClassVar[dict] = {
        "farm": {"rice": 1.0},
        "mine": {"iron_ore": 1.0},
        "steel_mill": {"steel": 1.0},
    }
    _CONSUMES: ClassVar[dict] = {
        "steel_mill": {"iron_ore": 2.0},
    }

    def produce(self) -> None:
        """Run one production tick: consume inputs (if any) and output goods."""
        ft = self.facility_type
        for mat, amt in self._CONSUMES.get(ft, {}).items():
            if self.storage.get(mat, 0) < amt:
                return  # not enough input material
        for mat, amt in self._CONSUMES.get(ft, {}).items():
            self.storage[mat] = self.storage.get(mat, 0) - amt
        for mat, amt in self._PRODUCTION.get(ft, {}).items():
            current = self.storage.get(mat, 0)
            self.storage[mat] = min(current + amt, self.MAX_STORAGE)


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
