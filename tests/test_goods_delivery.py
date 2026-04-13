"""Tests for goods loading/unloading and delivery revenue — issue #54."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.VehicleState import VehicleState
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from src.core.entities import Rice, IronOre, Steel, Passenger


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


def _make_vehicle(**overrides):
    with patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface()):
        from src.core.Vehicle import Vehicle
        defaults = dict(
            speed=0.1, maintenance_cost=10, capacity=50, direction=0,
            gasoline_liters=100, gasoline_capacity=100, price=1000, age=0,
            name="test_vehicle", sprite_size=(32, 32),
            current_position=(0, 0), maintenance_level=50,
            cargo_type=object,
        )
        defaults.update(overrides)
        return Vehicle(**defaults)


def _make_flat_map(width=20, height=20):
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


# ── Vehicle arrival and distance tracking ─────────────────────────────────────


class TestVehicleArrival:
    def test_just_arrived_set_on_arrival(self):
        v = _make_vehicle()
        v._state = VehicleState.NORMAL
        v._current_position = (4.999, 0)
        mock_stop = MagicMock()
        mock_stop.x = 5
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route

        v.travel(game_speed=1)
        assert v._just_arrived is True

    def test_just_arrived_false_during_movement(self):
        v = _make_vehicle(speed=1.0)
        v._state = VehicleState.NORMAL
        v._current_position = (0, 0)
        mock_stop = MagicMock()
        mock_stop.x = 10
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route

        v.travel(game_speed=1)
        assert v._just_arrived is False

    def test_just_arrived_reset_each_tick(self):
        v = _make_vehicle(speed=1.0)
        v._just_arrived = True
        v._state = VehicleState.NORMAL
        v._current_position = (0, 0)
        mock_stop = MagicMock()
        mock_stop.x = 10
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route

        v.travel(game_speed=1)
        assert v._just_arrived is False


class TestDeliveryDistance:
    def test_distance_accumulates_with_cargo(self):
        v = _make_vehicle(speed=1.0, cargo_type=Rice)
        v._state = VehicleState.NORMAL
        v._cargo = Rice(10)
        v._current_position = (0, 0)
        mock_stop = MagicMock()
        mock_stop.x = 10
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route

        v.travel(game_speed=1)
        assert v._delivery_distance > 0

    def test_distance_zero_without_cargo(self):
        v = _make_vehicle(speed=1.0)
        v._state = VehicleState.NORMAL
        v._current_position = (0, 0)
        mock_stop = MagicMock()
        mock_stop.x = 10
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route

        v.travel(game_speed=1)
        assert v._delivery_distance == 0.0

    def test_load_resets_distance(self):
        v = _make_vehicle(cargo_type=Rice)
        v._delivery_distance = 5.0
        v.load(Rice(10))
        assert v._delivery_distance == 0.0


# ── Income calculation ────────────────────────────────────────────────────────


class TestDeliveryIncome:
    def test_base_income_no_distance(self):
        state = GameState()
        rice = Rice(10)
        income = state.calculate_delivery_income(rice)
        assert income == 10 * 4  # Rice rate = 4

    def test_income_with_distance_bonus(self):
        state = GameState()
        rice = Rice(10)
        income = state.calculate_delivery_income(rice, distance=5.0)
        expected = int(10 * 4 * (1.0 + 5.0 * 0.1))  # 40 * 1.5 = 60
        assert income == expected

    def test_income_all_cargo_types(self):
        state = GameState()
        assert state.calculate_delivery_income(Passenger(10)) == 50
        assert state.calculate_delivery_income(Rice(10)) == 40
        assert state.calculate_delivery_income(IronOre(10)) == 30
        assert state.calculate_delivery_income(Steel(10)) == 80

    def test_income_none_cargo(self):
        state = GameState()
        assert state.calculate_delivery_income(None) == 0


# ── Full arrival flow in GameState.tick() ─────────────────────────────────────


@patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
class TestStopArrivalFlow:
    def test_tick_calls_handle_on_arrival(self, _m):
        from src.core.Stop import Stop
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)

        # Create a vehicle that will "arrive" this tick
        v = _make_vehicle(cargo_type=Rice)
        v._state = VehicleState.NORMAL
        v._cargo = Rice(10)
        v._delivery_distance = 3.0

        # Mock the stop with a neighbour_object that has receive_cargo but not take
        stop = Stop(5, 0, 32, 32)
        mock_city = MagicMock(spec=['receive_cargo'])
        stop.set_neighbour_object(mock_city)

        # Set vehicle near the stop so arrival triggers
        v._current_position = (4.999, 0)
        mock_route = MagicMock()
        mock_route.stops = [stop]
        mock_route.get_next_stop.return_value = stop
        mock_route.get_current_stop.return_value = stop
        v._route = mock_route

        initial_capital = state.player_capital
        state._owned_vehicles.append(v)

        state.tick(1.0)

        # Vehicle should have unloaded
        assert v._cargo is None
        # Player should have earned income
        assert state.player_capital > initial_capital

    def test_tick_loads_cargo_after_unload(self, _m):
        from src.core.Stop import Stop
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)

        v = _make_vehicle(cargo_type=Rice, capacity=50)
        v._state = VehicleState.NORMAL

        # Stop with a facility that has rice
        stop = Stop(5, 0, 32, 32)
        mock_facility = MagicMock()
        mock_facility.take = MagicMock(return_value=20.0)
        stop.set_neighbour_object(mock_facility)

        v._current_position = (4.999, 0)
        mock_route = MagicMock()
        mock_route.stops = [stop]
        mock_route.get_next_stop.return_value = stop
        mock_route.get_current_stop.return_value = stop
        v._route = mock_route

        state._owned_vehicles.append(v)
        state.tick(1.0)

        # Vehicle should have loaded cargo
        assert v._cargo is not None

    def test_no_action_when_not_arrived(self, _m):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)

        v = _make_vehicle(speed=1.0)
        v._state = VehicleState.NORMAL
        v._current_position = (0, 0)

        mock_stop = MagicMock()
        mock_stop.x = 10
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route

        initial_capital = state.player_capital
        state._owned_vehicles.append(v)
        state.tick(1.0)

        assert state.player_capital == initial_capital


class TestProcessDelivery:
    @patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
    def test_process_delivery_with_distance(self, _m):
        from src.core.Stop import Stop
        state = GameState(player_capital=1000)

        stop = Stop(0, 0, 32, 32)
        mock_city = MagicMock()
        mock_city.receive_cargo = MagicMock()
        stop.set_neighbour_object(mock_city)

        v = _make_vehicle(cargo_type=Rice)
        v._cargo = Rice(10)
        v._delivery_distance = 5.0

        income = state.process_delivery(stop, v)
        expected = int(10 * 4 * 1.5)  # 60
        assert income == expected
        assert state.player_capital == 1060

    @patch("src.ui.Sprite.pygame.image.load", return_value=_make_mock_surface())
    def test_process_delivery_empty_vehicle(self, _m):
        from src.core.Stop import Stop
        state = GameState(player_capital=1000)

        stop = Stop(0, 0, 32, 32)
        stop.set_neighbour_object(MagicMock())
        v = _make_vehicle()

        income = state.process_delivery(stop, v)
        assert income == 0
        assert state.player_capital == 1000
