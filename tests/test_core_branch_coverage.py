"""Branch-sweep tests to drive `src/core` to full coverage."""

from __future__ import annotations

from enum import Enum, auto
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from src.core.bus import Bus
from src.core.bus_type import BusType
from src.core.entities import IronOre, Passenger
from src.core.game_state import GameState
from src.core.heavy_goods import HeavyGoods
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.map import CityData, FacilityData, Map
from src.core.route import Route, RouteValidator
from src.core.stop import Stop
from src.core.tile import Plain, Tile, TileContent
from src.core.vehicle import Vehicle
from tests.helpers import make_mock_surface


def _make_map(width: int = 6, height: int = 3) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


def _make_stop(x: int, y: int) -> Stop:
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        return Stop(x, y, 32, 32)


def _make_vehicle(**overrides):
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        defaults = dict(
            speed=1.0,
            maintenance_cost=10,
            capacity=10,
            direction=0,
            gasoline_liters=10,
            gasoline_capacity=10,
            price=100,
            age=0,
            name="test_vehicle",
            sprite_size=(32, 32),
            current_position=(0.0, 0.0),
            maintenance_level=50,
            cargo_type=Passenger,
        )
        defaults.update(overrides)
        return Vehicle(**defaults)


def test_game_state_misc_public_branches():
    state = GameState(game_map=_make_map())
    assert state.demands == []

    state.pause()
    state.tick(1.0)
    assert state.tick_count == 0

    vehicle = SimpleNamespace(_route=SimpleNamespace(stops=[1]), _next_target=lambda: (None, False))
    assert state._vehicle_target_tile(vehicle) is None

    state._map = None
    assert state._get_slope_factor(object()) == 1.0
    state._map = _make_map()
    assert state._get_slope_factor(SimpleNamespace(_route=None)) == 1.0
    route = SimpleNamespace(stops=[1])
    assert state._get_slope_factor(SimpleNamespace(_route=route, _next_target=lambda: (None, False))) == 1.0
    assert state._get_slope_factor(
        SimpleNamespace(
            _route=route,
            _current_position=(0.0, 0.0),
            _next_target=lambda: ((1.0, 0.0), False),
            slope_factor_for_step=1.0,
        )
    ) == 1.0

    facility = FacilityData(x=0, y=0, rows=1, cols=1, name="Farm", facility_type="farm")
    facility.storage["rice"] = 0.0
    state._stops = [_make_stop(0, 0)]
    state._push_facility_goods_to_stops(facility)
    assert state._stops[0].inventory == {}
    assert GameState._stop_is_near(0, 0, 0, 0, 1, 1) is True
    assert GameState._stop_is_near(0, 0, 10, 10, 1, 1) is False
    assert state._get_nearby_stops_for_location(SimpleNamespace(get_tiles=lambda: [])) == []
    state.update_visual_feedback(0)
    no_output = FacilityData(x=0, y=0, rows=1, cols=1, name="X", facility_type="unknown")
    assert state.get_facility_output_waiting(no_output) == 0
    state.PRODUCTION_INTERVAL = 0
    assert state.production_cycle_progress == 0.0


def test_game_state_arrival_and_route_management_branches():
    game_map = _make_map(width=6, height=1)
    for x in range(1, 5):
        game_map.get_tile(x, 0).has_road = True
    state = GameState(game_map=game_map)

    state._handle_stop_arrival(SimpleNamespace(_route=None))
    state._handle_stop_arrival(SimpleNamespace(_route=SimpleNamespace(get_current_stop=lambda index: None)))

    facility = FacilityData(x=5, y=0, rows=1, cols=1, name="Mill", facility_type="steel_mill")
    stop = _make_stop(4, 0)
    stop.set_neighbour_object(facility)
    vehicle = SimpleNamespace(_route=SimpleNamespace(get_current_stop=lambda index: stop), _route_index=0)
    vehicle._cargo = IronOre(2.0)
    vehicle._cargo_type = IronOre
    calls: list[str] = []
    monkey = MagicMock()
    state.process_delivery = lambda current_stop, current_vehicle: calls.append("delivery") or 1
    stop.load_vehicle = lambda current_vehicle: calls.append("load")
    state._handle_stop_arrival(vehicle)
    assert calls == ["delivery", "load"]

    not_owned = SimpleNamespace(_state=None, _route=None)
    assert state.stop_vehicle(not_owned) == (False, "Vehicle not owned")
    assert state.resume_vehicle(not_owned) == (False, "Vehicle not owned")

    route, _ = state.create_route([_make_stop(1, 0), _make_stop(4, 0)])
    assert state.get_route_by_id(route.id) is route
    assert state.update_route(SimpleNamespace(), []) == (False, "Route not found")
    assert state.update_route(route, [_make_stop(1, 0)]) == (False, "A route needs at least 2 stops")

    empty_route = SimpleNamespace(stops=[])
    vehicle2 = SimpleNamespace()
    state._reset_vehicle_route_progress(vehicle2, empty_route)
    assert vehicle2._route_index == 0
    assert vehicle2._waypoint_index == 1

    nonempty_route = SimpleNamespace(stops=[SimpleNamespace(x=1, y=0)], path_segments=[[]])
    vehicle2._current_position = (3.0, 3.0)
    state._reset_vehicle_route_progress(vehicle2, nonempty_route)
    assert vehicle2._current_position == (1.0, 0.0)

    assert GameState._find_nearest_route_waypoint(nonempty_route, (0.0, 0.0)) is None


