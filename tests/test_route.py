"""Tests for Route class and pathfinding."""

from unittest.mock import patch, MagicMock

from src.core.Route import Route


def _make_mock_surface():
    surf = MagicMock()
    surf.get_size.return_value = (32, 32)
    surf.convert_alpha.return_value = surf
    surf.subsurface.return_value = surf
    return surf


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
def _make_stop(_mock_load, x=0, y=0):
    from src.core.Stop import Stop
    return Stop(x, y, 32, 32)


class TestRoute:
    def test_create_route(self):
        s1 = _make_stop(x=0, y=0)
        s2 = _make_stop(x=3, y=0)
        route = Route([s1, s2])
        assert len(route.stops) == 2
        assert route.loop is True

    def test_get_current_stop(self):
        s1 = _make_stop(x=0, y=0)
        s2 = _make_stop(x=5, y=0)
        route = Route([s1, s2])
        assert route.get_current_stop() is s1

    def test_get_next_stop(self):
        s1 = _make_stop(x=0, y=0)
        s2 = _make_stop(x=5, y=0)
        route = Route([s1, s2])
        assert route.get_next_stop() is s2

    def test_get_next_stop_wraps(self):
        s1 = _make_stop(x=0, y=0)
        s2 = _make_stop(x=5, y=0)
        route = Route([s1, s2])
        route.advance()  # now at s2
        assert route.get_next_stop() is s1

    def test_get_next_stop_no_loop(self):
        s1 = _make_stop(x=0, y=0)
        s2 = _make_stop(x=5, y=0)
        route = Route([s1, s2], loop=False)
        route.advance()  # now at s2
        assert route.get_next_stop() is None

    def test_advance(self):
        s1 = _make_stop(x=0, y=0)
        s2 = _make_stop(x=5, y=0)
        s3 = _make_stop(x=10, y=0)
        route = Route([s1, s2, s3])
        route.advance()
        assert route.get_current_stop() is s2
        route.advance()
        assert route.get_current_stop() is s3

    def test_advance_loops(self):
        s1 = _make_stop(x=0, y=0)
        s2 = _make_stop(x=5, y=0)
        route = Route([s1, s2])
        route.advance()
        route.advance()  # should loop
        assert route.get_current_stop() is s1
