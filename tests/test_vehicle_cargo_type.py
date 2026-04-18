"""Guardrails for vehicle cargo_type inference.

Regression tests for the bug where the Shop's _buy_vehicle created
trucks and buses with cargo_type=object, after which Stop.load_vehicle
silently refused every load. The fix derives cargo_type from
vehicle_type.cargo_class when callers don't pass one.
"""

from unittest.mock import patch

import pytest

from src.core.bus import Bus
from src.core.bus_type import BusType
from src.core.entities import IronOre, Passenger, Rice, Steel
from src.core.heavy_goods import HeavyGoods
from src.core.heavy_goods_type import HeavyGoodsType
from tests.helpers import make_mock_surface


class TestCargoClassMapping:
    def test_heavy_goods_types_map_to_correct_cargo_class(self):
        assert HeavyGoodsType.STEEL_LARGE.cargo_class is Steel
        assert HeavyGoodsType.STEEL_SMALL.cargo_class is Steel
        assert HeavyGoodsType.RICE_LARGE.cargo_class is Rice
        assert HeavyGoodsType.RICE_SMALL.cargo_class is Rice
        assert HeavyGoodsType.IRON_LARGE.cargo_class is IronOre
        assert HeavyGoodsType.IRON_SMALL.cargo_class is IronOre

    def test_bus_types_all_carry_passengers(self):
        for bt in BusType:
            assert bt.cargo_class is Passenger

    def test_every_heavy_goods_type_has_a_mapping(self):
        """Future HeavyGoodsType additions must extend the mapping."""
        for gt in HeavyGoodsType:
            assert gt.cargo_class is not None


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
class TestVehicleCargoTypeInference:
    def test_heavy_goods_without_cargo_type_infers_from_vehicle_type(self, _mock):
        truck = HeavyGoods(
            direction=0,
            current_position=(0, 0),
            vehicle_type=HeavyGoodsType.RICE_SMALL,
        )
        assert truck._cargo_type is Rice

    def test_heavy_goods_explicit_cargo_type_wins(self, _mock):
        truck = HeavyGoods(
            direction=0,
            current_position=(0, 0),
            vehicle_type=HeavyGoodsType.RICE_SMALL,
            cargo_type=IronOre,
        )
        assert truck._cargo_type is IronOre

    def test_bus_without_cargo_type_defaults_to_passenger(self, _mock):
        bus = Bus(
            direction=0,
            current_position=(0, 0),
            vehicle_type=BusType.SMALL,
        )
        assert bus._cargo_type is Passenger

    def test_purchased_truck_loads_from_matching_stop(self, _mock):
        """End-to-end: a rice truck built the same way play_state._buy_vehicle
        does must be able to pick up rice from a stop's inventory."""
        from src.core.stop import Stop

        stop = Stop(0, 0, 46, 48)
        stop.add_cargo("rice", 5.0)

        truck = HeavyGoods(
            direction=0,
            current_position=(0, 0),
            vehicle_type=HeavyGoodsType.RICE_SMALL,
        )
        cargo = stop.load_vehicle(truck)

        assert cargo is not None
        assert isinstance(truck._cargo, Rice)
        assert truck._cargo.amount == pytest.approx(5.0)
