"""Tests for goods loading/unloading and delivery revenue — issue #54."""

from unittest.mock import MagicMock, patch

import pytest

from src.core.vehicle_state import VehicleState
from src.core.game_state import GameState
from src.core.map import Map
from src.core.tile import Tile
from src.core.entities import Rice, IronOre, Steel, Passenger
from tests.helpers import make_mock_surface
from src.core.map import CityData,FacilityData


def _make_vehicle(**overrides):
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        from src.core.vehicle import Vehicle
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


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
class TestStopArrivalFlow:
    def test_tick_calls_handle_on_arrival(self, _m):
        from src.core.stop import Stop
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
        from src.core.stop import Stop
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)

        v = _make_vehicle(cargo_type=Rice, capacity=50)
        v._state = VehicleState.NORMAL

        stop = Stop(5, 0, 32, 32)
        stop.set_neighbour_object(MagicMock(spec=[]))
        stop.add_cargo("rice", 20.0)

        v._current_position = (4.999, 0)
        mock_route = MagicMock()
        mock_route.stops = [stop]
        mock_route.get_next_stop.return_value = stop
        mock_route.get_current_stop.return_value = stop
        v._route = mock_route

        state._owned_vehicles.append(v)
        state.tick(1.0)

        assert v._cargo is not None
        assert v._cargo.amount == 20.0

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
    @patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
    def test_process_delivery_with_distance(self, _m):
        from src.core.stop import Stop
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

    @patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
    def test_process_delivery_empty_vehicle(self, _m):
        from src.core.stop import Stop
        state = GameState(player_capital=1000)

        stop = Stop(0, 0, 32, 32)
        stop.set_neighbour_object(MagicMock())
        v = _make_vehicle()

        income = state.process_delivery(stop, v)
        assert income == 0
        assert state.player_capital == 1000


class TestEndToEndDelivery:
    
    def test_full_goods_flow_integration(self):
        game_map = _make_flat_map()
        state = GameState(game_map=game_map)
        # --- Facility (producer) ---
        # NOTE: farm must be sized so only stop_a falls within SUPPLY_RADIUS (4).
        # With a 2×2 farm tile (2,1) sits exactly 4 tiles from stop_b (6,1), so
        # rice gets split 50/50 — each stop receives 0.5 units, int(0.5)==0, and
        # city demand never decreases.
        farm = FacilityData(x=1, y=1, rows=1, cols=1, name="farm", facility_type="farm")
        state.map._facilities.append(farm)
        # --- City (consumer) ---
        city = CityData(x=7, y=1, rows=3, cols=3, name="city", population=100, demand=100)
        state.map._cities.append(city)
        # --- Roads ---
        for x in range(7):
            state.map.get_tile(x, 1).has_road = True

        # --- Stops ---
        state.place_stop(2, 1)  # (2,1) is a cardinal neighbour of farm tile (1,1)
        state.place_stop(6, 1)

        stop_a, stop_b = state.stops

        # --- Route ---
        route, _ = state.create_route([stop_a, stop_b])

        # --- Vehicle ---
        v = _make_vehicle(cargo_type=Rice, capacity=50, speed=1.0, maintenance_cost=0)
        state.purchase_vehicle(v)
        state.assign_vehicle_to_route(v, route)

        initial_money = state.player_capital
        initial_demand = city.demand
        # --- Run simulation ---
        dt = 0.5 / GameState._SPEED_MULTIPLIERS[state.speed]
        for _ in range(50):
            state.tick(dt)

        # --- Assertions ---
        assert state.player_capital > initial_money, "Player should earn money"
        assert city.demand < initial_demand, "City demand should decrease"

    def test_full_passenger_flow_integration(self):
        from src.core.stop import Stop

        game_map = _make_flat_map()
        state = GameState(game_map=game_map)

        city_a = CityData(x=0, y=1, rows=3, cols=3, name="A", population=200)
        city_b = CityData(x=8, y=1, rows=3, cols=3, name="B", population=200)

        state.map._cities.extend([city_a, city_b])

        # roads
        for x in range(8):
            state.map.get_tile(x, 1).has_road = True
    
        state.place_stop(3, 1)
        state.place_stop(7, 1)
        state.DELIVERY_RATES[Passenger] = 50
        stop_a, stop_b = state.stops
        route, _ = state.create_route([stop_a, stop_b])

        v = _make_vehicle(cargo_type=Passenger, capacity=50, speed=1.0, maintenance_cost=0)
        state.purchase_vehicle(v)
        state.assign_vehicle_to_route(v, route)

        initial_money = state.player_capital

        for _ in range(50):
            state.tick(0.5)

        assert state.player_capital > initial_money, "Passenger transport should generate income"