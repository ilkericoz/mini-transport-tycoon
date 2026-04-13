"""Unit tests for core economy behavior."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.FacilityType import FacilityType
from src.core.entities import Passenger, Rice
from src.core.game_state import GameState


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
def _make_city(_mock_load, **overrides):
    from src.core.City import City

    defaults = dict(
        x=0,
        y=0,
        frame_height=32,
        frame_width=32,
        name="city",
        rows_occupied=3,
        columns_occupied=3,
        demand=200,
        population=80,
    )
    defaults.update(overrides)
    return City(**defaults)


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
def _make_facility(_mock_load, **overrides):
    from src.core.Facility import Facility

    defaults = dict(
        x=0,
        y=0,
        frame_height=32,
        frame_width=32,
        name="facility",
        rows_occupied=2,
        columns_occupied=2,
        demand=50,
        facility_type=FacilityType.FARM,
    )
    defaults.update(overrides)
    return Facility(**defaults)


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
def _make_stop(_mock_load, **overrides):
    from src.core.Stop import Stop

    defaults = dict(x=0, y=0, frame_height=32, frame_width=32)
    defaults.update(overrides)
    return Stop(**defaults)


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
def _make_vehicle(_mock_load, **overrides):
    from src.core.Vehicle import Vehicle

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
    facility = _make_facility(facility_type=FacilityType.FARM)

    facility.update()
    facility.update()
    facility.update()

    assert facility._storage[Rice] == 3


def test_city_generates_passenger_demand_from_population():
    city = _make_city(population=80)

    generated = city.generate_passenger_demand()

    assert isinstance(generated, Passenger)
    assert generated.amount == pytest.approx(8.0)
    assert city.waiting_passengers == pytest.approx(8.0)


def test_stop_loads_goods_up_to_vehicle_capacity():
    facility = _make_facility(facility_type=FacilityType.FARM)
    facility._storage[Rice] = 25
    stop = _make_stop()
    stop.set_neighbour_object(facility)
    vehicle = _make_vehicle(capacity=10, cargo_type=Rice)

    loaded = stop.load_vehicle(vehicle)

    assert loaded is not None
    assert loaded.amount == 10
    assert vehicle._cargo.amount == 10
    assert facility._storage[Rice] == 15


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
    assert city._population == pytest.approx(101.0)
