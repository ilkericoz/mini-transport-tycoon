"""Milestone 4 regression coverage for core simulation features."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from src.core.bus import Bus
from src.core.bus_type import BusType
from src.core.entities import Passenger, Rice
from src.core.game_state import GameState
from src.core.heavy_goods import HeavyGoods
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.map import CityData, FacilityData, Map
from src.core.route import Route, RouteValidator
from src.core.stop import Stop
from src.core.tile import Tile
from src.core.vehicle_state import VehicleState
from src.infra.persistence import Persistence
from tests.helpers import make_mock_surface


def _make_map(width: int = 8, height: int = 3) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


def _make_stop(x: int, y: int) -> Stop:
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        return Stop(x, y, 32, 32)


def test_assign_vehicle_rejects_route_without_matching_cargo():
    game_map = _make_map(width=6, height=1)
    game_map._cities.extend(
        [
            CityData(x=0, y=0, rows=1, cols=1, name="Town A", population=100),
            CityData(x=5, y=0, rows=1, cols=1, name="Town B", population=120),
        ]
    )
    for x in range(1, 5):
        game_map.get_tile(x, 0).has_road = True

    state = GameState(game_map=game_map)
    stop_a = _make_stop(1, 0)
    stop_b = _make_stop(4, 0)
    stop_a.set_neighbour_object(game_map.cities[0])
    stop_b.set_neighbour_object(game_map.cities[1])
    game_map.get_tile(1, 0).set_content(stop_a)
    game_map.get_tile(4, 0).set_content(stop_b)
    state.add_stop(stop_a)
    state.add_stop(stop_b)
    route, _ = state.create_route([stop_a, stop_b])

    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        truck = HeavyGoods(
            direction=0,
            current_position=(0, 0),
            vehicle_type=HeavyGoodsType.RICE_SMALL,
        )
    state.owned_vehicles.append(truck)

    ok, message = state.assign_vehicle_to_route(truck, route)

    assert ok is False
    assert message == "Route has no matching cargo for this vehicle"


def test_terraform_raise_and_lower_handle_success_failure_and_refunds():
    success_state = GameState(game_map=_make_map(width=2, height=2), player_capital=500)

    raise_result = success_state.terraform_raise(0, 0)
    lower_result = success_state.terraform_lower(0, 0)

    assert raise_result == "success"
    assert lower_result == "success"
    assert success_state.player_capital == 300

    blocked_terrain = SimpleNamespace(
        terraform_raise=lambda tile: False,
        terraform_lower=lambda tile: False,
        can_build=lambda tile: True,
    )
    blocked_state = GameState(
        game_map=_make_map(width=2, height=2),
        terrain=blocked_terrain,
        player_capital=500,
    )

    assert blocked_state.terraform_raise(9, 9) == "Invalid tile"
    assert blocked_state.terraform_lower(9, 9) == "Invalid tile"
    assert blocked_state.terraform_raise(0, 0) == "Cannot raise here"
    assert blocked_state.terraform_lower(0, 0) == "Cannot lower here"
    assert blocked_state.player_capital == 500

    poor_state = GameState(
        game_map=_make_map(width=2, height=2),
        terrain=blocked_terrain,
        player_capital=50,
    )
    assert poor_state.terraform_raise(0, 0) == "Insufficient funds"
    assert poor_state.terraform_lower(0, 0) == "Insufficient funds"


def test_demolish_road_blocks_active_route_and_removes_unused_road():
    game_map = _make_map(width=7, height=1)
    for x in range(1, 6):
        game_map.get_tile(x, 0).has_road = True

    state = GameState(game_map=game_map, built_roads=[[1, 0], [2, 0], [3, 0], [4, 0], [5, 0]])
    stop_a = _make_stop(1, 0)
    stop_b = _make_stop(5, 0)
    game_map.get_tile(1, 0).set_content(stop_a)
    game_map.get_tile(5, 0).set_content(stop_b)
    route, _ = state.create_route([stop_a, stop_b])

    assert state.demolish_road(99, 99) == "Invalid tile"
    assert state.demolish_road(0, 0) == "No road here"
    assert state.is_road_used_in_route(3, 0) == (True, route)
    assert state.demolish_road(3, 0) == "Road used by active route"

    game_map.get_tile(6, 0).has_road = True
    state.built_roads.append([6, 0])
    assert state.demolish_road(6, 0) == "success"
    assert game_map.get_tile(6, 0).has_road is False
    assert [6, 0] not in state.built_roads


def test_route_accepts_supported_cargo_and_unknown_types():
    game_map = _make_map(width=6, height=1)
    for x in range(1, 5):
        game_map.get_tile(x, 0).has_road = True
    farm = FacilityData(x=5, y=0, rows=1, cols=1, name="Farm", facility_type="farm")
    city = CityData(x=0, y=0, rows=1, cols=1, name="Town", population=150)
    game_map._facilities.append(farm)
    game_map._cities.append(city)

    stop_a = _make_stop(1, 0)
    stop_b = _make_stop(4, 0)
    stop_a.set_neighbour_object(city)
    stop_b.set_neighbour_object(farm)

    route = Route([stop_a, stop_b], game_map=game_map, loop=True)

    assert RouteValidator.accepts_cargo(route,Passenger) is True
    assert RouteValidator.accepts_cargo(route,Rice) is True
    assert RouteValidator.accepts_cargo(route,str) is True
    assert "Route(id=" in repr(route)


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def test_save_load_round_trip_restores_routes_vehicles_and_financial_state(_mock_load, tmp_path):
    game_map = _make_map(width=6, height=1)
    city = CityData(x=0, y=0, rows=1, cols=1, name="Town", population=200, demand=80)
    facility = FacilityData(
        x=5,
        y=0,
        rows=1,
        cols=1,
        name="Farm",
        facility_type="farm",
        storage={"rice": 5.0},
    )
    game_map._cities.append(city)
    game_map._facilities.append(facility)
    for x in range(1, 5):
        game_map.get_tile(x, 0).has_road = True

    state = GameState(
        game_map=game_map,
        player_capital=5_000,
        built_roads=[[1, 0], [2, 0], [3, 0], [4, 0]],
        elapsed_game_time=12.5,
        tick_count=7,
    )

    assert state.place_stop(1, 0).name == "SUCCESS"
    assert state.place_stop(4, 0).name == "SUCCESS"
    city_stop, facility_stop = state.stops
    city_stop.add_cargo("passenger", 6.0)
    facility_stop.add_cargo("rice", 2.5)

    route, message = state.create_route([city_stop, facility_stop])
    assert message == "Route created"
    route.current_index = 1

    bus = Bus(direction=0, current_position=(0, 0), vehicle_type=BusType.SMALL)
    truck = HeavyGoods(
        direction=0,
        current_position=(0, 0),
        vehicle_type=HeavyGoodsType.RICE_SMALL,
    )
    state.purchase_vehicle(bus)
    state.purchase_vehicle(truck)
    state.assign_vehicle_to_route(bus, route)
    state.assign_vehicle_to_route(truck, route)

    bus._cargo = Passenger(4.0)
    bus._delivery_distance = 3.5
    bus._route_index = 1
    bus._waypoint_index = 2
    bus._sprite_col = 2
    bus._current_position = (4.0, 0.0)
    bus._gasoline_liters = 120.0
    bus._age = 5

    truck._cargo = Rice(3.0)
    truck._delivery_distance = 4.5
    truck._route_index = 0
    truck._waypoint_index = 2
    truck._sprite_col = 3
    truck._current_position = (2.0, 0.0)
    truck._gasoline_liters = 80.0
    truck._age = 8

    state.earn(120, "delivery")
    state.spend(50, "terraforming")

    filepath = tmp_path / "m4_round_trip.sqlite"
    Persistence().save_state(state, str(filepath))
    loaded = Persistence().load_state(str(filepath))

    assert loaded.player_capital == state.player_capital
    assert loaded.elapsed_game_time == pytest.approx(12.5)
    assert loaded.tick_count == 7
    assert loaded.built_roads == [[1, 0], [2, 0], [3, 0], [4, 0]]
    assert loaded.income_log == {"delivery": 120}
    assert loaded.expense_log["vehicle purchase"] == state.expense_log["vehicle purchase"]
    assert loaded.expense_log["terraforming"] == 50
    assert loaded.total_income == pytest.approx(state.total_income)
    assert loaded.total_expenses == pytest.approx(state.total_expenses)

    assert len(loaded.stops) == 2
    loaded_city_stop, loaded_facility_stop = loaded.stops
    assert loaded_city_stop.inventory == {"passenger": 6.0}
    assert loaded_facility_stop.inventory == {"rice": 2.5}
    assert loaded_city_stop.get_neighbour_object() is loaded.game_map.cities[0]
    assert loaded_facility_stop.get_neighbour_object() is loaded.game_map.facilities[0]

    assert len(loaded.routes) == 1
    loaded_route = loaded.routes[0]
    assert loaded_route.id == route.id
    assert loaded_route.current_index == 1
    assert [(stop.x, stop.y) for stop in loaded_route.stops] == [(1, 0), (4, 0)]
    assert all(stop.is_part_of_route() for stop in loaded_route.stops)

    loaded_bus = next(vehicle for vehicle in loaded.owned_vehicles if isinstance(vehicle, Bus))
    loaded_truck = next(
        vehicle for vehicle in loaded.owned_vehicles if isinstance(vehicle, HeavyGoods)
    )

    assert loaded_bus._route is loaded_route
    assert loaded_bus._cargo_type is Passenger
    assert loaded_bus._cargo.amount == pytest.approx(4.0)
    assert loaded_bus._route_index == 1
    assert loaded_bus._waypoint_index == 2
    assert loaded_bus._delivery_distance == pytest.approx(3.5)
    assert loaded_bus._current_position == pytest.approx((4.0, 0.0))
    assert loaded_bus._state == VehicleState.NORMAL

    assert loaded_truck._route is loaded_route
    assert loaded_truck._cargo_type is Rice
    assert loaded_truck._cargo.amount == pytest.approx(3.0)
    assert loaded_truck._route_index == 0
    assert loaded_truck._waypoint_index == 2
    assert loaded_truck._delivery_distance == pytest.approx(4.5)
    assert loaded_truck._current_position == pytest.approx((2.0, 0.0))
    assert loaded_truck._state == VehicleState.NORMAL
