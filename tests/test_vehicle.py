"""Tests for Vehicle, Bus, and HeavyGoods classes."""

from unittest.mock import patch, MagicMock
import pytest

from src.core.vehicle_state import VehicleState
from tests.helpers import make_mock_surface


@patch("src.ui.sprite.pygame.image.load")
def _make_vehicle(_mock_load, **overrides):
    """Create a Vehicle with mocked sprite loading."""
    _mock_load.return_value = make_mock_surface()
    from src.core.vehicle import Vehicle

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

    def test_travel_zero_budget_returns_false(self):
        v = _make_vehicle(speed=1.0)
        v._state = VehicleState.NORMAL
        mock_stop = MagicMock()
        mock_stop.x = 5
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        v._route = mock_route
        assert v.travel(game_speed=0) is False

    def test_travel_already_at_stop_position_commits_immediately(self):
        v = _make_vehicle(speed=1.0, gasoline_liters=500)
        v._state = VehicleState.NORMAL
        v._current_position = (5.0, 0.0)
        mock_stop = MagicMock()
        mock_stop.x = 5
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route
        assert v.travel() is True
        assert v._just_arrived is True

    def test_travel_stops_when_fuel_insufficient_for_next_waypoint(self):
        v = _make_vehicle(speed=10.0, gasoline_liters=0.0)
        v._state = VehicleState.NORMAL
        v._current_position = (0.0, 0.0)
        mock_stop = MagicMock()
        mock_stop.x = 5
        mock_stop.y = 0
        mock_route = MagicMock()
        mock_route.stops = [mock_stop]
        mock_route.get_next_stop.return_value = mock_stop
        v._route = mock_route
        assert v.travel() is False
        assert v._current_position == (0.0, 0.0)

    def test_travel_skips_intermediate_waypoint_already_reached(self):
        route, _s_start, _s_end = _make_straight_route(length=3)
        segment = route.get_current_segment()
        assert len(segment) >= 3
        v = _make_vehicle(
            speed=1.0, gasoline_liters=500,
            current_position=(float(segment[1][0]), float(segment[1][1])),
        )
        v._state = VehicleState.NORMAL
        v._route = route
        v._waypoint_index = 1
        result = v.travel()
        assert result is True
        assert v._current_position[0] > segment[1][0]

    def test_vehicle_uphill_slope_takes_longer_than_flat(self):
        flat_route, flat_start, _ = _make_straight_route(length=2)
        hill_route, hill_start, _ = _make_straight_route(
            length=2,
            # Only the next waypoint is uphill; the final stop stays flat.
            # This catches regressions where slowdown is based on the stop
            # tile instead of the immediate travel step.
            heights={(1, 0): 1.0},
        )

        flat_vehicle = _make_vehicle(
            speed=1.0,
            gasoline_liters=500,
            current_position=(flat_start.x, flat_start.y),
        )
        flat_vehicle._state = VehicleState.NORMAL
        flat_vehicle._route = flat_route

        hill_vehicle = _make_vehicle(
            speed=1.0,
            gasoline_liters=500,
            current_position=(hill_start.x, hill_start.y),
        )
        hill_vehicle._state = VehicleState.NORMAL
        hill_vehicle._route = hill_route

        assert flat_vehicle.get_slope_factor() == pytest.approx(1.0)
        assert hill_vehicle.get_slope_factor() == pytest.approx(0.85)

        flat_steps = _travel_until_arrival(flat_vehicle)
        hill_steps = _travel_until_arrival(hill_vehicle)

        assert hill_steps > flat_steps