def test_game_state_restore_stop_and_serialization_error_branches():
    state = GameState(game_map=_make_map(width=1, height=1))
    state._restore_loaded_routes([{"id": 10, "stops": [[99, 99]]}])
    assert state.routes == []

    assert state._can_place_stop(99, 99) == (False, state._can_place_stop(99, 99)[1])
    tile = state.game_map.get_tile(0, 0)
    assert tile is not None
    tile.has_road = True
    tile.set_content(_make_stop(0, 0))
    assert state._can_place_stop(0, 0)[0] is False

    class FakeEnum(Enum):
        VALUE = auto()

    assert GameState._serialize_json_value(FakeEnum.VALUE) == "VALUE"
    assert GameState._serialize_json_value((1, "a")) == [1, "a"]
    with pytest.raises(TypeError):
        GameState._serialize_json_value({1, 2})

    assert GameState._deserialize_vehicle({"kind": "Unknown"}, {}) is None
    assert GameState._serialize_vehicle_cargo_type(None) is None
    assert GameState._deserialize_vehicle_cargo_type(None) is None
    assert GameState._serialize_entity(None) is None
    assert GameState._deserialize_entity(None) is None
    assert GameState._deserialize_entity({"type": "Unknown", "amount": 1}) is None

    with pytest.raises(TypeError):
        GameState._vehicle_kind(object())
    with pytest.raises(TypeError):
        GameState._vehicle_type_name(SimpleNamespace(_name="mystery"))

    class UnsupportedOccupant(TileContent):
        pass

    tile2 = Tile(0, 0, 1.0)
    tile2.set_content(UnsupportedOccupant(0, 0, "x"))
    with pytest.raises(TypeError):
        GameState._serialize_tile(tile2)
    with pytest.raises(ValueError):
        GameState._deserialize_tile({"x": 0, "y": 0, "occupant": {"type": "Weird"}})


