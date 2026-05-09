"""Terrain — height queries and terraforming logic."""

from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.map import Map
    from src.core.tile import Tile


class Terrain:
    """
    Manages terrain height queries and modification (terraforming).

    Height rules (from user stories):
      - Roads require height difference ≤ 1 with adjacent road tiles
      - Terraforming raise/lower changes height by 1
      - Terraforming is blocked if it would create a neighbor diff > 2
      - Cannot terraform tiles occupied by cities, facilities, or roads
    """

    # Maximum allowed height difference between neighbors for terraforming
    MAX_TERRAFORM_DIFF = 2
    # Maximum allowed height difference for building roads
    MAX_BUILD_DIFF = 1

    def __init__(self, game_map: Map) -> None:
        """Store map reference for terrain height queries."""
        self._map = game_map

    def get_height(self, x: int, y: int) -> float:
        """Return the height of the tile at (x, y), or 0.0 if out of bounds."""
        tile = self._map.get_tile(x, y)
        return tile.height if tile is not None else 0.0

    def can_build(self, tile: Tile) -> bool:
        """
        Check if a road can be built on this tile.
        Requires: tile is empty, and height diff with all neighbors ≤ MAX_BUILD_DIFF.
        """
        if not tile.is_empty():
            return False

        neighbors = self._map.get_neighbors(tile.x, tile.y)
        for neighbor in neighbors:
            if abs(tile.height - neighbor.height) > self.MAX_BUILD_DIFF:
                return False
        return True

    def can_terraform_raise(self, tile: Tile) -> bool:
        """Return True when the tile can be raised by one level."""
        if not tile.is_empty():
            return False

        return self._validate_height_constraint(tile, tile.height + 1)

    def can_terraform_lower(self, tile: Tile) -> bool:
        """Return True when the tile can be lowered by one level."""
        if not tile.is_empty():
            return False

        new_height = tile.height - 1
        if new_height < 0:
            return False

        return self._validate_height_constraint(tile, new_height)

    def terraform_raise(self, tile: Tile) -> bool:
        """
        Raise tile height by 1.
        Returns True if successful, False if constraint violated.
        """
        if not self.can_terraform_raise(tile):
            return False

        tile.height += 1
        return True

    def terraform_lower(self, tile: Tile) -> bool:
        """
        Lower tile height by 1.
        Returns True if successful, False if constraint violated.
        """
        if not self.can_terraform_lower(tile):
            return False

        tile.height -= 1
        return True

    def validate_height_constraint(self, tile: Tile) -> bool:
        """Check that this tile's current height doesn't violate neighbor constraints."""
        return self._validate_height_constraint(tile, tile.height)

    # ── Private ─────────────────────────────────────────────────

    def _validate_height_constraint(self, tile: Tile, proposed_height: float) -> bool:
        """
        Check if setting the tile to `proposed_height` would keep all
        neighbor height differences within MAX_TERRAFORM_DIFF.
        """
        neighbors = self._map.get_neighbors(tile.x, tile.y)
        for neighbor in neighbors:
            if abs(proposed_height - neighbor.height) > self.MAX_TERRAFORM_DIFF:
                return False
        return True
