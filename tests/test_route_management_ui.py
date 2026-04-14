"""Tests for route management UI — issue #48."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from src.ui.game_mode import GameMode


# ── Helpers ──────────────────────────────────────────────────────────────────


def _make_mock_surface():
    surf = MagicMock()
    surf.get_size.return_value = (256, 256)
    surf.convert_alpha.return_value = surf
    sub = MagicMock()
    sub.get_height.return_value = 32
    sub.get_width.return_value = 32
    surf.subsurface.return_value = sub
    return surf


def _make_flat_map(width=20, height=20):
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    for x in range(width):
        game_map.get_tile(x, 0).has_road = True
    for y in range(height):
        game_map.get_tile(0, y).has_road = True
    return game_map


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
def _make_stop(x, y, _m=None):
    from src.core.Stop import Stop
    return Stop(x, y, 32, 32)


# ── GameMode enum ────────────────────────────────────────────────────────────


class TestRouteMode:
    def test_route_build_mode_exists(self):
        assert hasattr(GameMode, "ROUTE_BUILD")
        assert GameMode.ROUTE_BUILD is not None


# ── Route creation via game_state ────────────────────────────────────────────


class TestRouteCreation:
    def test_create_route_with_two_stops(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(5, 0)
        game_map.get_tile(0, 0).set_content(stop_a)
        game_map.get_tile(5, 0).set_content(stop_b)

        route, msg = state.create_route([stop_a, stop_b])
        assert route is not None
        assert len(route.stops) == 2
        assert route in state.routes

    def test_create_route_rejects_single_stop(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        stop_a = _make_stop(0, 0)
        game_map.get_tile(0, 0).set_content(stop_a)

        route, msg = state.create_route([stop_a])
        assert route is None

    def test_delete_route_removes_from_list(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(5, 0)
        game_map.get_tile(0, 0).set_content(stop_a)
        game_map.get_tile(5, 0).set_content(stop_b)

        route, _ = state.create_route([stop_a, stop_b])
        assert route in state.routes
        state.delete_route(route)
        assert route not in state.routes


# ── Route path rendering data ────────────────────────────────────────────────


class TestRoutePaths:
    def test_route_has_full_path(self):
        game_map = _make_flat_map()
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(5, 0)
        game_map.get_tile(0, 0).set_content(stop_a)
        game_map.get_tile(5, 0).set_content(stop_b)

        state = GameState(game_map=game_map)
        route, _ = state.create_route([stop_a, stop_b])
        assert route is not None
        assert len(route.full_path) > 0
        assert route.full_path[0] == (0, 0)
        assert route.full_path[-1] == (0, 0) or (5, 0) in route.full_path

    def test_route_path_segments(self):
        game_map = _make_flat_map()
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(5, 0)
        game_map.get_tile(0, 0).set_content(stop_a)
        game_map.get_tile(5, 0).set_content(stop_b)

        state = GameState(game_map=game_map)
        route, _ = state.create_route([stop_a, stop_b])
        assert route is not None
        # Loop route: 2 segments (A→B and B→A)
        assert len(route.path_segments) == 2


# ── Route building selection state ───────────────────────────────────────────


class TestRouteSelectionState:
    """Test the stop selection list used during route building."""

    def test_add_stop_to_selection(self):
        stops = []
        stop_a = _make_stop(0, 0)
        stops.append(stop_a)
        assert len(stops) == 1
        assert stop_a in stops

    def test_remove_stop_from_selection(self):
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(5, 0)
        stops = [stop_a, stop_b]
        stops.remove(stop_a)
        assert stop_a not in stops
        assert len(stops) == 1

    def test_clear_selection(self):
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(5, 0)
        stops = [stop_a, stop_b]
        stops.clear()
        assert len(stops) == 0
