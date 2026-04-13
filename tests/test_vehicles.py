"""Tests for vehicle purchase, sale, and route assignment."""

from unittest.mock import MagicMock, patch

from src.core.BusType import BusType
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile


def _make_mock_surface():
    surf = MagicMock()
    surf.get_size.return_value = (32, 32)
    surf.convert_alpha.return_value = surf
    surf.subsurface.return_value = surf
    return surf


def _make_map(width: int = 8, height: int = 8) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=0.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


def _add_horizontal_road(game_map: Map, y: int, start_x: int, end_x: int) -> None:
    for x in range(start_x, end_x + 1):
        game_map.get_tile(x, y).has_road = True


def _make_bus():
    from src.core.Bus import Bus

    with patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface()):
        return Bus(direction=0, current_position=(0, 0), vehicle_type=BusType.SMALL)


def _make_stop(x: int, y: int):
    from src.core.Stop import Stop

    with patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface()):
        return Stop(x, y, 32, 32)


def _place_stop(game_map: Map, x: int, y: int):
    stop = _make_stop(x, y)
    game_map.get_tile(x, y).set_content(stop)
    return stop


class TestVehicles:
    def test_purchase_vehicle_deducts_cost_and_adds_to_owned_vehicles(self):
        vehicle = _make_bus()
        state = GameState(player_capital=1000)

        success, message = state.purchase_vehicle(vehicle)

        assert success is True
        assert message == "Vehicle purchased"
        assert vehicle in state.owned_vehicles
        assert state.player_capital == 300

    def test_purchase_vehicle_rejects_insufficient_funds(self):
        vehicle = _make_bus()
        state = GameState(player_capital=500)

        success, message = state.purchase_vehicle(vehicle)

        assert success is False
        assert message == "Insufficient funds"
        assert vehicle not in state.owned_vehicles
        assert state.player_capital == 500

    def test_sell_vehicle_returns_partial_refund(self):
        vehicle = _make_bus()
        state = GameState(player_capital=1000, owned_vehicles=[vehicle])

        success, message = state.sell_vehicle(vehicle)

        assert success is True
        assert message == "Vehicle sold for $350"
        assert vehicle not in state.owned_vehicles
        assert state.player_capital == 1350

    def test_assign_vehicle_to_route_sets_vehicle_route(self):
        game_map = _make_map(width=6, height=5)
        _add_horizontal_road(game_map, y=2, start_x=1, end_x=4)
        stop_a = _place_stop(game_map, 1, 2)
        stop_b = _place_stop(game_map, 4, 2)
        vehicle = _make_bus()
        state = GameState(game_map=game_map, owned_vehicles=[vehicle])
        route, _ = state.create_route([stop_a, stop_b])

        success, message = state.assign_vehicle_to_route(vehicle, route)

        assert success is True
        assert message == "Vehicle assigned"
        assert vehicle._route is route
