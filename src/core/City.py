from src.core.MultiTile import MultiTile
import pygame
from src.core.Road import Road
from src.core.entities import Entity, Rice, Passenger


class City(MultiTile):
    MIN_SIZE = 3
    TRAFFIC_NORMALIZATION = 10.0
    EXPANSION_THRESHOLD = 1.0

    def __init__(self, x, y, frame_height, frame_width, name,
                 rows_occupied, columns_occupied, demand, population=0):

        super().__init__(x, y, frame_height, frame_width,
                         name, rows_occupied, columns_occupied, demand)

        if rows_occupied < self.MIN_SIZE or columns_occupied < self.MIN_SIZE:
            raise ValueError(f"City must be at least {self.MIN_SIZE}x{self.MIN_SIZE}")

        self._population = population
        self._growth_rate = 0.01

        self._internal_roads = self._generate_cross_roads()
        self._road_positions = {(r.x, r.y) for r in self._internal_roads}
        self._waiting_passengers = 0.0
        self._expanded_tiles = set()
        self._recent_traffic = 0.0
        self._expansion_progress = 0.0

    def _generate_cross_roads(self):
        roads = []
        mid_row = self._rows_occupied // 2
        mid_col = self._columns_occupied // 2

        for row in range(self._rows_occupied):
            for col in range(self._columns_occupied):
                if row == mid_row or col == mid_col:
                    roads.append(Road(
                        self._x + col,
                        self._y + row,
                        self._sprite.get(0, 0).get_height(),
                        self._sprite.get(0, 0).get_width()
                    ))
        return roads

    def is_road(self, x, y):
        return (x, y) in self._road_positions

    @property
    def waiting_passengers(self):
        return self._waiting_passengers

    def contains_tile(self, x, y):
        if (
            self._x <= x < self._x + self._columns_occupied
            and self._y <= y < self._y + self._rows_occupied
        ):
            return True
        return (x, y) in self._expanded_tiles

    def get_tiles(self):
        tiles = set(super().get_tiles())
        tiles.update(self._expanded_tiles)
        return sorted(tiles, key=lambda pos: (pos[1], pos[0]))

    def update(self, supply_factor=1.0):
        growth = self._population * self._growth_rate * supply_factor
        self._population = min(self._population + growth, self._demand)

    def grow(self, traffic_level=1.0, game_map=None):
        self.update(supply_factor=max(traffic_level, 0.0))
        if game_map is None or traffic_level <= 0:
            return False
        return self.expand(game_map)

    def record_delivery(self, amount):
        if amount > 0:
            self._recent_traffic += amount / self.TRAFFIC_NORMALIZATION

    def consume_growth_traffic(self):
        traffic = self._recent_traffic
        self._recent_traffic = 0.0
        return traffic

    def apply_growth_cycle(self, game_map=None, *, idle_traffic=0.0):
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

    def generate_passenger_demand(self, ratio=0.1):
        amount = max(0.0, self._population * ratio)
        self._waiting_passengers += amount
        return Passenger(amount)

    def generate_passengers(self):
        passengers = self.generate_passenger_demand()
        return 0.0 if passengers is None else passengers.amount

    def take_waiting_passengers(self, amount):
        taken = min(max(amount, 0), self._waiting_passengers)
        self._waiting_passengers -= taken
        if taken <= 0:
            return None
        return Passenger(taken)

    def _is_blocked_by_other_location(self, game_map, x, y):
        for city in getattr(game_map, "cities", []):
            if city is self:
                continue
            if hasattr(city, "contains_tile") and city.contains_tile(x, y):
                return True
            if (
                hasattr(city, "x")
                and hasattr(city, "y")
                and hasattr(city, "rows")
                and hasattr(city, "cols")
                and city.x <= x < city.x + city.cols
                and city.y <= y < city.y + city.rows
            ):
                return True

        for facility in getattr(game_map, "facilities", []):
            if facility.x <= x < facility.x + facility.cols and facility.y <= y < facility.y + facility.rows:
                return True

        return False

    def expand(self, game_map):
        occupied_tiles = set(self.get_tiles())
        candidates = set()
        for x, y in occupied_tiles:
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                candidate = (x + dx, y + dy)
                if candidate not in occupied_tiles:
                    candidates.add(candidate)

        def _sort_key(position):
            x, y = position
            touches_road = any(
                (x + dx, y + dy) in self._road_positions
                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]
            )
            return (0 if touches_road else 1, y, x)

        for x, y in sorted(candidates, key=_sort_key):
            if not game_map.in_bounds(x, y):
                continue
            if self._is_blocked_by_other_location(game_map, x, y):
                continue

            tile = game_map.get_tile(x, y)
            if tile is None or tile.has_road:
                continue

            occupant = tile.occupant
            if occupant is not None and getattr(occupant, "name", "") != "plain":
                continue

            self._expanded_tiles.add((x, y))
            if any(
                (x + dx, y + dy) in self._road_positions
                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]
            ):
                sprite = self._sprite.get(0, 0)
                road = Road(x, y, sprite.get_height(), sprite.get_width())
                self._internal_roads.append(road)
                self._road_positions.add((x, y))
            return True

        return False

    def draw(self, screen, tile_size):
        # roads
        for road in self._internal_roads:
            road.draw(screen, tile_size)

        # buildings
        sprite = self._sprite.get(0, 0)
        scaled_sprite = pygame.transform.scale(sprite, (tile_size, tile_size))
        for wx, wy in self.get_tiles():
            if (wx, wy) in self._road_positions:
                continue

            screen.blit(
                scaled_sprite,
                (wx * tile_size, wy * tile_size)
            )

    def receive_cargo(self, entity: Entity):
        self.record_delivery(getattr(entity, "amount", 0.0))
        if isinstance(entity, Rice):
            self._population += entity.amount * 0.2
        elif isinstance(entity, Passenger):
            self._population += entity.amount * 0.05
