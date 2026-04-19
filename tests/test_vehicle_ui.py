"""Tests for vehicle purchase and fleet management UI — issue #51."""

from unittest.mock import MagicMock, patch

import pygame_gui

from src.core.bus_type import BusType
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.vehicle_state import VehicleState
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from src.ui.vehicle_panel import FleetPanel
from tests.helpers import make_mock_surface


def _make_flat_map(width=20, height=20):
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    for x in range(width):
        game_map.get_tile(x, 0).has_road = True
    return game_map


def _make_bus(bus_type=BusType.SMALL):
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        from src.core.bus import Bus
        return Bus(direction=0, current_position=(0, 0), vehicle_type=bus_type)


def _make_truck(truck_type=HeavyGoodsType.RICE_SMALL):
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        from src.core.heavy_goods import HeavyGoods
        return HeavyGoods(direction=0, current_position=(0, 0), vehicle_type=truck_type)


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_stop(x, y, _m=None):
    from src.core.stop import Stop
    return Stop(x, y, 32, 32)


def _make_named_route(game_map: Map):
    route_state = GameState(game_map=game_map)
    stop_a = _make_stop(0, 0)
    stop_b = _make_stop(5, 0)
    stop_a.set_neighbour_object(type("Target", (), {"name": "Depot A"})())
    stop_b.set_neighbour_object(type("Target", (), {"name": "Depot B"})())
    game_map.get_tile(0, 0).set_content(stop_a)
    game_map.get_tile(5, 0).set_content(stop_b)
    route, _ = route_state.create_route([stop_a, stop_b])
    return route


# ── Purchase tests ───────────────────────────────────────────────────────────


class TestVehiclePurchase:
    def test_buy_bus_deducts_capital(self):
        state = GameState(player_capital=10000)
        bus = _make_bus(BusType.SMALL)
        ok, msg = state.purchase_vehicle(bus)
        assert ok is True
        assert state.player_capital == 10000 - BusType.SMALL.price

    def test_buy_heavy_goods(self):
        state = GameState(player_capital=10000)
        truck = _make_truck(HeavyGoodsType.RICE_SMALL)
        ok, msg = state.purchase_vehicle(truck)
        assert ok is True
        assert truck in state.owned_vehicles

    def test_buy_rejects_insufficient_funds(self):
        state = GameState(player_capital=100)
        bus = _make_bus(BusType.LARGE)  # costs 1200
        ok, msg = state.purchase_vehicle(bus)
        assert ok is False
        assert len(state.owned_vehicles) == 0

    def test_buy_adds_to_fleet(self):
        state = GameState(player_capital=10000)
        bus1 = _make_bus()
        bus2 = _make_bus()
        state.purchase_vehicle(bus1)
        state.purchase_vehicle(bus2)
        assert len(state.owned_vehicles) == 2

    def test_new_vehicle_starts_in_garage(self):
        bus = _make_bus()
        assert bus._state == VehicleState.IN_GARAGE


# ── Sell tests ───────────────────────────────────────────────────────────────


class TestVehicleSell:
    def test_sell_refunds_partial_price(self):
        state = GameState(player_capital=10000)
        bus = _make_bus(BusType.SMALL)
        state.purchase_vehicle(bus)
        capital_after_buy = state.player_capital

        ok, msg = state.sell_vehicle(bus)
        assert ok is True
        assert state.player_capital > capital_after_buy
        assert bus not in state.owned_vehicles

    def test_sell_active_vehicle_rejected(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map, player_capital=10000)
        bus = _make_bus()
        state.purchase_vehicle(bus)
        bus._state = VehicleState.NORMAL
        ok, msg = state.sell_vehicle(bus)
        assert ok is False


# ── Stop/Resume from fleet ───────────────────────────────────────────────────


class TestFleetStopResume:
    def test_stop_traveling_vehicle(self):
        state = GameState(player_capital=10000)
        bus = _make_bus()
        state.purchase_vehicle(bus)
        bus._state = VehicleState.NORMAL
        bus._route = MagicMock()

        ok, msg = state.stop_vehicle(bus)
        assert ok is True
        assert bus._state == VehicleState.IN_GARAGE

    def test_resume_stopped_vehicle(self):
        state = GameState(player_capital=10000)
        bus = _make_bus()
        state.purchase_vehicle(bus)
        bus._route = MagicMock()
        bus._state = VehicleState.IN_GARAGE

        ok, msg = state.resume_vehicle(bus)
        assert ok is True
        assert bus._state == VehicleState.NORMAL


