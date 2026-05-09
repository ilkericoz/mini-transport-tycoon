"""Tile and TileContent classes."""

from __future__ import annotations
from abc import ABC


class TileContent(ABC):
    """Abstract base for anything that can occupy a tile."""

    def __init__(self, x: int, y: int, name: str = "", height: float = 0.0) -> None:
        """Store grid position, content name, and height."""
        self._x = x
        self._y = y
        self._name = name
        self._height = height

    @property
    def x(self) -> int:
        """Grid column of this tile content."""
        return self._x

    @property
    def y(self) -> int:
        """Grid row of this tile content."""
        return self._y

    @property
    def name(self) -> str:
        """Identifier string for the content type (e.g. 'stop', 'plain')."""
        return self._name

    @property
    def height(self) -> float:
        """Terrain elevation at this position."""
        return self._height

    def get_position(self) -> tuple[int, int]:
        """Return (x, y) grid coordinates."""
        return (self._x, self._y)

    def __repr__(self) -> str:
        """Return a concise debug string."""
        return f"{self.__class__.__name__}({self._x}, {self._y})"


class Plain(TileContent):
    """Empty terrain — the default tile content."""

    def __init__(self, x: int, y: int) -> None:
        """Create a plain-terrain tile content at (x, y)."""
        super().__init__(x, y, name="plain")


class Tile:
    """
    A single cell in the map grid.

    Attributes:
        x, y      – grid coordinates
        height    – terrain elevation (0.0 – 1.0 normalized, can be scaled)
        has_road  – true if a road is built on this tile
        occupant  – what occupies this tile (None = truly empty, Plain = open ground)
    """

    def __init__(self, x: int, y: int, height: float = 0.0) -> None:
        """Initialise an empty tile at grid position (x, y) with the given height."""
        self._x = x
        self._y = y
        self._height = height
        self._has_road = False
        self._occupant: TileContent | None = None

    # ── Properties ──────────────────────────────────────────────

    @property
    def x(self) -> int:
        """Grid column of this tile."""
        return self._x

    @property
    def y(self) -> int:
        """Grid row of this tile."""
        return self._y

    @property
    def height(self) -> float:
        """Terrain elevation (0.0–1.0 range, higher = steeper)."""
        return self._height

    @height.setter
    def height(self, value: float) -> None:
        """Set terrain elevation."""
        self._height = value

    @property
    def has_road(self) -> bool:
        """True if a road has been built on this tile."""
        return self._has_road

    @has_road.setter
    def has_road(self, value: bool) -> None:
        """Mark or unmark this tile as having a road."""
        self._has_road = value

    @property
    def occupant(self) -> TileContent | None:
        """The object occupying this tile (city, facility, stop), or None."""
        return self._occupant

    # ── Public methods ──────────────────────────────────────────

    def is_empty(self) -> bool:
        """True if the tile has no occupant (or only plain ground) and no road."""
        return not self._has_road and (self._occupant is None or isinstance(self._occupant, Plain))

    def set_content(self, occupant: TileContent) -> None:
        """Place an occupant on this tile."""
        self._occupant = occupant

    def clear(self) -> None:
        """Remove whatever is on this tile."""
        self._occupant = None

    def __repr__(self) -> str:
        """Return a concise debug string showing position, height, road, and occupant."""
        occupant_str = self._occupant.__class__.__name__ if self._occupant else "empty"
        road_str = ", road" if self._has_road else ""
        return f"Tile({self._x}, {self._y}, h={self._height:.2f}{road_str}, {occupant_str})"
