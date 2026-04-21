"""Unit tests for core economy behavior."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.entities import IronOre, Passenger, Rice, Steel
from src.core.map import CityData, FacilityData
from src.core.game_state import GameState
from tests.helpers import make_mock_surface


def _make_city(**overrides):
    defaults = dict(
        x=0, y=0, rows=3, cols=3,
        name="city", demand=200, population=80,
    )
    defaults.update(overrides)
    return CityData(**defaults)


def _make_facility(**overrides):
    defaults = dict(
        x=0, y=0, rows=2, cols=2,
        name="farm", facility_type="farm", demand=50,
    )
    defaults.update(overrides)
    return FacilityData(**defaults)


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_stop(_mock_load, **overrides):
    from src.core.stop import Stop

    defaults = dict(x=0, y=0, frame_height=32, frame_width=32)
    defaults.update(overrides)
    return Stop(**defaults)


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_vehicle(_mock_load, **overrides):
    from src.core.vehicle import Vehicle

    defaults = dict(
        speed=0.1,
        maintenance_cost=10,
        capacity=10,
        direction=0,
        gasoline_liters=100,
        gasoline_capacity=100,
        price=1000,
        age=0,
        name="test_vehicle",
        sprite_size=(32, 32),
        current_position=(0, 0),
        maintenance_level=50,
        cargo_type=Rice,
    )
    defaults.update(overrides)
    return Vehicle(**defaults)


def test_facility_production_accumulates_every_tick():
    facility = _make_facility(facility_type="farm")

    facility.produce()
    facility.produce()
    facility.produce()

    assert facility.storage["rice"] == 3


def test_city_generates_passenger_demand_from_population():
    city = _make_city(population=80)

    generated = city.generate_passenger_demand()

    assert isinstance(generated, Passenger)
    assert generated.amount == pytest.approx(8.0)
    assert city.waiting_passengers == pytest.approx(8.0)


def test_stop_loads_passengers_up_to_vehicle_capacity():
    city = _make_city(population=200)
    stop = _make_stop()
    stop.set_neighbour_object(city)
    stop.add_cargo("passenger", 25)
    vehicle = _make_vehicle(capacity=10, cargo_type=Passenger)

    loaded = stop.load_vehicle(vehicle)

    assert loaded is not None
    assert loaded.amount == 10
    assert vehicle._cargo.amount == 10
    assert stop.inventory["passenger"] == 15


def test_delivery_income_calculation_uses_cargo_amount_and_type():
    state = GameState()

    income = state.calculate_delivery_income(Rice(7.5))

    assert income == 30


def test_delivery_revenue_is_added_to_player_capital():
    city = _make_city(population=100)
    stop = _make_stop()
    stop.set_neighbour_object(city)
    vehicle = _make_vehicle(load=Rice(5), cargo_type=Rice)
    state = GameState(player_capital=1000)

    income = state.process_delivery(stop, vehicle)

    assert income == 20
    assert state.player_capital == 1020
    assert vehicle._cargo is None
    assert city.population == pytest.approx(101.0)


def test_delivery_income_scales_with_city_demand():
    saturated = _make_city(population=100, demand=0)
    stop_sat = _make_stop()
    stop_sat.set_neighbour_object(saturated)
    vehicle_sat = _make_vehicle(load=Rice(5), cargo_type=Rice)
    state = GameState(player_capital=1000)

    income_saturated = state.process_delivery(stop_sat, vehicle_sat)

    hungry = _make_city(population=100, demand=100)
    stop_hungry = _make_stop()
    stop_hungry.set_neighbour_object(hungry)
    vehicle_hungry = _make_vehicle(load=Rice(5), cargo_type=Rice)

    income_hungry = state.process_delivery(stop_hungry, vehicle_hungry)

    assert income_saturated == 2  # 10% floor of full 20
    assert income_hungry == 20  # full rate
    assert income_saturated < income_hungry


def test_stop_loads_goods_from_inventory_using_class_key_mapping():
    stop = _make_stop()
    stop.set_neighbour_object(_make_facility())
    stop.add_cargo("iron_ore", 12.0)
    vehicle = _make_vehicle(capacity=8, cargo_type=IronOre)

    loaded = stop.load_vehicle(vehicle)

    assert isinstance(loaded, IronOre)
    assert loaded.amount == 8
    assert stop.inventory["iron_ore"] == 4.0


def test_stop_unload_writes_to_facility_storage():
    mill = _make_facility(facility_type="steel_mill", name="mill")
    stop = _make_stop()
    stop.set_neighbour_object(mill)
    vehicle = _make_vehicle(load=IronOre(6), cargo_type=IronOre)

    unloaded = stop.unload_vehicle(vehicle)

    assert isinstance(unloaded, IronOre)
    assert mill.storage["iron_ore"] == 6
    assert vehicle._cargo is None


def test_stop_load_returns_none_when_inventory_empty():
    stop = _make_stop()
    stop.set_neighbour_object(_make_facility())
    vehicle = _make_vehicle(capacity=10, cargo_type=Rice)

    assert stop.load_vehicle(vehicle) is None
    assert vehicle._cargo is None


def test_steel_mill_produces_after_iron_ore_delivered_via_stop():
    mill = _make_facility(facility_type="steel_mill", name="mill")
    stop = _make_stop()
    stop.set_neighbour_object(mill)
    vehicle = _make_vehicle(load=IronOre(4), cargo_type=IronOre)

    stop.unload_vehicle(vehicle)
    mill.produce()

    assert mill.storage["iron_ore"] == pytest.approx(2.0)
    assert mill.storage["steel"] == pytest.approx(1.0)