def test_map_route_vehicle_and_type_error_branches():
    city = CityData(x=0, y=0, rows=1, cols=1, name="Town", population=100)
    assert city.take_waiting_passengers(1) is None
    city.generate_passenger_demand(0.5)
    assert city.waiting_passengers == 50.0
    taken = city.take_waiting_passengers(5)
    assert taken is not None

    game_map = _make_map(width=3, height=3)
    other_city = CityData(x=2, y=1, rows=1, cols=1, name="Other", population=100)
    facility = FacilityData(x=1, y=2, rows=1, cols=1, name="Farm", facility_type="farm")
    game_map.cities.extend([city, other_city])
    game_map.facilities.append(facility)
    assert city._is_blocked_by_other_location(game_map, 2, 1) is True
    assert city._is_blocked_by_other_location(game_map, 1, 2) is True

    with patch("random.shuffle", lambda directions: None):
        city._last_new_road = (0, 0)
        game_map.get_tile(1, 0).has_road = True
        game_map.get_tile(0, 1).set_content(_make_stop(0, 1))
        city.expand(game_map)

    blocked_road_city = CityData(x=1, y=1, rows=1, cols=1, name="BlockedRoad", population=100)
    blocked_road_map = _make_map(width=4, height=4)
    blocked_road_map.cities.append(blocked_road_city)
    blocked_road_city._last_new_road = (1, 1)
    blocked_road_city._is_blocked_by_other_location = (
        lambda _game_map, x, y: (x, y) == (0, 1)
    )
    with patch("random.shuffle", lambda directions: None):
        assert blocked_road_city.expand(blocked_road_map) is True
    assert (2, 1) in blocked_road_city._expanded_tiles

    edge_city = CityData(x=0, y=0, rows=1, cols=1, name="Edge", population=100)
    game_map2 = _make_map(width=1, height=1)
    game_map2.cities.append(edge_city)
    assert edge_city.expand(game_map2) is False

    blocked_candidate_city = CityData(x=1, y=1, rows=1, cols=1, name="BlockedCandidate", population=100)
    blocked_candidate_map = _make_map(width=4, height=4)
    blocked_candidate_map.cities.append(blocked_candidate_city)
    blocked_candidate_city._is_blocked_by_other_location = (
        lambda _game_map, x, y: (x, y) == (0, 1)
    )
    blocked_candidate_map.get_tile(1, 0).has_road = True
    assert blocked_candidate_city.expand(blocked_candidate_map) is True
    assert (2, 1) in blocked_candidate_city._expanded_tiles

    unknown_facility = FacilityData(x=0, y=0, rows=1, cols=1, name="Mystery", facility_type="unknown")
    assert unknown_facility.can_produce() is False
    assert unknown_facility.take_output_cargo("rice", 1.0) == 0.0
    steel_mill = FacilityData(x=0, y=0, rows=1, cols=1, name="Mill", facility_type="steel_mill")
    steel_mill.receive_cargo(IronOre(0.0))
    assert steel_mill.storage.get("iron_ore", 0.0) == 0.0

    route = Route([])
    assert route._normalize_index(None) == 0
    route.rebuild_paths(game_map2)
    route.stops = [_make_stop(0, 0), _make_stop(1, 0)]
    route._path_segments = [[(0, 0)]]
    assert route.get_current_segment(5) == []
    steel_stop = _make_stop(0, 0)
    steel_stop.set_neighbour_object(steel_mill)
    route2 = Route([steel_stop, _make_stop(0, 0)], game_map=None)
    assert route2.is_cargo_compatible(IronOre) is True

    road_map = _make_map(width=5, height=2)
    for x in range(1, 4):
        road_map.get_tile(x, 0).has_road = True
    stop_a = _make_stop(0, 0)
    stop_b = _make_stop(1, 0)
    stop_c = _make_stop(3, 0)
    road_map.get_tile(1, 0).set_content(stop_b)
    road_map.get_tile(3, 0).set_content(stop_c)
    ok, message = RouteValidator.validate([stop_a, stop_b, stop_c], road_map)
    assert ok is False
    assert message == "No road connection to close the loop"

    class SegmentOnlyRoute:
        current_index = 0

        @staticmethod
        def get_current_segment():
            return [(0, 0), (1, 0)]

        @staticmethod
        def get_next_stop():
            return SimpleNamespace(x=2, y=0)

    vehicle = _make_vehicle()
    vehicle._route = SegmentOnlyRoute()
    vehicle._waypoint_index = 99
    assert vehicle._next_target() == ((1.0, 0.0), True)
    vehicle._waypoint_index = 0
    assert vehicle._next_target() == ((1.0, 0.0), True)

    class StopOnlyRoute:
        current_index = 0
        stops = [1]

        @staticmethod
        def get_current_segment():
            return []

        @staticmethod
        def get_next_stop():
            return SimpleNamespace(x=3, y=0)

    vehicle._route = StopOnlyRoute()
    assert vehicle._next_target() == ((3.0, 0.0), True)

    game_map3 = _make_map(width=1, height=1)
    assert Vehicle.slope_factor_for_step(game_map3, (0, 0), (2, 0)) == 1.0
    game_map3.get_tile(0, 0).height = 1.0
    bad_tile = SimpleNamespace(height="high")
    game_map3.get_tile = lambda x, y: game_map3.tiles[0][0] if x == 0 else bad_tile
    assert Vehicle.slope_factor_for_step(game_map3, (0, 0), (1, 0)) == 1.0

    with pytest.raises(ValueError):
        HeavyGoodsType.cargo_class.fget(SimpleNamespace(name="COAL_SMALL"))


def test_game_state_deserialize_helpers_cover_unknowns_and_defaults():
    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        bus = Bus(direction=0, current_position=(0, 0), vehicle_type=BusType.SMALL)
        truck = HeavyGoods(direction=0, current_position=(0, 0), vehicle_type=HeavyGoodsType.RICE_SMALL)
    route_lookup = {}
    bus_payload = GameState._serialize_vehicle(bus)
    truck_payload = GameState._serialize_vehicle(truck)
    assert GameState._deserialize_vehicle(bus_payload | {"kind": "Bus"}, route_lookup) is not None
    assert GameState._deserialize_vehicle(truck_payload | {"kind": "HeavyGoods"}, route_lookup) is not None
