"""Tests for financial tracking in GameState."""

import pytest
from src.core.game_state import GameState
from src.core.map import Map
from src.core.terrain import Terrain
from src.core.tile import Tile


def _make_gs(capital=10000):
    game_map = Map(width=10, height=10)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(10)]
        for y in range(10)
    ]
    terrain = Terrain(game_map)
    return GameState(game_map, terrain=terrain, player_capital=capital)


class TestFinancialTracking:
    def test_initial_totals_zero(self):
        gs = _make_gs()
        assert gs.total_income == 0.0
        assert gs.total_expenses == 0.0

    def test_spend_records_expense(self):
        gs = _make_gs()
        gs.spend(100, "road construction")
        assert gs.expense_log["road construction"] == 100
        assert gs.total_expenses == 100

    def test_earn_records_income(self):
        gs = _make_gs()
        gs.earn(500, "delivery")
        assert gs.income_log["delivery"] == 500
        assert gs.total_income == 500

    def test_multiple_spends_accumulate(self):
        gs = _make_gs()
        gs.spend(100, "road construction")
        gs.spend(200, "road construction")
        gs.spend(50, "terraforming")
        assert gs.expense_log["road construction"] == 300
        assert gs.expense_log["terraforming"] == 50
        assert gs.total_expenses == 350

    def test_road_placement_tracks_expense(self):
        gs = _make_gs()
        tile = gs.map.get_tile(5, 5)
        gs.place_road(5, 5)
        assert "road construction" in gs.expense_log
        assert gs.expense_log["road construction"] == gs.ROAD_CONSTRUCTION_COST

    def test_terraform_tracks_expense(self):
        gs = _make_gs()
        gs.terraform_raise(5, 5)
        assert "terraforming" in gs.expense_log

    def test_vehicle_purchase_tracks_expense(self):
        from src.core.bus import Bus
        from src.core.bus_type import BusType
        gs = _make_gs()
        bt = list(BusType)[0]
        bus = Bus(direction=0, current_position=(0, 0), vehicle_type=bt)
        gs.purchase_vehicle(bus)
        assert "vehicle purchase" in gs.expense_log
        assert gs.expense_log["vehicle purchase"] == bus._price

    def test_vehicle_sale_tracks_income(self):
        from src.core.bus import Bus
        from src.core.bus_type import BusType
        gs = _make_gs()
        bt = list(BusType)[0]
        bus = Bus(direction=0, current_position=(0, 0), vehicle_type=bt)
        gs.purchase_vehicle(bus)
        gs.sell_vehicle(bus)
        assert "vehicle sale" in gs.income_log

    def test_net_profit_calculation(self):
        gs = _make_gs()
        gs.spend(500, "road construction")
        gs.earn(800, "delivery")
        net = gs.total_income - gs.total_expenses
        assert net == 300

    def test_insufficient_funds_no_tracking(self):
        gs = _make_gs(capital=50)
        result = gs.spend(100, "road construction")
        assert result is False
        assert gs.total_expenses == 0
