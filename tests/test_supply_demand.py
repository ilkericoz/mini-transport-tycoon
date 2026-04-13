"""Tests for supply/demand system and goods production — issue #53."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.game_state import GameState
from src.core.map import CityData, FacilityData, Map
from src.core.tile import Tile


# ── Helpers ──────────────────────────────────────────────────────────────────


def _make_map(width: int = 20, height: int = 20) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


def _make_mock_surface():
    surf = MagicMock()
    surf.get_size.return_value = (256, 256)
    surf.convert_alpha.return_value = surf
    sub = MagicMock()
    sub.get_height.return_value = 32
    sub.get_width.return_value = 32
    surf.subsurface.return_value = sub
    return surf


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
def _make_stop(x: int, y: int, _mock=None):
    from src.core.Stop import Stop
    return Stop(x, y, 32, 32)


# ── Stop inventory ────────────────────────────────────────────────────────────


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
class TestStopInventory:
    def _stop(self, x=5, y=5):
        from src.core.Stop import Stop
        return Stop(x, y, 32, 32)

    def test_stop_starts_empty(self, _m):
        stop = self._stop()
        assert stop.inventory == {}

    def test_add_cargo(self, _m):
        stop = self._stop()
        stop.add_cargo("rice", 5.0)
        assert stop.inventory["rice"] == 5.0

    def test_add_cargo_accumulates(self, _m):
        stop = self._stop()
        stop.add_cargo("rice", 3.0)
        stop.add_cargo("rice", 2.0)
        assert stop.inventory["rice"] == 5.0

    def test_add_multiple_types(self, _m):
        stop = self._stop()
        stop.add_cargo("rice", 4.0)
        stop.add_cargo("passenger", 2.0)
        assert stop.inventory["rice"] == 4.0
        assert stop.inventory["passenger"] == 2.0

    def test_take_cargo_partial(self, _m):
        stop = self._stop()
        stop.add_cargo("rice", 10.0)
        taken = stop.take_cargo("rice", 4.0)
        assert taken == 4.0
        assert stop.inventory["rice"] == 6.0

    def test_take_cargo_capped_at_available(self, _m):
        stop = self._stop()
        stop.add_cargo("rice", 3.0)
        taken = stop.take_cargo("rice", 10.0)
        assert taken == 3.0
        assert stop.inventory["rice"] == 0.0

    def test_take_cargo_from_empty(self, _m):
        stop = self._stop()
        taken = stop.take_cargo("rice", 5.0)
        assert taken == 0.0

    def test_add_zero_does_nothing(self, _m):
        stop = self._stop()
        stop.add_cargo("rice", 0.0)
        assert stop.inventory.get("rice", 0) == 0


# ── Facility production ───────────────────────────────────────────────────────


class TestFacilityProduction:
    def test_farm_produces_rice(self):
        f = FacilityData(x=0, y=0, rows=2, cols=2, name="farm", facility_type="farm")
        f.produce()
        assert f.storage.get("rice", 0) == 1.0

    def test_mine_produces_iron_ore(self):
        f = FacilityData(x=0, y=0, rows=2, cols=2, name="mine", facility_type="mine")
        f.produce()
        assert f.storage.get("iron_ore", 0) == 1.0

    def test_steel_mill_converts_iron_ore(self):
        f = FacilityData(x=0, y=0, rows=2, cols=2, name="steel_mill", facility_type="steel_mill")
        f.storage["iron_ore"] = 4.0
        f.produce()
        assert f.storage.get("steel", 0) == 1.0
        assert f.storage.get("iron_ore", 0) == 2.0

    def test_steel_mill_skips_without_input(self):
        f = FacilityData(x=0, y=0, rows=2, cols=2, name="steel_mill", facility_type="steel_mill")
        f.produce()
        assert f.storage.get("steel", 0) == 0

    def test_steel_mill_skips_with_insufficient_input(self):
        f = FacilityData(x=0, y=0, rows=2, cols=2, name="steel_mill", facility_type="steel_mill")
        f.storage["iron_ore"] = 1.0  # needs 2
        f.produce()
        assert f.storage.get("steel", 0) == 0
        assert f.storage["iron_ore"] == 1.0  # unchanged

    def test_farm_capped_at_max_storage(self):
        f = FacilityData(x=0, y=0, rows=2, cols=2, name="farm", facility_type="farm")
        f.storage["rice"] = FacilityData.MAX_STORAGE
        f.produce()
        assert f.storage["rice"] == FacilityData.MAX_STORAGE

    def test_storage_accumulates_across_ticks(self):
        f = FacilityData(x=0, y=0, rows=2, cols=2, name="farm", facility_type="farm")
        f.produce()
        f.produce()
        assert f.storage.get("rice", 0) == 2.0


# ── City passenger generation ─────────────────────────────────────────────────


class TestCityPassengerGeneration:
    def test_populated_city_generates_passengers(self):
        city = CityData(x=0, y=0, rows=3, cols=3, name="TestCity", population=100)
        assert city.generate_passengers() > 0

    def test_zero_population_generates_nothing(self):
        city = CityData(x=0, y=0, rows=3, cols=3, name="Empty", population=0)
        assert city.generate_passengers() == 0.0

    def test_larger_population_generates_more(self):
        small = CityData(x=0, y=0, rows=3, cols=3, name="Small", population=100)
        large = CityData(x=0, y=0, rows=3, cols=3, name="Large", population=1000)
        assert large.generate_passengers() > small.generate_passengers()

    def test_passengers_capped_at_max(self):
        city = CityData(x=0, y=0, rows=3, cols=3, name="Mega", population=1_000_000)
        assert city.generate_passengers() <= CityData.MAX_PASSENGERS


# ── GameState supply/demand integration ──────────────────────────────────────


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
class TestGameStateSupplyDemand:
    def _make_state_with_farm_and_stop(self, _m):
        from src.core.Stop import Stop
        game_map = _make_map()
        farm = FacilityData(x=0, y=0, rows=2, cols=2, name="farm", facility_type="farm")
        game_map.facilities.append(farm)
        stop = Stop(3, 3, 32, 32)
        state = GameState(game_map=game_map)
        state.add_stop(stop)
        return state, farm, stop

    def test_add_stop_registers_it(self, _m):
        from src.core.Stop import Stop
        state = GameState()
        stop = Stop(0, 0, 32, 32)
        state.add_stop(stop)
        assert stop in state.stops

    def test_add_stop_idempotent(self, _m):
        from src.core.Stop import Stop
        state = GameState()
        stop = Stop(0, 0, 32, 32)
        state.add_stop(stop)
        state.add_stop(stop)
        assert state.stops.count(stop) == 1

    def test_remove_stop(self, _m):
        from src.core.Stop import Stop
        state = GameState()
        stop = Stop(0, 0, 32, 32)
        state.add_stop(stop)
        state.remove_stop(stop)
        assert stop not in state.stops

    def test_tick_triggers_production_at_interval(self, _m):
        state, farm, stop = self._make_state_with_farm_and_stop(_m)
        state.tick(GameState.PRODUCTION_INTERVAL)
        assert stop.inventory.get("rice", 0) > 0

    def test_tick_no_production_before_interval(self, _m):
        state, farm, stop = self._make_state_with_farm_and_stop(_m)
        state.tick(GameState.PRODUCTION_INTERVAL * 0.5)
        assert stop.inventory.get("rice", 0) == 0

    def test_goods_pushed_to_nearby_stop(self, _m):
        state, farm, stop = self._make_state_with_farm_and_stop(_m)
        farm.produce()
        state._push_facility_goods_to_stops(farm)
        assert stop.inventory.get("rice", 0) > 0

    def test_facility_storage_cleared_after_push(self, _m):
        state, farm, stop = self._make_state_with_farm_and_stop(_m)
        farm.storage["rice"] = 5.0
        state._push_facility_goods_to_stops(farm)
        assert farm.storage.get("rice", 0) == 0.0

    def test_no_push_to_far_stop(self, _m):
        from src.core.Stop import Stop
        game_map = _make_map()
        farm = FacilityData(x=0, y=0, rows=2, cols=2, name="farm", facility_type="farm")
        farm.storage["rice"] = 5.0
        game_map.facilities.append(farm)
        far_stop = Stop(15, 15, 32, 32)
        state = GameState(game_map=game_map)
        state.add_stop(far_stop)
        state._push_facility_goods_to_stops(farm)
        assert far_stop.inventory.get("rice", 0) == 0

    def test_passengers_pushed_to_nearby_stop(self, _m):
        from src.core.Stop import Stop
        game_map = _make_map()
        city = CityData(x=0, y=0, rows=3, cols=3, name="City", population=100)
        game_map.cities.append(city)
        stop = Stop(2, 2, 32, 32)
        state = GameState(game_map=game_map)
        state.add_stop(stop)
        state._push_passengers_to_stops(city, 6.0)
        assert stop.inventory.get("passenger", 0) == 6.0

    def test_goods_split_evenly_across_stops(self, _m):
        from src.core.Stop import Stop
        game_map = _make_map()
        farm = FacilityData(x=0, y=0, rows=2, cols=2, name="farm", facility_type="farm")
        farm.storage["rice"] = 10.0
        game_map.facilities.append(farm)
        stop_a = Stop(2, 2, 32, 32)
        stop_b = Stop(2, 3, 32, 32)
        state = GameState(game_map=game_map)
        state.add_stop(stop_a)
        state.add_stop(stop_b)
        state._push_facility_goods_to_stops(farm)
        assert stop_a.inventory.get("rice", 0) == pytest.approx(5.0)
        assert stop_b.inventory.get("rice", 0) == pytest.approx(5.0)
