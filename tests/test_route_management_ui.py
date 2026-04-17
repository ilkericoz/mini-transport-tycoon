"""Tests for route management UI — issue #48."""

from unittest.mock import MagicMock, patch

import pytest
import pygame_gui

from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from src.ui.game_mode import GameMode
from src.ui.route_panel import RoutePanel
from tests.helpers import make_mock_surface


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


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_stop(x, y, _m=None):
    from src.core.stop import Stop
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


class TestRoutePanel:
    def test_panel_lists_routes_and_exposes_buttons(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(5, 0)
        stop_c = _make_stop(0, 5)
        game_map.get_tile(0, 0).set_content(stop_a)
        game_map.get_tile(5, 0).set_content(stop_b)
        game_map.get_tile(0, 5).set_content(stop_c)
        route_one, _ = state.create_route([stop_a, stop_b])
        route_two, _ = state.create_route([stop_a, stop_c])

        manager = pygame_gui.UIManager((1024, 768))
        panel = RoutePanel(manager, (1024, 768))
        panel.show()
        panel.rebuild(state)

        assert len(panel._route_rows) == 2
        modify_action = panel.handle_button(panel._route_rows[0]["modify_btn"])
        delete_action = panel.handle_button(panel._route_rows[1]["delete_btn"])
        assert modify_action == ("modify", route_one)
        assert delete_action == ("delete", route_two)
