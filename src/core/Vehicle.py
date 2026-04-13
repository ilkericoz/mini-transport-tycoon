from src.core.VehicleState import VehicleState as vs
from src.core.Route import Route
from src.ui.Sprite import Sprite

class Vehicle():
    def __init__(self, speed: float, maintenance_cost: int, capacity: float, direction: int, gasoline_liters: float, gasoline_capacity: float, price: int, age: int, name: str,sprite_size: tuple[int,int], current_position: tuple[int,int],maintenance_level,
                 cargo_type#: Entity 
                #  ,load: Entity = None 
                 ,load = None
                 ,route : Route = None
                 ,maintenance_interval: int = 0, state: vs = vs.IN_GARAGE ):
        self._cargo = load
        self._speed = speed
        self._cargo_type = cargo_type
        self._maintenance_cost = maintenance_cost
        self._capacity = capacity
        self._direction = direction
        self._gasoline_liters = gasoline_liters
        self._gasoline_capacity = gasoline_capacity
        self._price = price
        self._age = age
        self._name = name
        self._sprite = Sprite(f'assets/images/{name}.png',sprite_size[0],sprite_size[1])
        self._current_position = current_position
        self._maintenance_interval = maintenance_interval
        self._state = state
        self._route = route
        self._maintenance_level = maintenance_level
        self._just_arrived = False
        self._delivery_distance = 0.0

    #when game_speed added:
    def travel(self,game_speed=1) -> bool:
        self._just_arrived = False
        if self._state == vs.BROKEN:
            return False
        if self._route is None or not self._route.stops:
            return False
        next_stop = self._route.get_next_stop()
        if next_stop is None:
            return False
        # current_stop = self._route.get_current_stop()
        destination_x = next_stop.x
        destination_y = next_stop.y
        current_x, current_y = self._current_position
        dx = destination_x - current_x
        dy = destination_y - current_y
        if abs(dx) < 0.01 and abs(dy) < 0.01:
            self._current_position = (destination_x, destination_y)
            self._route.advance()
            self._gasoline_liters = self._gasoline_capacity
            self._just_arrived = True
            return True
        length = max((dx**2 +dy**2)**0.5,1)
        step_x = self._speed *game_speed * (dx / length)
        step_y = self._speed*game_speed * (dy /length)
        new_x = current_x + step_x
        new_y = current_y + step_y
        distance = (step_x**2 + step_y**2) ** 0.5
        if not self.can_travel(distance):
            return False
        self._current_position = (new_x, new_y)
        self._gasoline_liters -= distance * 0.01
        self._age +=1
        if self._cargo is not None:
            self._delivery_distance += distance
        # self._maintenance_interval +=1
        # self._check_age()
        # self._check_maintenance()
        return True

    def draw(self, screen, tile_size):
        x, y = self._current_position
        screen.blit(self._sprite.get(0, 0),(x * tile_size, y * tile_size))


    def load(self, new_load) -> None:
        if self._cargo is not None:
            return
        if not isinstance(new_load, self._cargo_type):
            raise TypeError(f"{self._name} can only carry {self._cargo_type.__name__}")
        self._cargo = new_load
        self._delivery_distance = 0.0
    
    def unload(self):# -> Entity
        load = self._cargo
        self._cargo=None
        return load
    
    def can_travel(self,needed) -> bool:
        if self._state not in (vs.IN_GARAGE,vs.NORMAL):
            return False
        if not self._check_gasoline(needed):
            return False
        
        return True

    def _check_gasoline(self,needed) -> bool:
        return self._gasoline_liters>=needed

    def _check_age(self) -> None:
        if self._age >50:
            self._state = vs.BROKEN

    def _check_maintenance(self)-> None:
        if self._maintenance_interval>self._maintenance_level:
            self._state = vs.BROKEN