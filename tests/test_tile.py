"""Tests for core.tile — Tile, TileContent, Plain."""

import pytest
from src.core.tile import Tile, TileContent, Plain


class TestTileContent:
    def test_plain_creation(self):
        p = Plain(3, 5)
        assert p.x == 3
        assert p.y == 5
        assert p.name == "plain"

    def test_get_position(self):
        p = Plain(10, 20)
        assert p.get_position() == (10, 20)

    def test_is_abstract_base(self):
        from abc import ABC
        assert issubclass(TileContent, ABC)
        assert issubclass(Plain, TileContent)


class TestTile:
    def test_creation_defaults(self):
        t = Tile(2, 4)
        assert t.x == 2
        assert t.y == 4
        assert t.height == 0.0
        assert t.has_road is False
        assert t.occupant is None

    def test_creation_with_height(self):
        t = Tile(0, 0, height=3.0)
        assert t.height == 3.0

    def test_is_empty_no_content(self):
        t = Tile(0, 0)
        assert t.is_empty() is True

    def test_is_empty_with_plain(self):
        t = Tile(0, 0)
        t.set_content(Plain(0, 0))
        assert t.is_empty() is True  # Plain counts as empty

    def test_is_empty_with_road(self):
        t = Tile(0, 0)
        t.has_road = True
        assert t.is_empty() is False

    def test_set_content(self):
        t = Tile(1, 1)
        p = Plain(1, 1)
        t.set_content(p)
        assert t.occupant is p

    def test_clear(self):
        t = Tile(1, 1)
        t.set_content(Plain(1, 1))
        t.clear()
        assert t.occupant is None
        assert t.is_empty() is True

    def test_height_setter(self):
        t = Tile(0, 0, height=2.0)
        t.height = 5.0
        assert t.height == 5.0
