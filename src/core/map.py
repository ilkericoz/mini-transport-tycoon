"""Map — the 2D grid of tiles."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import ClassVar, Iterator
import random

from src.core.entities import Passenger, Rice, Steel
from src.core.tile import Plain, Tile


@dataclass
class CityData:
    """Lightweight placement data for a city (no sprites)."""
    x: int
    y: int
    rows: int
    cols: int
    name: str
    population: int = 0
    demand: int = 100
    _waiting_passengers: float = field(default=0.0, init=False, repr=False)
    _expanded_tiles: set[tuple[int, int]] = field(default_factory=set, init=False, repr=False)
    _road_positions: set[tuple[int, int]] = field(default_factory=set, init=False, repr=False)
    _recent_traffic: float = field(default=0.0, init=False, repr=False)
    _expansion_progress: float = field(default=0.0, init=False, repr=False)
    _demand_regen_accumulator: float = field(default=0.0, init=False, repr=False)
    _last_new_road: tuple[int, int] | None = None

    PASSENGER_RATE: ClassVar[float] = 0.5   # passengers generated per production tick per 100 pop
    MAX_PASSENGERS: ClassVar[float] = 20.0  # cap per tick
    GROWTH_RATE: ClassVar[float] = 0.01
    TRAFFIC_NORMALIZATION: ClassVar[float] = 10.0
    EXPANSION_THRESHOLD: ClassVar[float] = 1.0
    MAX_POPULATION: ClassVar[float] = 1000.0
    DEMAND_REGEN_RATE: ClassVar[float] = 0.5   # units regenerated per growth cycle
    DEMAND_CAP: ClassVar[int] = 100
    DELIVERY_POPULATION_RATES: ClassVar[dict[type, float]] = {
        Rice: 0.2,
        Steel: 0.1,
        Passenger: 0.05,
    }

    CARDINAL_DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    MAX_ROAD_EXPANSIONS = 2

    def __post_init__(self) -> None:
        """Generate the initial cross-road pattern after dataclass field initialisation."""
        self._road_positions = self._generate_cross_roads()

    def _generate_cross_roads(self) -> set[tuple[int, int]]:
        """Return tile positions for a '+' shaped road through the centre of this city."""
        road_positions: set[tuple[int, int]] = set()
        mid_row = self.rows // 2
        mid_col = self.cols // 2

        for row in range(self.rows):
            for col in range(self.cols):
                if row == mid_row or col == mid_col:
                    road_positions.add((self.x + col, self.y + row))

        return road_positions

    def get_tiles(self) -> list[tuple[int, int]]:
        """Return all (x, y) grid positions occupied by this city, including expansions."""
        tiles = {
            (self.x + col, self.y + row)
            for row in range(self.rows)
            for col in range(self.cols)
        }
        tiles.update(self._expanded_tiles)
        return sorted(tiles, key=lambda pos: (pos[1], pos[0]))

    def contains_tile(self, x: int, y: int) -> bool:
        """Return True if (x, y) is within this city's core grid or its expanded tiles."""
        if self.x <= x < self.x + self.cols and self.y <= y < self.y + self.rows:
            return True
        return (x, y) in self._expanded_tiles

    def is_road(self, x: int, y: int) -> bool:
        """Return True if (x, y) is one of this city's internal road tiles."""
        return (x, y) in self._road_positions

    @property
    def waiting_passengers(self) -> float:
        """Passengers currently waiting at this city for transport."""
        return self._waiting_passengers

    def generate_passengers(self) -> float:
        """Return how many passengers this city produces this production tick."""
        if self.population <= 0:
            return 0.0
        return min(self.population / 100.0 * self.PASSENGER_RATE, self.MAX_PASSENGERS)

    def generate_passenger_demand(self, ratio: float = 0.1):
        """Add waiting passengers proportional to population and return the entity."""
        from src.core.entities import Passenger

        amount = max(0.0, self.population * ratio)
        self._waiting_passengers += amount
        return Passenger(amount)

    def take_waiting_passengers(self, amount: float):
        """Remove up to amount waiting passengers and return a Passenger entity."""
        from src.core.entities import Passenger

        taken = min(max(amount, 0), self._waiting_passengers)
        self._waiting_passengers -= taken
        if taken <= 0:
            return None
        return Passenger(taken)

    def update(self, supply_factor: float = 1.0) -> None:
        """Advance population growth and demand regeneration for one production tick."""
        growth = self.population * self.GROWTH_RATE * max(supply_factor, 0.0)
        self.population = min(self.population + growth, self.MAX_POPULATION)

        self._demand_regen_accumulator += self.DEMAND_REGEN_RATE
        whole = int(self._demand_regen_accumulator)
        if whole > 0:
            self.demand = min(self.DEMAND_CAP, self.demand + whole)
            self._demand_regen_accumulator -= whole

    def record_delivery(self, amount: float) -> None:
        """Record a cargo delivery, contributing to the next growth cycle."""
        if amount > 0:
            self._recent_traffic += amount / self.TRAFFIC_NORMALIZATION

    def consume_growth_traffic(self) -> float:
        """Drain and return the accumulated delivery traffic score."""
        traffic = self._recent_traffic
        self._recent_traffic = 0.0
        return traffic

    def apply_growth_cycle(self, game_map: Map | None = None, *, idle_traffic: float = 0.0) -> bool:
        """Run one growth cycle; return True if the city expanded onto new tiles."""
        traffic_level = self.consume_growth_traffic()
        self.update(supply_factor=max(idle_traffic, traffic_level))
        if game_map is None or traffic_level <= 0:
            return False

        self._expansion_progress += traffic_level
        if self._expansion_progress < self.EXPANSION_THRESHOLD:
            return False

        expanded = self.expand(game_map)
        if expanded:
            self._expansion_progress = max(
                0.0, self._expansion_progress - self.EXPANSION_THRESHOLD
            )
        return expanded

    def grow(self, traffic_level: float = 1.0, game_map: Map | None = None) -> bool:
        """Update population and attempt tile expansion; return True if expanded."""
        self.update(supply_factor=max(traffic_level, 0.0))
        if game_map is None or traffic_level <= 0:
            return False
        return self.expand(game_map)

    def _is_blocked_by_other_location(self, game_map: Map, x: int, y: int) -> bool:
        for city in game_map.cities:
            if city is self:
                continue
            if city.contains_tile(x, y):
                return True

        for facility in game_map.facilities:
            if facility.x <= x < facility.x + facility.cols and facility.y <= y < facility.y + facility.rows:
                return True

        return False

    def expand(self, game_map: Map) -> bool:
        """Try to expand onto one adjacent tile; return True if a tile was claimed."""
        if self._expand_from_recent_road(game_map):
            return True

        return self._expand_general(game_map)



    def _expand_from_recent_road(self, game_map: Map) -> bool:
        if self._last_new_road is None:
            return False

        rx, ry = self._last_new_road
        directions = list(self.CARDINAL_DIRECTIONS)
        random.shuffle(directions)

        built = 0

        for dx, dy in directions:
            if built >= self.MAX_ROAD_EXPANSIONS:
                break

            x, y = rx + dx, ry + dy

            if not self._is_valid_expansion_tile(game_map, x, y):
                continue

            self._expanded_tiles.add((x, y))
            built += 1

        self._last_new_road = None
        return built > 0
    
    def _expand_general(self, game_map: Map) -> bool:
        candidates = self._get_expansion_candidates()

        for x, y in sorted(candidates, key=self._expansion_priority):
            if not self._is_valid_expansion_tile(game_map, x, y):
                continue

            self._expanded_tiles.add((x, y))

            if self._touches_road(x, y):
                self._road_positions.add((x, y))
                self._last_new_road = (x, y)

            return True

        return False
    
    def _get_expansion_candidates(self) -> set[tuple[int, int]]:
        occupied = set(self.get_tiles())
        candidates = set()

        for x, y in occupied:
            for dx, dy in self.CARDINAL_DIRECTIONS:
                pos = (x + dx, y + dy)
                if pos not in occupied:
                    candidates.add(pos)

        return candidates
    
    def _is_valid_expansion_tile(self, game_map: Map, x: int, y: int) -> bool:
        if not game_map.in_bounds(x, y):
            return False

        if self._is_blocked_by_other_location(game_map, x, y):
            return False

        tile = game_map.get_tile(x, y)
        if tile is None or tile.has_road:
            return False

        occupant = tile.occupant
        if occupant is not None and not isinstance(occupant, Plain):
            return False

        return True
    
    def _expansion_priority(self, pos: tuple[int, int]) -> tuple[int, int, int]:
        x, y = pos
        return (
            0 if self._touches_road(x, y) else 1,
            y,
            x,
        )


    def _touches_road(self, x: int, y: int) -> bool:
        return any(
            (x + dx, y + dy) in self._road_positions
            for dx, dy in self.CARDINAL_DIRECTIONS
        )


    def receive_cargo(self, entity) -> None:
        """Process an incoming cargo delivery: update demand and population."""
        amount = getattr(entity, "amount", 0.0)
        population_rate = self.DELIVERY_POPULATION_RATES.get(type(entity))
        if amount <= 0 or population_rate is None:
            return

        self.demand = max(0, self.demand - int(amount))
        self.record_delivery(amount)
        self.population += amount * population_rate


