from src.core.MultiTile import MultiTile
import pygame
from src.core.Road import Road
from src.core.entities import Entity, Rice, Passenger
class City(MultiTile):
    MIN_SIZE = 3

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

    def update(self, supply_factor=1.0):
        growth = self._population * self._growth_rate * supply_factor
        self._population = min(self._population + growth, self._demand)

    def draw(self, screen, tile_size):
        # roads
        for road in self._internal_roads:
            road.draw(screen, tile_size)

        # buildings
        for i in range(self._rows_occupied):
            for j in range(self._columns_occupied):
                wx = self._x + j
                wy = self._y + i

                if (wx, wy) in self._road_positions:
                    continue

                sprite = self._sprite.get(0, 0)
                screen.blit(
                    pygame.transform.scale(sprite, (tile_size, tile_size)),
                    (wx * tile_size, wy * tile_size)
                )

    def receive_cargo(self, entity: Entity):
        if isinstance(entity, Rice):
            self._population += entity.amount * 0.2
        elif isinstance(entity, Passenger):
            self._population += entity.amount * 0.05
