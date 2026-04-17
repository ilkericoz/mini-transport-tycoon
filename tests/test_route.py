"""Tests for Route class and pathfinding."""

from unittest.mock import patch, MagicMock

from src.core.route import Route
from tests.helpers import make_mock_surface


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_stop(_mock_load, x=0, y=0):
    from src.core.stop import Stop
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

    def test_get_current_segment_empty_without_map(self):
        s1 = _make_stop(x=0, y=0)
        s2 = _make_stop(x=5, y=0)
        route = Route([s1, s2])
        assert route.get_current_segment() == []

    def test_get_current_segment_tracks_leg(self):
        from src.core.map import Map
        from src.core.tile import Tile

        game_map = Map(width=7, height=3)
        game_map._tiles = [[Tile(x, y, height=0.0) for x in range(7)] for y in range(3)]
        for x in range(1, 6):
            game_map.get_tile(x, 1).has_road = True

        s1 = _make_stop(x=1, y=1)
        s2 = _make_stop(x=3, y=1)
        s3 = _make_stop(x=5, y=1)
        route = Route([s1, s2, s3], game_map=game_map, loop=True)

        assert route.get_current_segment() == [(1, 1), (2, 1), (3, 1)]
        route.advance()
        assert route.get_current_segment() == [(3, 1), (4, 1), (5, 1)]
        route.advance()
        assert route.get_current_segment() == [(5, 1), (4, 1), (3, 1), (2, 1), (1, 1)]
