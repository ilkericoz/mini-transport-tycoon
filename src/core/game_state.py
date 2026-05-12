"""GameState - runtime simulation state, persistence hooks, and road placement."""

from __future__ import annotations

from enum import Enum
from typing import Any

from src.core.bus import Bus
from src.core.bus_type import BusType
from src.core.speed_type import SpeedType
from src.core.action_stop_result import ActionStopResult
from src.core.heavy_goods import HeavyGoods
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.map import Map, CityData, FacilityData
from src.core.place_road_result import PlaceRoadResult
from src.core.route import Route,  RouteValidator
from src.core.stop import Stop
from src.core.terrain import Terrain
from src.core.tile import Plain, Tile
from src.core.vehicle_state import VehicleState
from src.core.entities import IronOre, Passenger, Rice, Steel


class GameState:
    """Tracks the mutable state of a running game session."""

    INITIAL_CAPITAL = 100_000
    ROAD_CONSTRUCTION_COST = 100
    STOP_CONSTRUCTION_COST = 200
    TERRAFORM_RAISE_COST = 100
    TERRAFORM_LOWER_COST = 100
    VEHICLE_SELL_RATIO = 0.5  # sell back at 50% of purchase price
    PRODUCTION_INTERVAL = 5.0   # seconds of game-time between production ticks
    VEHICLE_MAINTENANCE_INTERVAL = 5.0  # seconds of game-time between upkeep ticks
    SUPPLY_RADIUS = 4            # Chebyshev distance for stop-to-facility proximity
    DELIVERY_RATES = {
        Passenger: 5,
        Rice: 4,
        IronOre: 3,
        Steel: 8,
    }
    CITY_IDLE_GROWTH_FACTOR = 0.05
    LOW_FUNDS_THRESHOLD = 1_000
    CRITICAL_FUNDS_THRESHOLD = 500
    CLOCK_START_HOUR = 8
    CLOCK_MINUTES_PER_SECOND = 1

    _SPEED_MULTIPLIERS: dict[SpeedType, float] = {
        SpeedType.PAUSE: 0.0,
        SpeedType.NORMAL: 2.0,
        SpeedType.FAST: 4.0,
        SpeedType.VERY_FAST: 8.0,
    }
    _ENTITY_NAME_TO_CLASS: dict[str, type] = {
        "IronOre": IronOre,
        "Passenger": Passenger,
        "Rice": Rice,
        "Steel": Steel,
    }

    def __init__(
        self,
        game_map: Map | None = None,
        *,
        terrain: Terrain | None = None,
        player_capital: int = INITIAL_CAPITAL,
        road_construction_cost: int = ROAD_CONSTRUCTION_COST,
        terraform_raise_cost: int = TERRAFORM_RAISE_COST,
        terraform_lower_cost: int = TERRAFORM_LOWER_COST,
        owned_vehicles: list[Any] | None = None,
        built_roads: list[Any] | None = None,
        demands: list[Any] | None = None,
        running: bool = True,
        speed: SpeedType = SpeedType.NORMAL,
        is_over: bool = False,
        elapsed_game_time: float = 0.0,
        tick_count: int = 0,
    ) -> None:
        """Initialise game state with map, economy values, vehicles, roads, and simulation settings."""
        self._map = game_map if game_map is not None else Map(width=0, height=0)
        self._terrain = terrain if terrain is not None else Terrain(self._map)
        self._economy = Economy(player_capital)
        self._road_construction_cost = road_construction_cost
        self._terraform_raise_cost = terraform_raise_cost
        self._terraform_lower_cost = terraform_lower_cost
        self._owned_vehicles = list(owned_vehicles or [])
        self._built_roads = list(built_roads or [])
        self._routes: list[Route] = []
        self._demands = list(demands or [])
        self._stops: list[Stop] = []
        self._production_accumulator: float = 0.0
        self._maintenance_accumulator: float = 0.0
        self._running = running
        self._speed = SpeedType(speed)
        self._is_over = is_over
        self._elapsed_game_time = float(elapsed_game_time)
        self._tick_count = int(tick_count)
        self._low_funds_warned = False

        # Financial tracking
        # self._income_log: dict[str, float] = {}
        # self._expense_log: dict[str, float] = {}
        # self._total_income: float = 0.0
        # self._total_expenses: float = 0.0

        # Recent delivery events — consumed by UI for floating text
        self._recent_deliveries: list[tuple[int, float, float]] = []

        self._pending_city_growth: list = []

        self._sync_bankruptcy_state()

    @property
    def game_map(self) -> Map:
        """The current game map (alias for map)."""
        return self._map

    @property
    def map(self) -> Map:
        """The current game map."""
        return self._map

    @property
    def terrain(self) -> Terrain:
        """Terrain helper used for terraform operations."""
        return self._terrain

    @property
    def player_capital(self) -> int:
        """Current player funds in dollars."""
        return self._economy.player_capital
    @player_capital.setter
    def _player_capital(self, value: int) -> None:
        self._economy.player_capital = value
        self._sync_bankruptcy_state()

    @property
    def road_construction_cost(self) -> int:
        """Cost in dollars to place one road tile."""
        return self._road_construction_cost

    @property
    def terraform_raise_cost(self) -> int:
        """Cost in dollars to raise one tile's elevation."""
        return self._terraform_raise_cost

    @property
    def terraform_lower_cost(self) -> int:
        """Cost in dollars to lower one tile's elevation."""
        return self._terraform_lower_cost

    @property
    def owned_vehicles(self) -> list[Any]:
        """All vehicles the player currently owns."""
        return self._owned_vehicles

    @property
    def built_roads(self) -> list[Any]:
        """List of (x, y) grid positions where roads have been built."""
        return self._built_roads

    @property
    def demands(self) -> list[Any]:
        """Active supply/demand objects driving cargo production."""
        return self._demands

    @property
    def routes(self) -> list[Route]:
        """All player-created routes."""
        return self._routes

    @property
    def stops(self) -> list[Stop]:
        """All stop objects currently on the map."""
        return self._stops

    @property
    def running(self) -> bool:
        """True when the simulation is unpaused and advancing."""
        return self._running

    @property
    def speed(self) -> SpeedType:
        """Current simulation speed setting."""
        return self._speed

    @property
    def is_over(self) -> bool:
        """True when the game-over condition has been triggered."""
        return self._is_over

    @property
    def elapsed_game_time(self) -> float:
        """Total in-game seconds elapsed since the session started."""
        return self._elapsed_game_time

    @property
    def tick_count(self) -> int:
        """Total number of simulation ticks executed."""
        return self._tick_count

    @property
    def active_route_count(self) -> int:
        """Number of routes that have at least one vehicle assigned."""
        return sum(
            1 for route in self._routes if self.get_route_vehicle_count(route) > 0
        )

    @property
    def formatted_game_time(self) -> str:
        """In-game clock string in 'Day N  HH:MM' format."""
        total_minutes = max(
            0,
            int(self._elapsed_game_time * self.CLOCK_MINUTES_PER_SECOND),
        )
        total_clock_minutes = total_minutes + self.CLOCK_START_HOUR * 60
        day = total_clock_minutes // (24 * 60) + 1
        minutes_of_day = total_clock_minutes % (24 * 60)
        hour = minutes_of_day // 60
        minute = minutes_of_day % 60
        return f"Day {day}  {hour:02d}:{minute:02d}"

    def run(self) -> None:
        """Resume the game loop unless the game is already over."""
        if not self._is_over:
            self._running = True

    def pause(self) -> None:
        """Pause the game loop."""
        self._running = False

    def set_speed(self, speed: SpeedType | int) -> None:
        """Update the active simulation speed."""
        self._speed = SpeedType(speed)

    def tick(self, delta_time: float) -> None:
        """Advance the simulation by one frame."""
        self.update_visual_feedback(delta_time)
        if not self._running or self._is_over or delta_time <= 0:
            return

        game_speed = float(delta_time) * self._SPEED_MULTIPLIERS[self._speed]
        if game_speed <= 0:
            return

        self._tick_count += 1
        self._elapsed_game_time += game_speed

        self._maintenance_accumulator += game_speed
        self._production_accumulator += game_speed

        while self._production_accumulator >= self.PRODUCTION_INTERVAL:
            self._production_accumulator -= self.PRODUCTION_INTERVAL
            self._tick_supply_demand()
            self._tick_city_growth()

        occupancy = self._build_occupancy_snapshot()
        for vehicle in self._owned_vehicles:
            if vehicle._state != VehicleState.NORMAL:
                continue
            if not self._can_vehicle_enter_target(vehicle, occupancy):
                continue
            vehicle.travel(game_speed)
            if getattr(vehicle, '_just_arrived', False):
                self._handle_stop_arrival(vehicle)

        while self._maintenance_accumulator >= self.VEHICLE_MAINTENANCE_INTERVAL:
            self._maintenance_accumulator -= self.VEHICLE_MAINTENANCE_INTERVAL
            self._charge_vehicle_maintenance()
            if self._is_over:
                return

        

    MAX_VEHICLES_PER_TILE = 2

    _SPRITE_COL_TO_DIRECTION: dict[int, tuple[int, int]] = {
        0: (0, 1),
        1: (0, -1),
        2: (-1, 0),
        3: (1, 0),
    }

    @staticmethod
    def _tile_coord(position: tuple[float, float]) -> tuple[int, int]:
        return int(position[0]), int(position[1])

    @classmethod
    def _vehicle_direction(cls, vehicle) -> tuple[int, int]:
        col = getattr(vehicle, "_sprite_col", 0)
        return cls._SPRITE_COL_TO_DIRECTION.get(col, (0, 0))

    def _vehicle_target_tile(self, vehicle) -> tuple[int, int] | None:
        route = getattr(vehicle, "_route", None)
        if route is None or not getattr(route, "stops", None):
            return None
        target, _ = vehicle._next_target()
        if target is None:
            return None
        return int(target[0]), int(target[1])

    def _build_occupancy_snapshot(
        self,
    ) -> dict[tuple[int, int], list[tuple[Any, tuple[int, int]]]]:
        snapshot: dict[tuple[int, int], list[tuple[Any, tuple[int, int]]]] = {}
        for vehicle in self._owned_vehicles:
            if vehicle._state != VehicleState.NORMAL:
                continue
            tile = self._tile_coord(vehicle._current_position)
            direction = self._vehicle_direction(vehicle)
            snapshot.setdefault(tile, []).append((vehicle, direction))
        return snapshot

    def _can_vehicle_enter_target(
        self,
        vehicle,
        snapshot: dict[tuple[int, int], list[tuple[Any, tuple[int, int]]]],
    ) -> bool:
        target = self._vehicle_target_tile(vehicle)
        if target is None:
            return True
        current = self._tile_coord(vehicle._current_position)
        if target == current:
            return True
        direction = (
            self._sign(target[0] - current[0]),
            self._sign(target[1] - current[1]),
        )
        occupants = [
            (v, d) for v, d in snapshot.get(target, []) if v is not vehicle
        ]
        if len(occupants) >= self.MAX_VEHICLES_PER_TILE:
            return False
        for _, existing in occupants:
            if existing == direction:
                return False
        return True

    @staticmethod
    def _sign(value: int) -> int:
        if value > 0:
            return 1
        if value < 0:
            return -1
        return 0

    def _get_slope_factor(self, vehicle) -> float:
        """Return a speed multiplier (0..1] based on uphill slope."""
        if self._map is None or not hasattr(vehicle, "_next_target"):
            return 1.0
        route = getattr(vehicle, "_route", None)
        if route is None or not getattr(route, "stops", None):
            return 1.0
        target, _ = vehicle._next_target()
        if target is None:
            return 1.0
        slope_for_step = getattr(vehicle, "slope_factor_for_step", None)
        if callable(slope_for_step):
            return slope_for_step(self._map, vehicle._current_position, target)
        return 1.0

    # ── Stop management ──────────────────────────────────────────

    def add_stop(self, stop: Stop) -> None:
        """Register a stop so it participates in supply/demand accumulation."""
        if stop not in self._stops:
            self._stops.append(stop)

    def remove_stop(self, stop: Stop) -> None:
        """Unregister a stop."""
        if stop in self._stops:
            self._stops.remove(stop)

    # ── Supply / demand simulation ────────────────────────────────

    def _tick_supply_demand(self) -> None:
        """One production cycle: facilities produce goods, cities generate passengers."""
        for facility in self._map.facilities:
            if facility.produce():
                facility.trigger_completion_pulse()
            self._push_facility_goods_to_stops(facility)

        for city in self._map.cities:
            passengers = city.generate_passengers()
            if passengers > 0:
                self._push_passengers_to_stops(city, passengers)

    def _push_facility_goods_to_stops(self, facility: FacilityData) -> None:
        nearby = self._get_nearby_stops_for_location(facility)
        if not nearby:
            return

        for cargo_type in facility.produces():
            amount = facility.storage.get(cargo_type, 0.0)
            if amount <= 0:
                continue

            per_stop = amount / len(nearby)
            for stop in nearby:
                stop.add_cargo(cargo_type, per_stop)
            facility.storage[cargo_type] = 0.0

    def _push_passengers_to_stops(self, city: CityData, passengers: float) -> None:
        nearby = self._get_nearby_stops_for_location(city)
        if not nearby:
            return
        per_stop = passengers / len(nearby)
        for stop in nearby:
            stop.add_cargo("passenger", per_stop)

    def _tick_city_growth(self) -> None:
        for city in self._map.cities:
            grew = city.apply_growth_cycle(
                game_map=self._map,
                idle_traffic=self.CITY_IDLE_GROWTH_FACTOR,
            )
            if grew:
                self._pending_city_growth.append(city)

    def _get_nearby_stops_for_location(self, location) -> list[Stop]:
        location_tiles = tuple(location.get_tiles())
        if not location_tiles:
            return []
        return [
            s for s in self._stops
            if self._stop_is_near_tiles(
                s.position[0],
                s.position[1],
                location_tiles,
            )
        ]

    @classmethod
    def _stop_is_near(
        cls, sx: int, sy: int, fx: int, fy: int, rows: int, cols: int
    ) -> bool:
        for row in range(rows):
            for col in range(cols):
                if max(abs(sx - (fx + col)), abs(sy - (fy + row))) <= cls.SUPPLY_RADIUS:
                    return True
        return False

    @classmethod
    def _stop_is_near_tiles(
        cls,
        sx: int,
        sy: int,
        tiles: tuple[tuple[int, int], ...] | list[tuple[int, int]],
    ) -> bool:
        for tx, ty in tiles:
            if max(abs(sx - tx), abs(sy - ty)) <= cls.SUPPLY_RADIUS:
                return True
        return False

    def update_visual_feedback(self, delta_time: float) -> None:
        """Advance facility production-pulse animations by delta_time seconds."""
        if delta_time <= 0:
            return
        for facility in self._map.facilities:
            facility.tick_visual_feedback(delta_time)

    def get_facility_output_waiting(self, facility: FacilityData) -> float:
        """Return total output cargo waiting at a facility and its nearby stops."""
        total = facility.output_stockpile()
        output_keys = tuple(facility.produces())
        if not output_keys:
            return total

        for stop in self._get_nearby_stops_for_location(facility):
            for cargo_type in output_keys:
                total += stop.inventory.get(cargo_type, 0.0)
        return total

    @property
    def production_cycle_progress(self) -> float:
        """Fraction (0.0–1.0) of the way through the current production cycle."""
        if self.PRODUCTION_INTERVAL <= 0:
            return 0.0
        return min(
            1.0,
            max(0.0, self._production_accumulator / self.PRODUCTION_INTERVAL),
        )

    @property
    def income_log(self) -> dict[str, float]:
        """Cumulative income by category (e.g. 'delivery')."""
        return self._economy._income_log

    @property
    def expense_log(self) -> dict[str, float]:
        """Cumulative expenses by category (e.g. 'maintenance', 'construction')."""
        return self._economy._expense_log

    @property
    def total_income(self) -> float:
        """Total income earned this session."""
        return self._economy.total_income

    @property
    def total_expenses(self) -> float:
        """Total expenses incurred this session."""
        return self._economy.total_expenses

    @property
    def recurring_vehicle_maintenance(self) -> float:
        """Sum of maintenance costs for all owned vehicles per maintenance cycle."""
        return sum(
            getattr(vehicle, "_maintenance_cost", 0.0)
            for vehicle in self._owned_vehicles
        )

    @property
    def vehicle_maintenance_interval(self) -> float:
        """Game-time seconds between each maintenance cost deduction."""
        return self.VEHICLE_MAINTENANCE_INTERVAL

    # def _record_expense(self, category: str, amount: float) -> None:
    #     self._economy.expense_log[category] = self._economy.expense_log.get(category, 0) + amount
    #     self._economy.total_expenses += amount

    # def _record_income(self, category: str, amount: float) -> None:
    #     self._economy._income_log[category] = self._economy._income_log.get(category, 0) + amount
    #     self._economy.total_income += amount
    def _sync_bankruptcy_state(self) -> None:
        self._economy._check_bankruptcy()
        self._is_over = self._economy.player_capital < 0

    def _charge_vehicle_maintenance(self) -> float:
        """Deduct one upkeep cycle for all owned vehicles.

        Maintenance applies to the whole fleet, including idle vehicles, and
        can drive the player into bankruptcy.
        """
        total = self.recurring_vehicle_maintenance
        if total <= 0:
            return 0.0

        self._economy.player_capital -= total

        self._economy._expense_log["vehicle maintenance"] = (
            self._economy._expense_log.get("vehicle maintenance", 0.0) + total
        )
        self._economy.total_expenses += total
        self._sync_bankruptcy_state()
        return total

    def spend(self, amount: int, category: str = "other") -> bool:
        """Try to deduct money from the player's capital."""
        return self._economy.spend(amount, category)

    def terraform_raise(self, x: int, y: int) -> str:
        """Raise terrain at (x, y) if affordable and valid."""
        tile = self._map.get_tile(x, y)
        if tile is None:
            return "Invalid tile"
        if not self._economy.spend(self._terraform_raise_cost, "terraforming"):
            return "Insufficient funds"
        if not self._terrain.terraform_raise(tile):
            self._economy.refund(self._terraform_raise_cost)  # refund
            return "Cannot raise here"
        return "success"

    def terraform_lower(self, x: int, y: int) -> str:
        """Lower terrain at (x, y) if affordable and valid."""
        tile = self._map.get_tile(x, y)
        if tile is None:
            return "Invalid tile"
        if not self._economy.spend(self._terraform_lower_cost, "terraforming"):
            return "Insufficient funds"
        if not self._terrain.terraform_lower(tile):
            self._economy.refund(self._terraform_lower_cost)  # refund
            return "Cannot lower here"
        return "success"
    
    def is_road_used_in_route(self, x, y):
        """Return (True, route) if the tile at (x,y) is part of a route path, else False."""
        for route in self._routes:
            if (x,y) in route._full_path:
                return True, route
        return False

    def demolish_road(self, x: int, y: int) -> str:
        """Remove a road from tile (x, y)."""
        tile = self._map.get_tile(x, y)
        if tile is None:
            return "Invalid tile"
        if not tile.has_road:
            return "No road here"
        if self.is_road_used_in_route(x, y):
            return "Road used by active route"
        tile.has_road = False
        self._built_roads = [r for r in self._built_roads if r != [x, y]]
        return "success"

    def place_road(self, x: int, y: int) -> PlaceRoadResult:
        """Place a road when the tile is empty, buildable, and affordable."""
        tile = self._map.get_tile(x, y)
        if tile is None or not tile.is_empty():
            return PlaceRoadResult.TILE_OCCUPIED

        if not self._terrain.can_build(tile):
            return PlaceRoadResult.TERRAIN_TOO_STEEP

        if not self._economy.spend(self._road_construction_cost, "road construction"):
            return PlaceRoadResult.INSUFFICIENT_FUNDS

        tile.has_road = True
        self._built_roads.append([x, y])
        return PlaceRoadResult.SUCCESS
    
    def place_stop(self, x: int, y: int) -> ActionStopResult:
        """Place a stop at (x, y) and deduct its cost; return the result code."""
        can,ms = self._can_place_stop(x,y)
        if not can:
            return ms
        if not self.spend(self.STOP_CONSTRUCTION_COST, "stop construction"):
            return ActionStopResult.INSUFFICIENT_FUNDS
        
        tile = self._map.get_tile(x,y)
        stop = Stop(x, y)
        target = self._find_stop_target(x, y)
        if target is not None:
            stop.set_neighbour_object(target)
        tile.set_content(stop)
        self.add_stop(stop)
        return ms
    
    def demolish_stop(self, x: int, y: int) -> ActionStopResult:
        """Remove the stop at (x, y) if it is not part of a route."""
        can,ms = self.can_demolish_stop(x,y)
        if not can:
            return ms
        tile = self._map.get_tile(x,y)
        stop = tile.occupant
        if isinstance(stop, Stop):
            self.remove_stop(stop)
        tile.set_content(None)
        return ms

    # ── Vehicle purchase / sale ──────────────────────────────────

    def purchase_vehicle(self, vehicle) -> tuple[bool, str]:
        """Buy a vehicle if the player can afford it.

        The vehicle must already be instantiated (Bus or HeavyGoods).
        Its price is read from ``vehicle._price``.
        Returns (success, message).
        """
        price = vehicle._price
        if self._economy.player_capital < price:
            return False, "Insufficient funds"
        self._economy.spend (price,"vehicle purchase")
        self._owned_vehicles.append(vehicle)
        self._sync_bankruptcy_state()
        return True, "Vehicle purchased"

    def sell_vehicle(self, vehicle) -> tuple[bool, str]:
        """Sell an idle vehicle for a partial refund.

        Only vehicles in garage can be sold.
        Returns (success, message).
        """
        if vehicle not in self._owned_vehicles:
            return False, "Vehicle not owned"
        if vehicle._state != VehicleState.IN_GARAGE:
            return False, "Vehicle must be idle to sell"
        refund = int(vehicle._price * self.VEHICLE_SELL_RATIO)
        self._owned_vehicles.remove(vehicle)
        # self._economy.player_capital += refund
        self._economy.earn(refund,"vehicle sale")
        return True, f"Vehicle sold for ${refund}"

    def earn(self, amount: int, category: str = "delivery") -> None:
        """Add income to the player's capital."""
        # self._economy.player_capital += amount
        self._economy.earn( amount,category)

    def calculate_delivery_income(self, cargo, distance: float = 0.0) -> int:
        """Calculate income for a delivered cargo payload.

        Income scales with cargo amount, per-unit rate, and delivery distance.
        """
        if cargo is None:
            return 0
        base = cargo.amount * self.DELIVERY_RATES.get(type(cargo), 0)
        distance_multiplier = 1.0 + distance * 0.1  # +10% per tile traveled
        return int(base * distance_multiplier)

    def process_delivery(self, stop: Stop, vehicle) -> int:
        """Unload cargo at a stop and credit the resulting income."""
        distance = getattr(vehicle, '_delivery_distance', 0.0)
        self._ensure_stop_target(stop)
        cargo = stop.unload_vehicle(vehicle)
        if cargo is None:
            return 0
        neighbour = stop.get_neighbour_object()
        demand_multiplier = 1.0
        if isinstance(neighbour, CityData):
            ratio = neighbour.demand / CityData.DEMAND_CAP
            demand_multiplier = max(0.1, min(1.0, ratio))
        if hasattr(neighbour, "receive_cargo"):
            neighbour.receive_cargo(cargo)
        income = int(self.calculate_delivery_income(cargo, distance) * demand_multiplier)
        self.earn(income)
        if income > 0:
            self._recent_deliveries.append((income, float(stop.x), float(stop.y)))
        return income

    def consume_recent_deliveries(self) -> list[tuple[int, float, float]]:
        """Drain and return recent delivery events for UI feedback."""
        events = self._recent_deliveries
        self._recent_deliveries = []
        return events

    def _handle_stop_arrival(self, vehicle) -> None:
        """Called when a vehicle arrives at a route stop — unload then load."""
        route = getattr(vehicle, '_route', None)
        if route is None:
            return
        current_stop = route.get_current_stop(getattr(vehicle, "_route_index", 0))
        if current_stop is None:
            return
        # # Unload cargo and earn revenue
        # if getattr(vehicle, '_cargo', None) is not None:
        #     self.process_delivery(current_stop, vehicle)
        neighbour = current_stop.get_neighbour_object()
        cargo = getattr(vehicle, '_cargo', None)
        cargo_type = getattr(vehicle, '_cargo_type', None)

        if isinstance(neighbour, CityData):
            if cargo is not None:
                self.process_delivery(current_stop, vehicle)
            if getattr(vehicle, '_cargo', None) is None and cargo_type is Passenger:
                current_stop.load_vehicle(vehicle)
        elif isinstance(neighbour, FacilityData):
            if cargo is not None:
                from src.core.stop import CARGO_CLASS_TO_KEY
                cargo_key = CARGO_CLASS_TO_KEY.get(type(cargo))
                if cargo_key is not None and cargo_key in neighbour.consumes():
                    self.process_delivery(current_stop, vehicle)
            current_stop.load_vehicle(vehicle)

        else:
            if getattr(vehicle, '_cargo', None) is not None:
                self.process_delivery(current_stop, vehicle)
            current_stop.load_vehicle(vehicle)
        # # Load new cargo from the stop
        # current_stop.load_vehicle(vehicle)

    # ── Route management ─────────────────────────────────────────

    def create_route(self, stops: list[Stop]) -> tuple[Route | None, str]:
        """Validate and create a new route from the given stops.

        Returns (route, message). Route is None on failure.
        """
        ok, msg = RouteValidator.validate(stops, self._map)
        if not ok:
            return None, msg
        route = Route(stops, game_map=self._map, loop=True)
        self._routes.append(route)
        for stop in route.stops:
            stop.add_route(route)
        return route, "Route created"

    def get_route_vehicles(self, route: Route) -> list[Any]:
        """Return all owned vehicles currently assigned to the given route."""
        return [
            vehicle
            for vehicle in self._owned_vehicles
            if getattr(vehicle, "_route", None) is route
        ]

    def get_route_vehicle_count(self, route: Route) -> int:
        """Return the number of vehicles assigned to the given route."""
        return len(self.get_route_vehicles(route))

    def assign_vehicle_to_route(self, vehicle, route: Route) -> tuple[bool, str]:
        """Assign an owned vehicle to a managed route.

        The vehicle is placed at the first stop and begins traveling.
        """
        if vehicle not in self._owned_vehicles:
            return False, "Vehicle not owned"
        if route not in self._routes:
            return False, "Route not found"
        if not route.stops:
            return False, "Route has no stops"
        if getattr(vehicle, "_state", VehicleState.IN_GARAGE) != VehicleState.IN_GARAGE:
            return False, "Vehicle must be idle to assign"
        cargo_type = getattr(vehicle, "_cargo_type", None)
        if cargo_type is not None and not RouteValidator.accepts_cargo(route,cargo_type):
            return False, "Route has no matching cargo for this vehicle"
        vehicle._route = route
        vehicle._state = VehicleState.NORMAL
        self._reset_vehicle_route_progress(vehicle, route, snap_to_start=True)
        return True, "Vehicle assigned"

    def unassign_vehicle(self, vehicle) -> tuple[bool, str]:
        """Remove a vehicle from its route and idle it."""
        if vehicle not in self._owned_vehicles:
            return False, "Vehicle not owned"
        if vehicle._route is None:
            return False, "Vehicle has no route"
        self._clear_vehicle_route_assignment(vehicle)
        return True, "Vehicle unassigned"

    def stop_vehicle(self, vehicle) -> tuple[bool, str]:
        """Pause a vehicle in transit (keeps route assignment)."""
        if vehicle not in self._owned_vehicles:
            return False, "Vehicle not owned"
        if vehicle._state != VehicleState.NORMAL:
            return False, "Vehicle is not traveling"
        vehicle._state = VehicleState.IN_GARAGE
        return True, "Vehicle stopped"

    def resume_vehicle(self, vehicle) -> tuple[bool, str]:
        """Resume a stopped vehicle on its assigned route."""
        if vehicle not in self._owned_vehicles:
            return False, "Vehicle not owned"
        if vehicle._route is None:
            return False, "Vehicle has no route"
        if vehicle._state != VehicleState.IN_GARAGE:
            return False, "Vehicle is not idle"
        vehicle._state = VehicleState.NORMAL
        return True, "Vehicle resumed"

    def update_route(self, route: Route, stops: list[Stop]) -> tuple[bool, str]:
        """Replace the stops of an existing route and repath assigned vehicles."""
        if route not in self._routes:
            return False, "Route not found"

        ok, msg = RouteValidator.validate(stops, self._map)
        if not ok:
            return False, msg

        old_stops = list(route.stops)
        for stop in old_stops:
            stop.remove_route(route)

        route.replace_stops(stops, self._map)
        for stop in route.stops:
            stop.add_route(route)

        for vehicle in self.get_route_vehicles(route):
            self._reset_vehicle_route_progress(vehicle, route)

        return True, "Route updated"

    def delete_route(self, route: Route) -> None:
        """Remove a route and idle all vehicles assigned to it."""
        for vehicle in self.get_route_vehicles(route):
            self._clear_vehicle_route_assignment(vehicle)
        for stop in route.stops:
            stop.remove_route(route)
        if route in self._routes:
            self._routes.remove(route)

    def get_route_by_id(self, route_id: int) -> Route | None:
        """Return the route with the given id, or None if not found."""
        for route in self._routes:
            if route.id == route_id:
                return route
        return None

    def _clear_vehicle_route_assignment(self, vehicle) -> None:
        vehicle._route = None
        vehicle._route_index = 0
        vehicle._waypoint_index = 1
        vehicle._state = VehicleState.IN_GARAGE
        vehicle._cargo = None
        vehicle._delivery_distance = 0.0

    def _reset_vehicle_route_progress(
        self,
        vehicle,
        route: Route,
        *,
        snap_to_start: bool = False,
    ) -> None:
        if not route.stops:
            vehicle._route_index = 0
            vehicle._waypoint_index = 1
            return

        if snap_to_start or not route.path_segments:
            first_stop = route.stops[0]
            vehicle._current_position = (float(first_stop.x), float(first_stop.y))
            vehicle._route_index = 0
            vehicle._waypoint_index = 1
            return

        nearest = self._find_nearest_route_waypoint(route, vehicle._current_position)
        if nearest is None:
            first_stop = route.stops[0]
            vehicle._current_position = (float(first_stop.x), float(first_stop.y))
            vehicle._route_index = 0
            vehicle._waypoint_index = 1
            return

        segment_index, waypoint_index, point = nearest
        vehicle._current_position = (float(point[0]), float(point[1]))
        vehicle._route_index = segment_index
        vehicle._waypoint_index = waypoint_index

    @staticmethod
    def _find_nearest_route_waypoint(
        route: Route,
        position: tuple[float, float],
    ) -> tuple[int, int, tuple[int, int]] | None:
        best_match: tuple[int, int, tuple[int, int]] | None = None
        best_distance: float | None = None

        for segment_index, segment in enumerate(route.path_segments):
            if not segment:
                continue
            final_index = max(1, len(segment) - 1)
            for point_index, point in enumerate(segment):
                distance = (
                    (float(point[0]) - float(position[0])) ** 2
                    + (float(point[1]) - float(position[1])) ** 2
                )
                if best_distance is not None and distance >= best_distance:
                    continue
                best_distance = distance
                waypoint_index = min(max(1, point_index + 1), final_index)
                best_match = (segment_index, waypoint_index, point)

        return best_match
    def consume_city_growth(self):
        """Drain and return the list of cities that grew since the last call."""
        cities = self._pending_city_growth
        self._pending_city_growth = []
        return cities

    def save_game_state(self, filepath: str) -> None:
        """Persist the current state to disk."""
        from src.infra.persistence import Persistence

        Persistence().save_state(self, filepath)

    @classmethod
    def load_game_state(cls, filepath: str) -> GameState:
        """Load and return a saved game state from disk."""
        from src.infra.persistence import Persistence

        return Persistence().load_state(filepath)

    def to_dict(self) -> dict[str, Any]:
        """Convert the runtime state into a JSON-serializable payload."""
        return {
            "player_capital": self._economy.player_capital,
            "owned_vehicles": [
                self._serialize_vehicle(vehicle) for vehicle in self._owned_vehicles
            ],
            "built_roads": self._serialize_json_value(self._built_roads),
            "demands": self._serialize_json_value(self._demands),
            "running": self._running,
            "speed": self._speed.name,
            "is_over": self._is_over,
            "elapsed_game_time": self._elapsed_game_time,
            "tick_count": self._tick_count,
            "routes": [self._serialize_route(route) for route in self._routes],
            "income_log": self._serialize_json_value(self._economy._income_log),
            "expense_log": self._serialize_json_value(self._economy.expense_log),
            "total_income": self._economy.total_income,
            "total_expenses": self._economy.total_expenses,
            "map": self._serialize_map(self._map),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> GameState:
        """Rebuild a ``GameState`` instance from persisted data."""
        state = cls(
            game_map=cls._deserialize_map(payload.get("map", {})),
            player_capital=int(payload.get("player_capital", cls.INITIAL_CAPITAL)),
            owned_vehicles=[],
            built_roads=list(payload.get("built_roads", [])),
            demands=list(payload.get("demands", [])),
            running=bool(payload.get("running", True)),
            speed=SpeedType[payload.get("speed", SpeedType.NORMAL.name)],
            is_over=bool(payload.get("is_over", False)),
            elapsed_game_time=float(payload.get("elapsed_game_time", 0.0)),
            tick_count=int(payload.get("tick_count", 0)),
        )
        state._restore_loaded_stops()
        route_lookup = state._restore_loaded_routes(payload.get("routes", []))
        state._restore_loaded_vehicles(payload.get("owned_vehicles", []), route_lookup)
        state._economy._income_log = {
            str(key): float(value)
            for key, value in payload.get("income_log", {}).items()
        }
        state._economy._expense_log = {
            str(key): float(value)
            for key, value in payload.get("expense_log", {}).items()
        }
        state._economy._total_income = float(payload.get("total_income", 0.0))
        state._economy._total_expenses = float(payload.get("total_expenses", 0.0))
        return state

    def _restore_loaded_stops(self) -> None:
        self._stops = []
        for tile in self._map:
            stop = tile.occupant
            if not isinstance(stop, Stop):
                continue
            self.add_stop(stop)
            self._ensure_stop_target(stop)

    def _restore_loaded_routes(
        self, route_payloads: list[dict[str, Any]]
    ) -> dict[int, Route]:
        self._routes = []
        stop_lookup = {(stop.x, stop.y): stop for stop in self._stops}
        route_lookup: dict[int, Route] = {}
        max_route_id = 0

        for payload in route_payloads:
            stop_positions = payload.get("stops", [])
            stops = [
                stop_lookup[(int(pos[0]), int(pos[1]))]
                for pos in stop_positions
                if (int(pos[0]), int(pos[1])) in stop_lookup
            ]
            if len(stops) != len(stop_positions):
                continue

            route = Route(
                stops,
                game_map=self._map,
                loop=bool(payload.get("loop", True)),
            )
            route.id = int(payload.get("id", route.id))
            route.current_index = min(
                max(0, int(payload.get("current_index", 0))),
                max(0, len(route.stops) - 1),
            )
            self._routes.append(route)
            route_lookup[route.id] = route
            max_route_id = max(max_route_id, route.id)

            for stop in route.stops:
                stop.add_route(route)

        Route._next_id = max(Route._next_id, max_route_id + 1)
        return route_lookup

    def _restore_loaded_vehicles(
        self,
        vehicle_payloads: list[dict[str, Any]],
        route_lookup: dict[int, Route],
    ) -> None:
        self._owned_vehicles = []
        for payload in vehicle_payloads:
            vehicle = self._deserialize_vehicle(payload, route_lookup)
            if vehicle is not None:
                self._owned_vehicles.append(vehicle)

    @property
    def is_low_funds(self) -> bool:
        """Return True when player capital is below the low-funds warning threshold."""
        return self._economy.player_capital < self.LOW_FUNDS_THRESHOLD

    @property
    def is_critical_funds(self) -> bool:
        """Return True when player capital is critically low (near bankruptcy)."""
        return self._economy.is_critical_funds

    def check_low_funds_warning(self) -> str | None:
        """Return a warning message the first time funds drop below threshold.

        Returns None if no new warning needs to be shown.
        """
        if self._economy.player_capital < self.LOW_FUNDS_THRESHOLD and not self._low_funds_warned:
            self._low_funds_warned = True
            return "WARNING: Low funds!"
        if self._economy.player_capital >= self.LOW_FUNDS_THRESHOLD:
            self._low_funds_warned = False
        return None

    # def _check_bankruptcy(self) -> None:
    #     """End the game once the player's capital drops below zero."""
    #     if self._economy.player_capital < 0:
    #         self._is_over = True

    def can_demolish_stop(self, x: int, y: int) -> tuple[bool, ActionStopResult]:
        """Return (True, SUCCESS) if the stop at (x,y) can be demolished, else (False, reason)."""
        tile = self._map.get_tile(x,y)
        if tile is None:
            return False, ActionStopResult.NO_TILE
        stop = tile.occupant
        if tile.occupant is None or not isinstance(stop,Stop):
            return False, ActionStopResult.NO_STOP
        if stop.is_part_of_route():
            return False, ActionStopResult.CANT_REMOVE_IN_ROUTE
        return True, ActionStopResult.SUCCESS
    
    def _can_place_stop(self, x: int, y: int) -> tuple[bool, ActionStopResult]:
        tile = self._map.get_tile(x,y)

        if tile is None:
            return False, ActionStopResult.NO_TILE
        if not tile.has_road:
            return False, ActionStopResult.NO_ROAD
        if tile.occupant is not None and not isinstance(tile.occupant, Plain):
            return False, ActionStopResult.TILE_OCCUPIED
        if not self._is_valid_stop_target(x, y):
            return False, ActionStopResult.NOT_NEAR_CITY_OR_FACILITY
        return True, ActionStopResult.SUCCESS
    def _is_valid_stop_target(self, x: int, y: int) -> bool:
        return self._find_stop_target(x, y) is not None

    def _ensure_stop_target(self, stop: Stop):
        target = stop.get_neighbour_object()
        if target is None:
            target = self._find_stop_target(stop.position[0], stop.position[1])
            if target is not None:
                stop.set_neighbour_object(target)
        return target

    def _find_stop_target(self, x: int, y: int):
        for neighbor_tile in self._map.get_neighbors(x, y):
            target = self._find_location_at_tile(neighbor_tile.x, neighbor_tile.y)
            if target is not None:
                return target
        return None

    def _find_location_at_tile(self, x: int, y: int):
        for city in self._map.cities:
            if self._location_contains_tile(city, x, y):
                return city

        for facility in self._map.facilities:
            if self._location_contains_tile(facility, x, y):
                return facility

        return None

    def _location_contains_tile(self, location, x: int, y: int) -> bool:
        return location.contains_tile(x, y)

    @classmethod
    def _serialize_json_value(cls, value: Any) -> Any:
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        if isinstance(value, Enum):
            return value.name
        if isinstance(value, list):
            return [cls._serialize_json_value(item) for item in value]
        if isinstance(value, tuple):
            return [cls._serialize_json_value(item) for item in value]
        if isinstance(value, dict):
            return {
                str(key): cls._serialize_json_value(item)
                for key, item in value.items()
            }
        raise TypeError(
            f"Unsupported value in GameState serialization: {type(value).__name__}"
        )

    @classmethod
    def _serialize_route(cls, route: Route) -> dict[str, Any]:
        return {
            "id": route.id,
            "loop": route.loop,
            "current_index": route.current_index,
            "stops": [[stop.x, stop.y] for stop in route.stops],
        }

    @classmethod
    def _serialize_vehicle(cls, vehicle) -> dict[str, Any]:
        return {
            "kind": cls._vehicle_kind(vehicle),
            "vehicle_type": cls._vehicle_type_name(vehicle),
            "direction": int(getattr(vehicle, "_direction", 0)),
            "current_position": [
                float(getattr(vehicle, "_current_position", (0.0, 0.0))[0]),
                float(getattr(vehicle, "_current_position", (0.0, 0.0))[1]),
            ],
            "gasoline_liters": float(getattr(vehicle, "_gasoline_liters", 0.0)),
            "age": int(getattr(vehicle, "_age", 0)),
            "maintenance_level": float(getattr(vehicle, "_maintenance_level", 0.0)),
            "state": getattr(
                getattr(vehicle, "_state", VehicleState.IN_GARAGE),
                "name",
                VehicleState.IN_GARAGE.name,
            ),
            "sprite_col": int(getattr(vehicle, "_sprite_col", 0)),
            "waypoint_index": int(getattr(vehicle, "_waypoint_index", 1)),
            "route_index": int(getattr(vehicle, "_route_index", 0)),
            "delivery_distance": float(getattr(vehicle, "_delivery_distance", 0.0)),
            "route_id": getattr(getattr(vehicle, "_route", None), "id", None),
            "cargo_type": cls._serialize_vehicle_cargo_type(
                getattr(vehicle, "_cargo_type", None)
            ),
            "cargo": cls._serialize_entity(getattr(vehicle, "_cargo", None)),
        }

    @classmethod
    def _deserialize_vehicle(
        cls,
        payload: dict[str, Any],
        route_lookup: dict[int, Route],
    ):
        kind = str(payload.get("kind", ""))
        current_position_raw = payload.get("current_position", [0.0, 0.0])
        current_position = (
            float(current_position_raw[0]),
            float(current_position_raw[1]),
        )
        direction = int(payload.get("direction", 0))

        if kind == "Bus":
            vehicle = Bus(
                direction=direction,
                current_position=current_position,
                vehicle_type=BusType[str(payload["vehicle_type"])],
                cargo_type=cls._deserialize_vehicle_cargo_type(
                    payload.get("cargo_type")
                ),
            )
        elif kind == "HeavyGoods":
            vehicle = HeavyGoods(
                direction=direction,
                current_position=current_position,
                vehicle_type=HeavyGoodsType[str(payload["vehicle_type"])],
                cargo_type=cls._deserialize_vehicle_cargo_type(
                    payload.get("cargo_type")
                ),
            )
        else:
            return None

        vehicle._gasoline_liters = float(
            payload.get("gasoline_liters", vehicle._gasoline_capacity)
        )
        vehicle._age = int(payload.get("age", 0))
        vehicle._maintenance_level = float(payload.get("maintenance_level", 0.0))
        vehicle._state = VehicleState[
            str(payload.get("state", VehicleState.IN_GARAGE.name))
        ]
        vehicle._sprite_col = int(payload.get("sprite_col", 0))
        vehicle._waypoint_index = max(1, int(payload.get("waypoint_index", 1)))
        vehicle._route_index = max(0, int(payload.get("route_index", 0)))
        vehicle._delivery_distance = float(payload.get("delivery_distance", 0.0))
        vehicle._cargo = cls._deserialize_entity(payload.get("cargo"))
        route_id = payload.get("route_id")
        vehicle._route = route_lookup.get(int(route_id)) if route_id is not None else None
        vehicle._just_arrived = False
        return vehicle

    @classmethod
    def _serialize_vehicle_cargo_type(cls, cargo_type: type | None) -> str | None:
        if cargo_type is None:
            return None
        return cargo_type.__name__

    @classmethod
    def _deserialize_vehicle_cargo_type(cls, cargo_type_name: Any) -> type | None:
        if cargo_type_name is None:
            return None
        return cls._ENTITY_NAME_TO_CLASS.get(str(cargo_type_name))

    @classmethod
    def _serialize_entity(cls, entity) -> dict[str, Any] | None:
        if entity is None:
            return None
        return {
            "type": type(entity).__name__,
            "amount": float(getattr(entity, "amount", 0.0)),
        }

    @classmethod
    def _deserialize_entity(cls, payload: dict[str, Any] | None):
        if payload is None:
            return None
        entity_class = cls._ENTITY_NAME_TO_CLASS.get(str(payload.get("type")))
        if entity_class is None:
            return None
        return entity_class(float(payload.get("amount", 0.0)))

    @staticmethod
    def _vehicle_kind(vehicle) -> str:
        if isinstance(vehicle, Bus):
            return "Bus"
        if isinstance(vehicle, HeavyGoods):
            return "HeavyGoods"
        raise TypeError(f"Unsupported vehicle type: {type(vehicle).__name__}")

    @staticmethod
    def _vehicle_type_name(vehicle) -> str:
        name = getattr(vehicle, "_name", None)
        for vehicle_type in BusType:
            if vehicle_type.filename == name:
                return vehicle_type.name
        for vehicle_type in HeavyGoodsType:
            if vehicle_type.filename == name:
                return vehicle_type.name
        raise TypeError(f"Unsupported vehicle variant: {name}")

    @staticmethod
    def _serialize_map(game_map: Map) -> dict[str, Any]:
        return {
            "width": game_map.width,
            "height": game_map.height,
            "tiles": [
                [GameState._serialize_tile(tile) for tile in row]
                for row in game_map.tiles
            ],
            "cities": [GameState._serialize_city(city) for city in game_map.cities],
            "facilities": [
                GameState._serialize_facility(facility)
                for facility in game_map.facilities
            ],
        }

    @staticmethod
    def _serialize_city(city: CityData) -> dict[str, Any]:
        return {
            "x": city.x,
            "y": city.y,
            "rows": city.rows,
            "cols": city.cols,
            "name": city.name,
            "population": city.population,
            "demand": city.demand,
            "waiting_passengers": city._waiting_passengers,
            "expanded_tiles": [list(t) for t in city._expanded_tiles],
            "road_positions": [list(t) for t in city._road_positions],
            "recent_traffic": city._recent_traffic,
            "expansion_progress": city._expansion_progress,
        }

    @staticmethod
    def _serialize_facility(facility: FacilityData) -> dict[str, Any]:
        return {
            "x": facility.x,
            "y": facility.y,
            "rows": facility.rows,
            "cols": facility.cols,
            "name": facility.name,
            "facility_type": facility.facility_type,
            "demand": facility.demand,
            "storage": dict(facility.storage),
            "pulse_timer": facility.pulse_timer,
        }

    @staticmethod
    def _serialize_tile(tile: Tile) -> dict[str, Any]:
        occupant_payload: dict[str, Any] | None = None
        if tile.occupant is not None:
            if isinstance(tile.occupant, Plain):
                occupant_payload = {
                    "type": "Plain",
                    "x": tile.occupant.x,
                    "y": tile.occupant.y,
                }
            elif isinstance(tile.occupant, Stop):
                occupant_payload = {
                    "type": "Stop",
                    "x": tile.occupant.x,
                    "y": tile.occupant.y,
                    "frame_height": tile.occupant.frame_height,
                    "frame_width": tile.occupant.frame_width,
                    "inventory": {
                        str(cargo_type): float(amount)
                        for cargo_type, amount in tile.occupant.inventory.items()
                    },
                }
            else:
                raise TypeError(
                    "Persistence currently supports Plain and Stop tile occupants only."
                )

        return {
            "x": tile.x,
            "y": tile.y,
            "height": tile.height,
            "has_road": tile.has_road,
            "occupant": occupant_payload,
        }

    @staticmethod
    def _deserialize_map(payload: dict[str, Any]) -> Map:
        width = int(payload.get("width", 0))
        height = int(payload.get("height", 0))
        game_map = Map(width=width, height=height)

        tiles_payload = payload.get("tiles", [])
        game_map._tiles = [
            [GameState._deserialize_tile(tile_data) for tile_data in row]
            for row in tiles_payload
        ]

        game_map._cities = [
            GameState._deserialize_city(city_data)
            for city_data in payload.get("cities", [])
        ]
        game_map._facilities = [
            GameState._deserialize_facility(facility_data)
            for facility_data in payload.get("facilities", [])
        ]
        return game_map

    @staticmethod
    def _deserialize_city(payload: dict[str, Any]) -> CityData:
        city = CityData(
            x=int(payload["x"]),
            y=int(payload["y"]),
            rows=int(payload["rows"]),
            cols=int(payload["cols"]),
            name=str(payload["name"]),
            population=int(payload.get("population", 0)),
            demand=int(payload.get("demand", 100)),
        )
        city._waiting_passengers = float(payload.get("waiting_passengers", 0.0))
        city._expanded_tiles = {
            (int(pos[0]), int(pos[1])) for pos in payload.get("expanded_tiles", [])
        }
        road_positions = payload.get("road_positions")
        if road_positions is not None:
            city._road_positions = {
                (int(pos[0]), int(pos[1])) for pos in road_positions
            }
        city._recent_traffic = float(payload.get("recent_traffic", 0.0))
        city._expansion_progress = float(payload.get("expansion_progress", 0.0))
        return city

    @staticmethod
    def _deserialize_facility(payload: dict[str, Any]) -> FacilityData:
        facility = FacilityData(
            x=int(payload["x"]),
            y=int(payload["y"]),
            rows=int(payload["rows"]),
            cols=int(payload["cols"]),
            name=str(payload["name"]),
            facility_type=str(payload["facility_type"]),
            demand=int(payload.get("demand", 50)),
            storage={k: float(v) for k, v in payload.get("storage", {}).items()},
        )
        facility.pulse_timer = float(payload.get("pulse_timer", 0.0))
        return facility

    @staticmethod
    def _deserialize_tile(payload: dict[str, Any]) -> Tile:
        tile = Tile(
            x=int(payload["x"]),
            y=int(payload["y"]),
            height=float(payload.get("height", 0.0)),
        )
        tile.has_road = bool(payload.get("has_road", False))

        occupant_payload = payload.get("occupant")
        if occupant_payload is not None:
            occupant_type = occupant_payload.get("type")
            if occupant_type == "Plain":
                tile.set_content(Plain(tile.x, tile.y))
            elif occupant_type == "Stop":
                stop = Stop(
                    int(occupant_payload.get("x", tile.x)),
                    int(occupant_payload.get("y", tile.y)),
                    int(
                        occupant_payload.get(
                            "frame_height",
                            Stop.DEFAULT_FRAME_HEIGHT,
                        )
                    ),
                    int(
                        occupant_payload.get(
                            "frame_width",
                            Stop.DEFAULT_FRAME_WIDTH,
                        )
                    ),
                )
                stop.restore_inventory(
                    {
                        str(cargo_type): float(amount)
                        for cargo_type, amount in occupant_payload.get(
                            "inventory",
                            {},
                        ).items()
                    }
                )
                tile.set_content(stop)
            else:
                raise ValueError(
                    f"Unsupported occupant type in save data: {occupant_type}"
                )

        return tile
        
class Economy:
    """Tracks player capital, income, and expenses."""

    LOW_FUNDS_THRESHOLD = 1_000
    CRITICAL_FUNDS_THRESHOLD = 500

    def __init__(self, player_capital: int) -> None:
        self._player_capital = player_capital
        self._income_log: dict[str, float] = {}
        self._expense_log: dict[str, float] = {}
        self._total_income: float = 0.0
        self._total_expenses: float = 0.0
        self._low_funds_warned = False
        self._is_over = False

    @property
    def player_capital(self) -> int:
        return self._player_capital
    @player_capital.setter
    def player_capital(self,amound) -> None:
        self._player_capital = amound

    @property
    def is_over(self) -> bool:
        return self._is_over
    

    @property
    def is_low_funds(self) -> bool:
        return self._player_capital < self.LOW_FUNDS_THRESHOLD

    @property
    def is_critical_funds(self) -> bool:
        return self._player_capital < self.CRITICAL_FUNDS_THRESHOLD
    
    @property
    def expense_log(self) -> dict[str, float]:
        return self._expense_log
    @property
    def income_log(self) -> dict[str, float]:
        return self._income_log
    @property
    def total_income(self) -> float:
        return self._total_income
    @property
    def total_expenses(self) -> float:
        return self._total_expenses
    @total_expenses.setter
    def total_expenses(self,amound) -> None:
        self._total_expenses = amound


    def spend(self, amount: int, category: str = "other") -> bool:
        """Deduct amount if affordable; return False if insufficient funds."""
        if amount < 0:
            raise ValueError("amount must be non-negative")
        if self._player_capital < amount:
            return False
        self.spend_direct(amount, category)
        return True

    def spend_direct(self, amount: float, category: str) -> None:
        """Deduct amount unconditionally (e.g. maintenance that can bankrupt)."""
        self._player_capital -= amount
        self._record_expense(category, amount)
        self._check_bankruptcy()

    def earn(self, amount: int, category: str = "delivery") -> None:
        """Add income to player capital."""
        self._player_capital += amount
        self._record_income(category, amount)

    def check_low_funds_warning(self) -> str | None:
        """Return a warning message the first time funds drop below threshold."""
        if self._player_capital < self.LOW_FUNDS_THRESHOLD and not self._low_funds_warned:
            self._low_funds_warned = True
            return "WARNING: Low funds!"
        if self._player_capital >= self.LOW_FUNDS_THRESHOLD:
            self._low_funds_warned = False
        return None

    def _record_expense(self, category: str, amount: float) -> None:
        self._expense_log[category] = self._expense_log.get(category, 0) + amount
        self._total_expenses += amount

    def _record_income(self, category: str, amount: float) -> None:
        self._income_log[category] = self._income_log.get(category, 0) + amount
        self._total_income += amount

    def _check_bankruptcy(self) -> None:
        if self._player_capital < 0:
            self._is_over = True
    def refund(self, amount: float, category: str = "refund") -> None:
        self.earn(amount, category)