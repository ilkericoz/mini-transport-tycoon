"""Tests for vehicle rendering and hill slowdown — issue #52."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.vehicle_state import VehicleState
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from tests.helpers import make_mock_surface


def _make_vehicle(**overrides):
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        from src.core.vehicle import Vehicle
        defaults = dict(
            speed=0.1, maintenance_cost=10, capacity=50, direction=0,
            gasoline_liters=100, gasoline_capacity=100, price=1000, age=0,
            name="test_vehicle", sprite_size=(32, 32),
            current_position=(0, 0), maintenance_level=50,
            cargo_type=object,
        )
        defaults.update(overrides)
        return Vehicle(**defaults)


def _make_flat_map(width=20, height=20, tile_height=1.0):
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=tile_height) for x in range(width)]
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


def _make_route_with_stops(game_map, stop_a_pos=(0, 0), stop_b_pos=(5, 0)):
    from src.core.route import Route
    stop_a = _make_stop(*stop_a_pos)
    stop_b = _make_stop(*stop_b_pos)
    game_map.get_tile(*stop_a_pos).set_content(stop_a)
    game_map.get_tile(*stop_b_pos).set_content(stop_b)
    route = Route([stop_a, stop_b], game_map=game_map, loop=True)
    return route, stop_a, stop_b


# ── Hill slowdown tests ──────────────────────────────────────────────────────


class TestHillSlowdown:
    def test_flat_terrain_no_penalty(self):
        game_map = _make_flat_map(tile_height=1.0)
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        factor = state._get_slope_factor(v)
        assert factor == 1.0

    def test_uphill_slows_vehicle(self):
        game_map = _make_flat_map(tile_height=1.0)
        # Make the next waypoint tile higher
        game_map.get_tile(1, 0)._height = 4.0
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        factor = state._get_slope_factor(v)
        assert factor < 1.0
        # 3 height levels up: 1.0 - 3 * 0.15 = 0.55
        assert abs(factor - 0.55) < 0.01

    def test_downhill_no_penalty(self):
        game_map = _make_flat_map(tile_height=3.0)
        # Make the next waypoint tile lower
        game_map.get_tile(1, 0)._height = 1.0
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        factor = state._get_slope_factor(v)
        assert factor == 1.0

    def test_slope_factor_minimum_capped(self):
        game_map = _make_flat_map(tile_height=0.0)
        # Extreme uphill
        game_map.get_tile(1, 0)._height = 10.0
        state = GameState(game_map=game_map)
        route, _, _ = _make_route_with_stops(game_map)
        state._routes.append(route)

        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        state._owned_vehicles.append(v)
        state.assign_vehicle_to_route(v, route)

        factor = state._get_slope_factor(v)
        assert factor == 0.3  # capped at minimum

    def test_uphill_vehicle_moves_slower_than_flat(self):
        # Flat map vehicle
        flat_map = _make_flat_map(tile_height=1.0)
        flat_state = GameState(game_map=flat_map)
        flat_route, _, _ = _make_route_with_stops(flat_map)
        flat_state._routes.append(flat_route)
        v_flat = _make_vehicle(speed=1.0, gasoline_liters=500)
        flat_state._owned_vehicles.append(v_flat)
        flat_state.assign_vehicle_to_route(v_flat, flat_route)

        # Uphill map vehicle
        hill_map = _make_flat_map(tile_height=1.0)
        hill_map.get_tile(1, 0)._height = 4.0
        hill_state = GameState(game_map=hill_map)
        hill_route, _, _ = _make_route_with_stops(hill_map)
        hill_state._routes.append(hill_route)
        v_hill = _make_vehicle(speed=1.0, gasoline_liters=500)
        hill_state._owned_vehicles.append(v_hill)
        hill_state.assign_vehicle_to_route(v_hill, hill_route)

        flat_state.tick(1.0)
        hill_state.tick(1.0)

        # Flat vehicle should have moved further
        flat_dx = v_flat._current_position[0]
        hill_dx = v_hill._current_position[0]
        assert flat_dx > hill_dx

    def test_no_route_returns_1(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        v = _make_vehicle()
        state._owned_vehicles.append(v)
        assert state._get_slope_factor(v) == 1.0


# ── Render vehicles test ─────────────────────────────────────────────────────


class TestRenderVehicles:
    @patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
    def test_render_vehicles_called_without_error(self, _mock):
        """Smoke test: render_vehicles runs without crashing."""
        from src.ui.map_renderer import MapRenderer
        from src.ui.camera import Camera
        from src.ui.sprite_manager import SpriteManager

        game_map = _make_flat_map()
        sm = MagicMock(spec=SpriteManager)
        sm.get_sprite.return_value = None
        renderer = MapRenderer(game_map, sm)

        camera = Camera(
            map_width_px=20 * 32, map_height_px=20 * 32,
            screen_width=640, screen_height=480,
        )

        v = _make_vehicle(speed=1.0)
        v._state = VehicleState.NORMAL
        v._current_position = (3.5, 2.0)

        surface = MagicMock()
        surface.get_size.return_value = (640, 480)

        renderer.render_vehicles(surface, camera, [v])
        # Vehicle is visible, so blit should be called
        assert surface.blit.called

    @patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
    def test_garaged_vehicle_not_rendered(self, _mock):
        from src.ui.map_renderer import MapRenderer
        from src.ui.camera import Camera
        from src.ui.sprite_manager import SpriteManager

        game_map = _make_flat_map()
        sm = MagicMock(spec=SpriteManager)
        sm.get_sprite.return_value = None
        renderer = MapRenderer(game_map, sm)

        camera = Camera(
            map_width_px=20 * 32, map_height_px=20 * 32,
            screen_width=640, screen_height=480,
        )

        v = _make_vehicle()
        v._state = VehicleState.IN_GARAGE
        v._current_position = (3.0, 2.0)

        surface = MagicMock()
        surface.get_size.return_value = (640, 480)

        renderer.render_vehicles(surface, camera, [v])
        assert not surface.blit.called


# ── Directional sprite tests ────────────────────────────────────────────────


class TestVehicleDirection:
    def test_initial_sprite_col_is_zero(self):
        v = _make_vehicle()
        assert v._sprite_col == 0

    def test_moving_right_sets_col_3(self):
        v = _make_vehicle(speed=0.1, gasoline_liters=500)
        v._state = VehicleState.NORMAL
        v._current_position = (0.0, 0.0)

        game_map = _make_flat_map()
        route, _, _ = _make_route_with_stops(game_map, (0, 0), (5, 0))
        v._route = route
        v.travel(game_speed=1)
        assert v._sprite_col == 3  # right

    def test_moving_left_sets_col_2(self):
        v = _make_vehicle(speed=0.1, gasoline_liters=500)
        v._state = VehicleState.NORMAL
        v._current_position = (5.0, 0.0)

        game_map = _make_flat_map()
        route, _, _ = _make_route_with_stops(game_map, (5, 0), (0, 0))
        v._route = route
        v.travel(game_speed=1)
        assert v._sprite_col == 2  # left

    def test_moving_down_sets_col_0(self):
        v = _make_vehicle(speed=0.1, gasoline_liters=500)
        v._state = VehicleState.NORMAL
        v._current_position = (0.0, 0.0)

        game_map = _make_flat_map()
        route, _, _ = _make_route_with_stops(game_map, (0, 0), (0, 5))
        v._route = route
        v.travel(game_speed=1)
        assert v._sprite_col == 0  # down

    def test_moving_up_sets_col_1(self):
        v = _make_vehicle(speed=0.1, gasoline_liters=500)
        v._state = VehicleState.NORMAL
        v._current_position = (0.0, 5.0)

        game_map = _make_flat_map()
        route, _, _ = _make_route_with_stops(game_map, (0, 5), (0, 0))
        v._route = route
        v.travel(game_speed=1)
        assert v._sprite_col == 1  # up