@dataclass
class FacilityData:
    """Lightweight placement data for a facility (no sprites)."""
    x: int
    y: int
    rows: int
    cols: int
    name: str
    facility_type: str  # e.g. "farm", "mine", "steel_mill"
    demand: int = 50
    storage: dict[str, float] = field(default_factory=dict)  # cargo_type (str) -> float
    pulse_timer: float = field(default=0.0, init=False, repr=False)

    MAX_STORAGE: ClassVar[int] = 20
    PULSE_DURATION: ClassVar[float] = 0.6
    _PRODUCTION: ClassVar[dict] = {
        "farm": {"rice": 1.0},
        "mine": {"iron_ore": 1.0},
        "steel_mill": {"steel": 1.0},
    }
    _CONSUMES: ClassVar[dict] = {
        "steel_mill": {"iron_ore": 2.0},
    }

    def get_tiles(self) -> list[tuple[int, int]]:
        """Return all (x, y) positions covered by this facility's footprint."""
        return [
            (self.x + col, self.y + row)
            for row in range(self.rows)
            for col in range(self.cols)
        ]

    def contains_tile(self, x: int, y: int) -> bool:
        """Return True if (x, y) is within this facility's bounding box."""
        return self.x <= x < self.x + self.cols and self.y <= y < self.y + self.rows

    def produces(self) -> dict[str, float]:
        """Return output cargo types and amounts per production tick."""
        return dict(self._PRODUCTION.get(self.facility_type, {}))

    def consumes(self) -> dict[str, float]:
        """Return input cargo types and amounts consumed per production tick."""
        return dict(self._CONSUMES.get(self.facility_type, {}))

    def can_produce(self) -> bool:
        """Return True if the facility has sufficient inputs and output capacity."""
        outputs = self.produces()
        if not outputs:
            return False

        for mat, amt in self.consumes().items():
            if self.storage.get(mat, 0.0) < amt:
                return False

        for mat, amt in outputs.items():
            if self.storage.get(mat, 0.0) + amt > self.MAX_STORAGE:
                return False

        return True

    def produce(self) -> bool:
        """Run one production tick when inputs and output capacity allow it."""
        if not self.can_produce():
            return False

        for mat, amt in self.consumes().items():
            self.storage[mat] = self.storage.get(mat, 0.0) - amt
        for mat, amt in self.produces().items():
            self.storage[mat] = self.storage.get(mat, 0.0) + amt

        return True

    def output_stockpile(self) -> float:
        """Return total stored output cargo waiting to be picked up."""
        return sum(self.storage.get(cargo_type, 0.0) for cargo_type in self.produces())

    def take_output_cargo(self, cargo_type: str, amount: float) -> float:
        """Remove up to amount of cargo_type from output storage; return amount taken."""
        if cargo_type not in self.produces() or amount <= 0:
            return 0.0

        available = self.storage.get(cargo_type, 0.0)
        taken = min(amount, available)
        self.storage[cargo_type] = available - taken
        return taken

    def receive_cargo(self, entity) -> None:
        """Accept delivered input cargo into storage (up to MAX_STORAGE)."""
        from src.core.stop import CARGO_CLASS_TO_KEY

        cargo_type = CARGO_CLASS_TO_KEY.get(type(entity))
        if cargo_type is None or cargo_type not in self.consumes():
            return
        amount = getattr(entity, "amount", 0.0)
        if amount <= 0:
            return
        current = self.storage.get(cargo_type, 0.0)
        self.storage[cargo_type] = min(self.MAX_STORAGE, current + amount)

    def trigger_completion_pulse(self) -> None:
        """Start the visual production-complete animation."""
        self.pulse_timer = self.PULSE_DURATION

    def tick_visual_feedback(self, delta_time: float) -> None:
        """Advance the production-pulse animation timer."""
        if delta_time <= 0 or self.pulse_timer <= 0:
            return
        self.pulse_timer = max(0.0, self.pulse_timer - delta_time)