# ── Vehicle types available ──────────────────────────────────────────────────


class TestVehicleTypes:
    def test_bus_types_have_stats(self):
        for bt in BusType:
            assert bt.price > 0
            assert bt.speed > 0
            assert bt.capacity > 0

    def test_heavy_goods_types_have_stats(self):
        for ht in HeavyGoodsType:
            assert ht.price > 0
            assert ht.speed > 0
            assert ht.capacity > 0

    def test_all_bus_types_can_be_instantiated(self):
        for bt in BusType:
            bus = _make_bus(bt)
            assert bus._name == bt.filename

    def test_all_heavy_goods_types_can_be_instantiated(self):
        for ht in HeavyGoodsType:
            truck = _make_truck(ht)
            assert truck._name == ht.filename


class TestFleetPanelRouteControls:
    def test_idle_vehicle_row_shows_assign_button(self):
        game_map = _make_flat_map()
        route = _make_named_route(game_map)
        bus = _make_bus()

        manager = pygame_gui.UIManager((1024, 768))
        panel = FleetPanel(manager, (1024, 768))
        panel.show()
        panel.rebuild([bus], [route])

        row = panel._vehicle_rows[0]
        assert "assign_btn" in row
        assert panel.handle_button(row["assign_btn"]) == ("assign", bus)

    def test_route_picker_lists_routes_and_handles_assign_unassign(self):
        game_map = _make_flat_map()
        route = _make_named_route(game_map)
        bus = _make_bus()
        bus._route = route

        manager = pygame_gui.UIManager((1024, 768))
        panel = FleetPanel(manager, (1024, 768))
        panel.show()
        panel.rebuild([bus], [route])

        panel.open_route_picker(bus)
        assert panel.route_picker_open
        assert len(panel._picker_rows) == 1
        assert panel._picker_rows[0]["route"] is route
        assert panel._picker_unassign_btn is not None

        assert panel.handle_picker_button(panel._picker_unassign_btn) == (
            "unassign", bus, None,
        )

        panel.open_route_picker(bus)
        route_btn = panel._picker_rows[0]["button"]
        assert panel.handle_picker_button(route_btn) == ("assign", bus, route)

    def test_route_picker_cancel_closes_without_action(self):
        game_map = _make_flat_map()
        route = _make_named_route(game_map)
        bus = _make_bus()

        manager = pygame_gui.UIManager((1024, 768))
        panel = FleetPanel(manager, (1024, 768))
        panel.show()
        panel.rebuild([bus], [route])

        panel.open_route_picker(bus)
        assert panel.handle_picker_button(panel._picker_cancel_btn) == (
            "cancel", bus, None,
        )
        assert not panel.route_picker_open

    def test_route_picker_disables_incompatible_routes(self):
        from src.core.map import FacilityData

        game_map = _make_flat_map()
        route_state = GameState(game_map=game_map)
        stop_a = _make_stop(0, 0)
        stop_b = _make_stop(5, 0)
        farm = FacilityData(x=0, y=1, rows=1, cols=1, name="Farm", facility_type="farm")
        stop_a.set_neighbour_object(farm)
        stop_b.set_neighbour_object(farm)
        game_map.get_tile(0, 0).set_content(stop_a)
        game_map.get_tile(5, 0).set_content(stop_b)
        route, _ = route_state.create_route([stop_a, stop_b])

        bus = _make_bus()  # carries Passenger — no City on the route

        manager = pygame_gui.UIManager((1024, 768))
        panel = FleetPanel(manager, (1024, 768))
        panel.show()
        panel.rebuild([bus], [route])

        panel.open_route_picker(bus)
        route_btn = panel._picker_rows[0]["button"]
        assert not route_btn.is_enabled
        assert "no matching cargo" in route_btn.text

    def test_traveling_vehicle_row_omits_assign_button(self):
        game_map = _make_flat_map()
        route = _make_named_route(game_map)
        bus = _make_bus()
        bus._state = VehicleState.NORMAL
        bus._route = route

        manager = pygame_gui.UIManager((1024, 768))
        panel = FleetPanel(manager, (1024, 768))
        panel.show()
        panel.rebuild([bus], [route])

        row = panel._vehicle_rows[0]
        assert "assign_btn" not in row
