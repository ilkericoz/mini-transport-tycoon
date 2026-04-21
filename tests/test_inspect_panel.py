"""Tests for the inspect panel entity detection."""

import pytest
from src.core.game_state import GameState
from src.core.map import Map, CityData, FacilityData
from src.core.terrain import Terrain
from src.core.stop import Stop
from src.core.tile import Tile


def _make_map():
    game_map = Map(width=10, height=10)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(10)]
        for y in range(10)
    ]
    city = CityData(x=3, y=3, rows=2, cols=2, name="TestCity", population=500)
    game_map._cities.append(city)
    fac = FacilityData(x=7, y=7, rows=2, cols=2, name="TestFarm", facility_type="farm")
    game_map._facilities.append(fac)

    # Roads near city and facility
    for pos in [(2, 3), (5, 3), (6, 7)]:
        game_map.get_tile(*pos).has_road = True

    terrain = Terrain(game_map)
    return GameState(game_map, terrain=terrain)


class TestInspectDetection:
    def test_city_detected_at_tile(self):
        gs = _make_map()
        found = None
        for city in gs.map.cities:
            if city.contains_tile(3, 3):
                found = city
        assert found is not None
        assert found.name == "TestCity"

    def test_facility_detected_at_tile(self):
        gs = _make_map()
        found = None
        for fac in gs.map.facilities:
            if fac.contains_tile(7, 7):
                found = fac
        assert found is not None
        assert found.facility_type == "farm"

    def test_stop_detected_at_tile(self):
        gs = _make_map()
        gs.place_stop(2, 3)
        tile = gs.map.get_tile(2, 3)
        assert isinstance(tile.occupant, Stop)

    def test_vehicle_detected_at_position(self):
        gs = _make_map()
        from src.core.bus import Bus
        from src.core.bus_type import BusType
        bt = list(BusType)[0]
        bus = Bus(direction=0, current_position=(5, 5), vehicle_type=bt)
        gs.purchase_vehicle(bus)
        # Check vehicle is at (5, 5)
        for v in gs.owned_vehicles:
            vx, vy = v._current_position
            assert int(vx) == 5 and int(vy) == 5

    def test_city_has_population_info(self):
        gs = _make_map()
        city = gs.map.cities[0]
        assert city.population == 500
        assert city.demand == 100
        assert hasattr(city, 'waiting_passengers')

    def test_facility_has_storage_info(self):
        gs = _make_map()
        fac = gs.map.facilities[0]
        assert fac.facility_type == "farm"
        assert isinstance(fac.storage, dict)

    def test_facility_production_after_tick(self):
        gs = _make_map()
        fac = gs.map.facilities[0]
        fac.produce()
        assert fac.storage.get("rice", 0) > 0

    def test_stop_has_inventory(self):
        gs = _make_map()
        gs.place_stop(2, 3)
        stop = gs.stops[0]
        stop.add_cargo("passenger", 10.0)
        assert stop.inventory["passenger"] == 10.0

    def test_empty_tile_has_height(self):
        gs = _make_map()
        tile = gs.map.get_tile(0, 0)
        assert tile.height == 1.0