class Map:
    """
    A 2D grid of Tiles representing the game world.

    Tiles are stored as a flat list but accessed via (x, y) coordinates.
    """

    def __init__(self, width: int = 64, height: int = 64) -> None:
        """Initialise an empty grid; call generate() to populate tiles and entities."""
        self._width = width
        self._height = height
        self._tiles: list[list[Tile]] = []
        self._cities: list[CityData] = []
        self._facilities: list[FacilityData] = []

    # ── Properties ──────────────────────────────────────────────

    @property
    def width(self) -> int:
        """Number of tile columns in the map grid."""
        return self._width

    @property
    def height(self) -> int:
        """Number of tile rows in the map grid."""
        return self._height

    @property
    def tiles(self) -> list[list[Tile]]:
        """2D list of all Tile objects (row-major: tiles[y][x])."""
        return self._tiles

    @property
    def cities(self) -> list[CityData]:
        """All city objects placed on this map."""
        return self._cities

    @property
    def facilities(self) -> list[FacilityData]:
        """All facility objects placed on this map."""
        return self._facilities

    # ── Public methods ──────────────────────────────────────────

    def generate(self, seed: int | None = None) -> None:
        """Generate terrain using MapGenerator and populate the tile grid."""
        from src.core.map_generator import MapGenerator

        generator = MapGenerator(
            seed=seed,
            width=self._width,
            height=self._height,
        )
        self._tiles = generator.generate_terrain()
        generator.place_cities(self)
        generator.place_facilities(self)

    def get_tile(self, x: int, y: int) -> Tile | None:
        """
        Return the tile at grid position (x, y).
        Returns None if coordinates are out of bounds.
        """
        if not self.in_bounds(x, y):
            return None
        return self._tiles[y][x]

    def in_bounds(self, x: int, y: int) -> bool:
        """Check if (x, y) is within the map boundaries."""
        return 0 <= x < self._width and 0 <= y < self._height

    def get_neighbors(self, x: int, y: int) -> list[Tile]:
        """Return the 4 cardinal neighbors of tile (x, y)."""
        neighbors: list[Tile] = []
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            tile = self.get_tile(x + dx, y + dy)
            if tile is not None:
                neighbors.append(tile)
        return neighbors

    def __iter__(self) -> Iterator[Tile]:
        """Iterate over all tiles row by row."""
        for row in self._tiles:
            yield from row

    def __repr__(self) -> str:
        """Return a concise map size string."""
        return f"Map({self._width}x{self._height}, {self._width * self._height} tiles)"