def _make_l_shaped_route(game_map_width=8, game_map_height=8):
    """Build a route with a real L-shaped BFS path: (1,1)→(4,1)→(4,4)."""
    from src.core.map import Map
    from src.core.tile import Tile
    from src.core.route import Route
    from src.core.stop import Stop

    game_map = Map(width=game_map_width, height=game_map_height)
    game_map._tiles = [
        [Tile(x, y, height=0.0) for x in range(game_map_width)]
        for y in range(game_map_height)
    ]
    # Horizontal leg y=1, x in [1..4]; vertical leg x=4, y in [1..4]
    for x in range(1, 5):
        game_map.get_tile(x, 1).has_road = True
    for y in range(1, 5):
        game_map.get_tile(4, y).has_road = True

    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        s_start = Stop(1, 1, 32, 32)
        s_end = Stop(4, 4, 32, 32)
    game_map.get_tile(1, 1).set_content(s_start)
    game_map.get_tile(4, 4).set_content(s_end)

    route = Route([s_start, s_end], game_map=game_map, loop=False)
    return route, s_start, s_end


def _make_straight_route(length=2, heights=None):
    """Build a straight horizontal route from (0,0) to (length,0)."""
    from src.core.map import Map
    from src.core.tile import Tile
    from src.core.route import Route
    from src.core.stop import Stop

    heights = heights or {}
    game_map = Map(width=length + 1, height=1)
    game_map._tiles = [[
        Tile(x, 0, height=float(heights.get((x, 0), 0.0)))
        for x in range(length + 1)
    ]]
    for x in range(length + 1):
        game_map.get_tile(x, 0).has_road = True

    with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
        s_start = Stop(0, 0, 32, 32)
        s_end = Stop(length, 0, 32, 32)
    game_map.get_tile(0, 0).set_content(s_start)
    game_map.get_tile(length, 0).set_content(s_end)

    route = Route([s_start, s_end], game_map=game_map, loop=False)
    return route, s_start, s_end


def _travel_until_arrival(vehicle, max_steps=100):
    for step in range(1, max_steps + 1):
        assert vehicle.travel(game_speed=1) is True
        if vehicle._just_arrived:
            return step
    pytest.fail(f"vehicle did not arrive within {max_steps} steps")


