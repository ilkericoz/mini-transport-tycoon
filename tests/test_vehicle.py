"""Tests for Vehicle, Bus, and HeavyGoods classes."""

from unittest.mock import patch, MagicMock
import pytest

from src.core.VehicleState import VehicleState


def _make_mock_surface():
    """Create a mock pygame Surface with proper return values."""
    surf = MagicMock()
    surf.get_size.return_value = (32, 32)
    surf.convert_alpha.return_value = surf
    surf.subsurface.return_value = surf
    return surf


@patch("src.ui.Sprite.pygame.image.load")
def _make_vehicle(_mock_load, **overrides):
    """Create a Vehicle with mocked sprite loading."""
    _mock_load.return_value = _make_mock_surface()
    from src.core.Vehicle import Vehicle

    defaults = dict(
        speed=0.1,
        maintenance_cost=10,
        capacity=50,
        direction=0,
        gasoline_liters=100,
        gasoline_capacity=100,
        price=1000,
        age=0,
        name="test_vehicle",
        sprite_size=(32, 32),
        current_position=(0, 0),
        maintenance_level=50,
        cargo_type=object,
    )
    defaults.update(overrides)
    return Vehicle(**defaults)


class TestVehicle:
    def test_initial_state(self):
        v = _make_vehicle()
        assert v._state == VehicleState.IN_GARAGE
        assert v._cargo is None
        assert v._current_position == (0, 0)

    def test_travel_no_route(self):
        v = _make_vehicle()
        assert v.travel() is False

    def test_travel_broken(self):
        v = _make_vehicle()
        v._state = VehicleState.BROKEN
        assert v.travel() is False

    def test_travel_moves_toward_stop(self):
        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        v._state = VehicleState.NORMAL

        # Create a simple mock route
        mock_stop = MagicMock()
        mock_stop.x = 5
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route

        result = v.travel(game_speed=1)
        assert result is True
        # Should have moved from (0,0) toward (5,0)
        assert v._current_position[0] > 0

    def test_travel_arrives_at_stop(self):
        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        v._state = VehicleState.NORMAL
        v._current_position = (4.999, 0)

        mock_stop = MagicMock()
        mock_stop.x = 5
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route

        result = v.travel(game_speed=1)
        assert result is True
        mock_route.advance.assert_called_once()

    def test_load_cargo(self):
        v = _make_vehicle(cargo_type=int)
        v.load(42)
        assert v._cargo == 42

    def test_load_wrong_type(self):
        v = _make_vehicle(cargo_type=int)
        with pytest.raises(TypeError):
            v.load("not an int")

    def test_load_already_loaded(self):
        v = _make_vehicle(cargo_type=int)
        v.load(1)
        v.load(2)  # should be ignored
        assert v._cargo == 1

    def test_unload(self):
        v = _make_vehicle(cargo_type=int)
        v.load(42)
        result = v.unload()
        assert result == 42
        assert v._cargo is None

    def test_can_travel_normal(self):
        v = _make_vehicle(gasoline_liters=100)
        v._state = VehicleState.NORMAL
        assert v.can_travel(10) is True

    def test_can_travel_no_gas(self):
        v = _make_vehicle(gasoline_liters=0)
        v._state = VehicleState.NORMAL
        assert v.can_travel(10) is False

    def test_can_travel_broken(self):
        v = _make_vehicle()
        v._state = VehicleState.BROKEN
        assert v.can_travel(1) is False

    def test_check_age_breaks_vehicle(self):
        v = _make_vehicle()
        v._age = 51
        v._check_age()
        assert v._state == VehicleState.BROKEN

    def test_check_age_ok(self):
        v = _make_vehicle()
        v._age = 10
        v._check_age()
        assert v._state == VehicleState.IN_GARAGE

    def test_check_maintenance_breaks(self):
        v = _make_vehicle(maintenance_level=10)
        v._maintenance_interval = 20
        v._check_maintenance()
        assert v._state == VehicleState.BROKEN

    def test_check_maintenance_ok(self):
        v = _make_vehicle(maintenance_level=50)
        v._maintenance_interval = 10
        v._check_maintenance()
        assert v._state == VehicleState.IN_GARAGE


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
class TestBus:
    def test_create_large_bus(self, _mock_load):
        from src.core.Bus import Bus
        from src.core.BusType import BusType

        bus = Bus(direction=0, current_position=(1, 2), vehicle_type=BusType.LARGE)
        assert bus._speed == BusType.LARGE.speed
        assert bus._capacity == BusType.LARGE.capacity
        assert bus._price == BusType.LARGE.price

    def test_create_small_bus(self, _mock_load):
        from src.core.Bus import Bus
        from src.core.BusType import BusType

        bus = Bus(direction=0, current_position=(0, 0), vehicle_type=BusType.SMALL)
        assert bus._speed == BusType.SMALL.speed
        assert bus._price == BusType.SMALL.price


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
class TestHeavyGoods:
    def test_create_steel_large(self, _mock_load):
        from src.core.HeavyGoods import HeavyGoods
        from src.core.HeavyGoodsType import HeavyGoodsType

        truck = HeavyGoods(direction=0, current_position=(0, 0), vehicle_type=HeavyGoodsType.STEEL_LARGE)
        assert truck._speed == HeavyGoodsType.STEEL_LARGE.speed
        assert truck._capacity == HeavyGoodsType.STEEL_LARGE.capacity

    def test_create_rice_small(self, _mock_load):
        from src.core.HeavyGoods import HeavyGoods
        from src.core.HeavyGoodsType import HeavyGoodsType

        truck = HeavyGoods(direction=0, current_position=(0, 0), vehicle_type=HeavyGoodsType.RICE_SMALL)
        assert truck._price == HeavyGoodsType.RICE_SMALL.price
