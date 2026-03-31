"""Tests for core.map — Map generation and access."""

from src.core.map import Map


class TestMap:
    def test_creation(self):
        m = Map(width=16, height=16)
        assert m.width == 16
        assert m.height == 16

    def test_generate_populates_tiles(self):
        m = Map(width=8, height=8)
        m.generate(seed=42)
        assert len(m.tiles) == 8
        assert len(m.tiles[0]) == 8

    def test_get_tile_valid(self):
        m = Map(width=8, height=8)
        m.generate(seed=42)
        tile = m.get_tile(3, 5)
        assert tile is not None
        assert tile.x == 3
        assert tile.y == 5

    def test_get_tile_out_of_bounds(self):
        m = Map(width=8, height=8)
        m.generate(seed=42)
        assert m.get_tile(-1, 0) is None
        assert m.get_tile(0, -1) is None
        assert m.get_tile(8, 0) is None
        assert m.get_tile(0, 8) is None

    def test_in_bounds(self):
        m = Map(width=8, height=8)
        assert m.in_bounds(0, 0) is True
        assert m.in_bounds(7, 7) is True
        assert m.in_bounds(8, 0) is False
        assert m.in_bounds(-1, 0) is False

    def test_get_neighbors_center(self):
        m = Map(width=8, height=8)
        m.generate(seed=42)
        neighbors = m.get_neighbors(4, 4)
        assert len(neighbors) == 4  # all 4 cardinal directions

    def test_get_neighbors_corner(self):
        m = Map(width=8, height=8)
        m.generate(seed=42)
        neighbors = m.get_neighbors(0, 0)
        assert len(neighbors) == 2  # only right and down

    def test_iterator(self):
        m = Map(width=4, height=4)
        m.generate(seed=42)
        all_tiles = list(m)
        assert len(all_tiles) == 16

    def test_deterministic_generation(self):
        m1 = Map(width=8, height=8)
        m1.generate(seed=123)
        m2 = Map(width=8, height=8)
        m2.generate(seed=123)
        for t1, t2 in zip(m1, m2):
            assert t1.height == t2.height

    def test_different_seeds_different_maps(self):
        m1 = Map(width=8, height=8)
        m1.generate(seed=1)
        m2 = Map(width=8, height=8)
        m2.generate(seed=999)
        heights1 = [t.height for t in m1]
        heights2 = [t.height for t in m2]
        assert heights1 != heights2