class TestVehicleRoadFollowing:
    """Integration tests — vehicle with a real route visits every BFS road tile."""

    def test_vehicle_visits_every_road_waypoint_in_order(self):
        route, s_start, _ = _make_l_shaped_route()
        expected = route.get_current_segment()
        assert expected  # sanity: BFS produced a path

        v = _make_vehicle(speed=1.0, gasoline_liters=10_000, current_position=(s_start.x, s_start.y))
        v._state = VehicleState.NORMAL
        v._route = route

        visited = [v._current_position]
        for _ in range(500):
            v.travel(game_speed=1)
            pos = v._current_position
            if pos != visited[-1]:
                visited.append(pos)
            if v._just_arrived:
                break

        integer_positions = [(int(round(x)), int(round(y))) for x, y in visited]
        # Every BFS waypoint must appear in visit order
        idx = 0
        for waypoint in expected:
            while idx < len(integer_positions) and integer_positions[idx] != waypoint:
                idx += 1
            assert idx < len(integer_positions), f"missed waypoint {waypoint} in {integer_positions}"

    def test_vehicle_stays_on_road_tiles(self):
        """Vehicle should never be positioned on a non-road tile between stops."""
        from src.core.map import Map
        from src.core.tile import Tile
        from src.core.route import Route
        from src.core.stop import Stop

        route, s_start, _ = _make_l_shaped_route()
        # Reconstruct the map by walking segment — every waypoint must be a road tile.
        segment = route.get_current_segment()

        v = _make_vehicle(speed=1.0, gasoline_liters=10_000, current_position=(s_start.x, s_start.y))
        v._state = VehicleState.NORMAL
        v._route = route

        # The straight-line from (1,1) to (4,4) would cross (2,2), (3,3) — which are NOT road tiles.
        non_road_diagonal = {(2, 2), (3, 3)}
        sx, sy = v._current_position
        visited_tiles = {(int(round(sx)), int(round(sy)))}
        for _ in range(500):
            v.travel(game_speed=1)
            x, y = v._current_position
            visited_tiles.add((int(round(x)), int(round(y))))
            if v._just_arrived:
                break

        # Must not have ever landed on a non-road diagonal tile
        assert visited_tiles.isdisjoint(non_road_diagonal)
        # And must have covered the path
        assert set(segment).issubset(visited_tiles)

    def test_vehicle_advances_stop_only_on_final_waypoint(self):
        route, s_start, _ = _make_l_shaped_route()
        segment = route.get_current_segment()

        v = _make_vehicle(speed=1.0, gasoline_liters=10_000, current_position=(s_start.x, s_start.y))
        v._state = VehicleState.NORMAL
        v._route = route

        arrivals = 0
        for _ in range(500):
            v.travel(game_speed=1)
            if v._just_arrived:
                arrivals += 1
                break

        assert arrivals == 1
        assert v._current_position == (segment[-1][0], segment[-1][1])

    def test_waypoint_index_resets_each_leg_on_loop(self):
        """A looping route must reset waypoint_index to 1 after each stop arrival."""
        from src.core.map import Map
        from src.core.tile import Tile
        from src.core.route import Route
        from src.core.stop import Stop

        game_map = Map(width=8, height=4)
        game_map._tiles = [[Tile(x, y, height=0.0) for x in range(8)] for y in range(4)]
        for x in range(1, 7):
            game_map.get_tile(x, 1).has_road = True

        with patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface()):
            s1 = Stop(1, 1, 32, 32)
            s2 = Stop(3, 1, 32, 32)
            s3 = Stop(6, 1, 32, 32)
        for s in (s1, s2, s3):
            game_map.get_tile(s.x, s.y).set_content(s)

        route = Route([s1, s2, s3], game_map=game_map, loop=True)
        v = _make_vehicle(speed=1.0, gasoline_liters=100_000, current_position=(s1.x, s1.y))
        v._state = VehicleState.NORMAL
        v._route = route

        arrival_positions = []
        for _ in range(2000):
            v.travel(game_speed=1)
            if v._just_arrived:
                arrival_positions.append(v._current_position)
                # _waypoint_index must be reset at every arrival
                assert v._waypoint_index == 1
                if len(arrival_positions) == 4:
                    break

        # Should have arrived at s2, s3, s1 (loop), s2 in that order
        assert arrival_positions == [(3, 1), (6, 1), (1, 1), (3, 1)]



@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
class TestBus:
    def test_create_large_bus(self, _mock_load):
        from src.core.bus import Bus
        from src.core.bus_type import BusType

        bus = Bus(direction=0, current_position=(1, 2), vehicle_type=BusType.LARGE)
        assert bus._speed == BusType.LARGE.speed
        assert bus._capacity == BusType.LARGE.capacity
        assert bus._price == BusType.LARGE.price

    def test_create_small_bus(self, _mock_load):
        from src.core.bus import Bus
        from src.core.bus_type import BusType

        bus = Bus(direction=0, current_position=(0, 0), vehicle_type=BusType.SMALL)
        assert bus._speed == BusType.SMALL.speed
        assert bus._price == BusType.SMALL.price


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
class TestHeavyGoods:
    def test_create_steel_large(self, _mock_load):
        from src.core.heavy_goods import HeavyGoods
        from src.core.heavy_goods_type import HeavyGoodsType

        truck = HeavyGoods(direction=0, current_position=(0, 0), vehicle_type=HeavyGoodsType.STEEL_LARGE)
        assert truck._speed == HeavyGoodsType.STEEL_LARGE.speed
        assert truck._capacity == HeavyGoodsType.STEEL_LARGE.capacity

    def test_create_rice_small(self, _mock_load):
        from src.core.heavy_goods import HeavyGoods
        from src.core.heavy_goods_type import HeavyGoodsType

        truck = HeavyGoods(direction=0, current_position=(0, 0), vehicle_type=HeavyGoodsType.RICE_SMALL)
        assert truck._price == HeavyGoodsType.RICE_SMALL.price
