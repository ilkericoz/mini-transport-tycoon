from src.core.MultiTile import MultiTile
import pygame
from src.core.FacilityType import FacilityType
from src.core.ProduceRule import ProduceRule,FarmRule,MineRule,SteelMillRule
from src.core.entities import Entity
class Facility(MultiTile):
    MIN_SIZE = 2

    def __init__(self, x, y, frame_height, frame_width, name,
                 rows_occupied, columns_occupied, demand,
                 facility_type: FacilityType):

        if rows_occupied < self.MIN_SIZE or columns_occupied < self.MIN_SIZE:
            raise ValueError(f"Facility must be at least {self.MIN_SIZE}x{self.MIN_SIZE}")

        super().__init__(x, y, frame_height, frame_width,
                         name, rows_occupied, columns_occupied, demand)

        self._facility_type = facility_type
        self._produce_rule = self.create_produce_rule(facility_type)

        # storage for materials
        self._storage: dict[type, float] = {}

    def update(self):
        """Called every game tick"""
        self._produce_rule.produce(self._storage)

    def take_material(self, material, amount):
        available = self._storage.get(material, 0)
        taken = min(amount, available)
        self._storage[material] = available - taken
        return taken

    def draw(self, screen, tile_size):
        width = self._columns_occupied * tile_size
        height = self._rows_occupied * tile_size

        sprite = self._sprite.get(self._sprite_x, self._sprite_y)
        sprite_scaled = pygame.transform.scale(sprite, (width, height))

        screen.blit(sprite_scaled, (self._x * tile_size, self._y * tile_size))
    
    def create_produce_rule(self, facility_type: FacilityType) -> ProduceRule:
        if facility_type == FacilityType.FARM:
            return FarmRule()
        elif facility_type == FacilityType.MINE:
            return MineRule()
        elif facility_type == FacilityType.STEEL_MILL:
            return SteelMillRule()
        else:
            raise ValueError(f"No rule for {facility_type}")
        
    def add(self, entity: Entity):
        t = type(entity)
        self._storage[t] = self._storage.get(t, 0) + entity.amount

    def take(self, entity_type: type, amount: float) -> float:
        available = self._storage.get(entity_type, 0)
        taken = min(amount, available)
        self._storage[entity_type] = available - taken
        return taken
