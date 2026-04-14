"""Tests for vehicle purchase and fleet management UI — issue #51."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.BusType import BusType
from src.core.HeavyGoodsType import HeavyGoodsType
from src.core.VehicleState import VehicleState
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile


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
    return game_map


def _make_bus(bus_type=BusType.SMALL):
    with patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface()):
        from src.core.Bus import Bus
        return Bus(direction=0, current_position=(0, 0), vehicle_type=bus_type)


def _make_truck(truck_type=HeavyGoodsType.RICE_SMALL):
    with patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface()):
        from src.core.HeavyGoods import HeavyGoods
        return HeavyGoods(direction=0, current_position=(0, 0), vehicle_type=truck_type)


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
