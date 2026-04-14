"""Tests for entity classes and TileContent hierarchy."""

from unittest.mock import patch, MagicMock
import pytest

from src.core.entities import Entity, IronOre, Rice, Steel, Passenger


def _make_mock_surface():
    surf = MagicMock()
    surf.get_size.return_value = (32, 32)
    surf.convert_alpha.return_value = surf
    surf.subsurface.return_value = surf
    return surf


class TestEntity:
    def test_entity_amount(self):
        e = Entity(10.0)
        assert e.amount == 10.0

    def test_iron_ore(self):
        ore = IronOre(5.0)
        assert ore.amount == 5.0
        assert isinstance(ore, Entity)

    def test_rice(self):
        r = Rice(20.0)
        assert r.amount == 20.0
        assert isinstance(r, Entity)

    def test_steel(self):
        s = Steel(15.0)
        assert s.amount == 15.0
        assert isinstance(s, Entity)

    def test_passenger(self):
        p = Passenger(30.0)
        assert p.amount == 30.0
        assert isinstance(p, Entity)


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
class TestTileContent:
    def test_stop_creation(self, _m):
        from src.core.Stop import Stop
        s = Stop(3, 7, 32, 32)
        assert s.x == 3
        assert s.y == 7
        assert s.name == "stop"

    def test_stop_position(self, _m):
        from src.core.Stop import Stop
        s = Stop(5, 10, 32, 32)
        assert s.position == (5, 10)

    def test_tilecontent_get_position(self, _m):
        from src.core.TileContent import TileContent as TC
        tc = TC(2, 3, 32, 32, "test")
        assert tc.get_position() == (2, 3)

    def test_tilecontent_getters(self, _m):
        from src.core.TileContent import TileContent as TC
        tc = TC(1, 2, 32, 32, "thing")
        assert tc.get_x() == 1
        assert tc.get_y() == 2

    def test_tilecontent_is_ready_to_build_on(self, _m):
        from src.core.TileContent import TileContent as TC
        tc = TC(0, 0, 32, 32, "test")
        assert tc.is_ready_to_build_on() is False


