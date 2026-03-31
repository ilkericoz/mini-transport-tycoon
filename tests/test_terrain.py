"""Tests for core.terrain — height queries and terraforming."""

from src.core.map import Map
from src.core.terrain import Terrain
from src.core.tile import Tile


def _make_flat_map(width: int = 8, height: int = 8, tile_height: float = 2.0) -> Map:
    """Helper: create a map with uniform height for predictable tests."""
    m = Map(width=width, height=height)
    m._tiles = [
        [Tile(x, y, height=tile_height) for x in range(width)]
        for y in range(height)
    ]
    return m


class TestTerrain:
    def test_get_height(self):
        m = _make_flat_map(tile_height=3.0)
        t = Terrain(m)
        assert t.get_height(0, 0) == 3.0

    def test_get_height_out_of_bounds(self):
        m = _make_flat_map()
        t = Terrain(m)
        assert t.get_height(-1, -1) == 0.0

    def test_can_build_flat_terrain(self):
        m = _make_flat_map(tile_height=2.0)
        t = Terrain(m)
        tile = m.get_tile(4, 4)
        assert tile is not None
        assert t.can_build(tile) is True

    def test_can_build_steep_neighbor(self):
        m = _make_flat_map(tile_height=0.0)
        # Make one tile much higher than its neighbors
        steep_tile = m.get_tile(4, 4)
        assert steep_tile is not None
        steep_tile.height = 5.0
        t = Terrain(m)
        # The steep tile's neighbors should still be buildable (they're flat)
        # but the steep tile itself has height diff > 1 with neighbors
        assert t.can_build(steep_tile) is False

    def test_terraform_raise(self):
        m = _make_flat_map(tile_height=2.0)
        t = Terrain(m)
        tile = m.get_tile(4, 4)
        assert tile is not None
        old_height = tile.height
        result = t.terraform_raise(tile)
        assert result is True
        assert tile.height == old_height + 1

    def test_terraform_lower(self):
        m = _make_flat_map(tile_height=2.0)
        t = Terrain(m)
        tile = m.get_tile(4, 4)
        assert tile is not None
        old_height = tile.height
        result = t.terraform_lower(tile)
        assert result is True
        assert tile.height == old_height - 1

    def test_terraform_lower_blocked_at_zero(self):
        m = _make_flat_map(tile_height=0.0)
        t = Terrain(m)
        tile = m.get_tile(4, 4)
        assert tile is not None
        result = t.terraform_lower(tile)
        assert result is False
        assert tile.height == 0.0

    def test_terraform_raise_blocked_by_constraint(self):
        m = _make_flat_map(tile_height=0.0)
        t = Terrain(m)
        tile = m.get_tile(4, 4)
        assert tile is not None
        # Raise twice → height 2, neighbors at 0, diff = 2 (still ok)
        t.terraform_raise(tile)
        t.terraform_raise(tile)
        assert tile.height == 2.0
        # Third raise → would make diff 3 with neighbors → blocked
        result = t.terraform_raise(tile)
        assert result is False
        assert tile.height == 2.0

    def test_validate_height_constraint_valid(self):
        m = _make_flat_map(tile_height=2.0)
        t = Terrain(m)
        tile = m.get_tile(4, 4)
        assert tile is not None
        assert t.validate_height_constraint(tile) is True
