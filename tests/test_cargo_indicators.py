"""Tests for cargo indicators and delivery feedback events."""

import pytest
from src.core.game_state import GameState
from src.core.map import Map, CityData, FacilityData
from src.core.terrain import Terrain
from src.core.tile import Tile
from src.core.entities import Passenger, Rice
from src.ui.floating_text import FloatingText


def _make_gs():
    game_map = Map(width=15, height=10)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(15)]
        for y in range(10)
    ]
    city = CityData(x=2, y=2, rows=2, cols=2, name="CityA", population=200)
    game_map._cities.append(city)
    for x in range(1, 13):
        game_map.get_tile(x, 2).has_road = True
    terrain = Terrain(game_map)
    return GameState(game_map, terrain=terrain, player_capital=50000)


class TestDeliveryEvents:
    def test_initial_recent_deliveries_empty(self):
        gs = _make_gs()
        assert gs.consume_recent_deliveries() == []

    def test_consume_drains_events(self):
        gs = _make_gs()
        gs._recent_deliveries.append((100, 5.0, 3.0))
        events = gs.consume_recent_deliveries()
        assert events == [(100, 5.0, 3.0)]
        assert gs.consume_recent_deliveries() == []

    def test_process_delivery_appends_event(self):
        gs = _make_gs()
        gs.place_stop(1, 2)
        stop = gs.stops[0]
        # Manually create a cargo and vehicle that will deliver
        from src.core.bus import Bus
        from src.core.bus_type import BusType
        bus = Bus(direction=0, current_position=(1, 2), vehicle_type=list(BusType)[0])
        gs.purchase_vehicle(bus)
        # Give the bus a passenger cargo
        bus._cargo = Passenger(5.0)
        bus._delivery_distance = 5.0

        income = gs.process_delivery(stop, bus)
        if income > 0:
            events = gs.consume_recent_deliveries()
            assert len(events) == 1
            amount, wx, wy = events[0]
            assert amount == income
            assert wx == 1.0 and wy == 2.0


class TestFloatingText:
    def test_floating_text_is_alive_on_create(self):
        ft = FloatingText("+$100", 5.0, 3.0)
        assert ft.alive

    def test_floating_text_dies_after_duration(self):
        ft = FloatingText("+$100", 5.0, 3.0)
        ft.update(FloatingText.DURATION + 0.1)
        assert not ft.alive

    def test_floating_text_updates_age(self):
        ft = FloatingText("+$100", 5.0, 3.0)
        ft.update(0.5)
        assert ft.age == pytest.approx(0.5)

    def test_floating_text_stores_position(self):
        ft = FloatingText("+$50", 10.0, 7.5)
        assert ft.world_x == 10.0
        assert ft.world_y == 7.5

    def test_floating_text_stores_color(self):
        color = (255, 0, 0)
        ft = FloatingText("-$20", 0.0, 0.0, color=color)
        assert ft.color == color


class TestStopCargo:
    def test_stop_inventory_tracked(self):
        gs = _make_gs()
        gs.place_stop(1, 2)
        stop = gs.stops[0]
        stop.add_cargo("passenger", 7.0)
        assert stop.inventory["passenger"] == 7.0

    def test_stop_cargo_drains_on_take(self):
        gs = _make_gs()
        gs.place_stop(1, 2)
        stop = gs.stops[0]
        stop.add_cargo("rice", 10.0)
        taken = stop.take_cargo("rice", 4.0)
        assert taken == 4.0
        assert stop.inventory["rice"] == 6.0
