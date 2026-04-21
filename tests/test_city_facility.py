"""Tests for CityData and FacilityData dataclasses."""

import pytest

from src.core.map import CityData, FacilityData
from src.core.entities import Rice, IronOre, Steel, Passenger


class TestCityData:
    def _make_city(self, **kwargs):
        defaults = dict(
            x=0, y=0, rows=3, cols=3,
            name="city", demand=100, population=50,
        )
        defaults.update(kwargs)
        return CityData(**defaults)

    def test_create_city(self):
        city = self._make_city()
        assert city.population == 50
        assert city.demand == 100

    def test_internal_roads(self):
        city = self._make_city(rows=3, cols=3)
        assert city.is_road(1, 1)  # center
        assert city.is_road(0, 1)  # middle row

    def test_update_grows_population(self):
        city = self._make_city(population=50)
        city.update(supply_factor=1.0)
        assert city.population > 50

    def test_update_capped_at_max_population(self):
        city = self._make_city(population=99, demand=100)
        for _ in range(2000):
            city.update(supply_factor=1.0)
        assert city.population <= CityData.MAX_POPULATION

    def test_update_does_not_clamp_population_to_demand(self):
        city = self._make_city(population=50, demand=0)
        city.update(supply_factor=1.0)
        assert city.population > 50

    def test_update_regenerates_demand(self):
        city = self._make_city(population=50, demand=0)
        for _ in range(10):
            city.update(supply_factor=1.0)
        assert city.demand > 0

    def test_receive_rice(self):
        city = self._make_city(population=50)
        rice = Rice(10.0)
        city.receive_cargo(rice)
        assert city.population == 52.0  # 50 + 10 * 0.2

    def test_facility_receives_consumed_cargo_into_storage(self):
        from src.core.entities import IronOre

        mill = FacilityData(
            x=0, y=0, rows=2, cols=2,
            name="mill", facility_type="steel_mill",
        )
        mill.receive_cargo(IronOre(5.0))
        assert mill.storage.get("iron_ore", 0.0) == 5.0

    def test_facility_ignores_non_consumed_cargo(self):
        from src.core.entities import Steel

        farm = FacilityData(
            x=0, y=0, rows=2, cols=2,
            name="farm", facility_type="farm",
        )
        farm.receive_cargo(Steel(5.0))
        assert farm.storage.get("steel", 0.0) == 0.0

    def test_facility_receive_cargo_clamped_at_max_storage(self):
        from src.core.entities import IronOre

        mill = FacilityData(
            x=0, y=0, rows=2, cols=2,
            name="mill", facility_type="steel_mill",
        )
        mill.receive_cargo(IronOre(100.0))
        assert mill.storage["iron_ore"] == FacilityData.MAX_STORAGE

    def test_receive_passenger(self):
        city = self._make_city(population=50)
        p = Passenger(20.0)
        city.receive_cargo(p)
        assert city.population == 51.0  # 50 + 20 * 0.05

    def test_get_tiles_returns_grid(self):
        city = self._make_city(x=2, y=3, rows=3, cols=3)
        tiles = city.get_tiles()
        assert len(tiles) == 9
        assert (2, 3) in tiles
        assert (4, 5) in tiles

    def test_contains_tile(self):
        city = self._make_city(x=2, y=3, rows=3, cols=3)
        assert city.contains_tile(2, 3) is True
        assert city.contains_tile(4, 5) is True
        assert city.contains_tile(5, 3) is False


class TestFacilityData:
    def _make_facility(self, ftype="farm", **kwargs):
        defaults = dict(
            x=0, y=0, rows=2, cols=2,
            name=ftype, facility_type=ftype, demand=50,
        )
        defaults.update(kwargs)
        return FacilityData(**defaults)

    def test_create_farm(self):
        f = self._make_facility("farm")
        assert f.facility_type == "farm"

    def test_create_mine(self):
        f = self._make_facility("mine")
        assert f.facility_type == "mine"

    def test_create_steel_mill(self):
        f = self._make_facility("steel_mill")
        assert f.facility_type == "steel_mill"

    def test_produce_farm(self):
        f = self._make_facility("farm")
        f.produce()
        assert f.storage.get("rice", 0) == 1.0

    def test_produce_accumulates(self):
        f = self._make_facility("farm")
        f.produce()
        f.produce()
        f.produce()
        assert f.storage["rice"] == 3.0

    def test_produce_capped_at_max_storage(self):
        f = self._make_facility("farm")
        for _ in range(30):
            f.produce()
        assert f.storage["rice"] <= FacilityData.MAX_STORAGE

    def test_produce_mine(self):
        f = self._make_facility("mine")
        f.produce()
        assert f.storage.get("iron_ore", 0) == 1.0

    def test_produce_steel_mill_needs_iron(self):
        f = self._make_facility("steel_mill")
        f.produce()
        assert f.storage.get("steel", 0) == 0  # no iron, no production

    def test_produce_steel_mill_with_iron(self):
        f = self._make_facility("steel_mill")
        f.storage["iron_ore"] = 4.0
        f.produce()
        assert f.storage["steel"] == 1.0
        assert f.storage["iron_ore"] == 2.0  # consumed 2

    def test_storage_direct_access(self):
        f = self._make_facility("farm")
        f.storage["rice"] = 10
        taken = min(3, f.storage.get("rice", 0))
        f.storage["rice"] -= taken
        assert taken == 3
        assert f.storage["rice"] == 7

    def test_take_more_than_available(self):
        f = self._make_facility("farm")
        f.storage["rice"] = 2
        available = f.storage.get("rice", 0)
        taken = min(5, available)
        f.storage["rice"] -= taken
        assert taken == 2
        assert f.storage["rice"] == 0
