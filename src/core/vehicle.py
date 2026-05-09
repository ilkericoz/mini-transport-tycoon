from src.core.vehicle_state import VehicleState as vs
from src.core.route import Route
from src.ui.sprite import Sprite

class Vehicle():
    """Base class for all vehicle types; handles movement, cargo, and route traversal."""

    HILL_SLOWDOWN_FACTOR = 0.15
    MIN_UPHILL_SPEED_FACTOR = 0.3

    def __init__(self, speed: float, maintenance_cost: int, capacity: float, direction: int, gasoline_liters: float, gasoline_capacity: float, price: int, age: int, name: str,sprite_size: tuple[int,int], current_position: tuple[int,int],maintenance_level,
                 cargo_type,
                 load=None
                 ,route : Route = None
                 ,maintenance_interval: int = 0, state: vs = vs.IN_GARAGE ):
        """Initialise vehicle stats, sprite, assigned route, and starting state."""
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
        self._sprite = Sprite(f'game/assets/images/{name}.png',sprite_size[0],sprite_size[1])
        self._current_position = current_position
        self._maintenance_interval = maintenance_interval
        self._state = state
        self._route = route
        self._maintenance_level = maintenance_level
        self._just_arrived = False
        self._delivery_distance = 0.0
        self._sprite_col = 0  # 0=down, 1=up, 2=left, 3=right
        self._waypoint_index = 1
        self._route_index = 0

    def travel(self, game_speed=1) -> bool:
        """Advance the vehicle along its route; return True if it arrived at a stop."""
        self._just_arrived = False
        if self._state == vs.BROKEN:
            return False
        if self._route is None or not self._route.stops:
            return False

        # Raw movement budget for this tick (tile-units before slope adjustment).
        budget = self._speed * game_speed
        if budget <= 0:
            return False

        cur_x, cur_y = self._current_position
        total_dist = 0.0
        route_map = getattr(getattr(self, '_route', None), '_game_map', None)

        for _ in range(128):
            target, is_final = self._next_target()
            if target is None:
                break

            tx, ty = target
            dx, dy = tx - cur_x, ty - cur_y
            dist_sq = dx * dx + dy * dy

            if dist_sq < 1e-8:
                # Already on this waypoint — advance without spending budget.
                if is_final:
                    self._current_position = (cur_x, cur_y)
                    self._commit_travel(total_dist)
                    return True
                self._waypoint_index += 1
                continue

            dist = dist_sq ** 0.5
            sf = self.slope_factor_for_step(route_map, (cur_x, cur_y), target)
            move = budget * sf  # actual tile-distance achievable this step

            # Update facing direction.
            if abs(dx) > abs(dy):
                self._sprite_col = 3 if dx > 0 else 2
            else:
                self._sprite_col = 0 if dy > 0 else 1

            if move >= dist:
                # Enough budget to reach this waypoint — arrive and keep going.
                if not self.can_travel(total_dist + dist):
                    break
                total_dist += dist
                budget -= dist / sf if sf > 1e-9 else budget
                cur_x, cur_y = tx, ty
                if is_final:
                    self._current_position = (cur_x, cur_y)
                    self._commit_travel(total_dist)
                    return True
                self._waypoint_index += 1
                if budget <= 1e-9:
                    break
            else:
                # Partial step — move as far as budget allows.
                if not self.can_travel(total_dist + move):
                    break
                frac = move / dist
                cur_x += dx * frac
                cur_y += dy * frac
                total_dist += move
                break

        if total_dist > 0:
            self._current_position = (cur_x, cur_y)
            self._gasoline_liters -= total_dist * 0.01
            self._age += 1
            if self._cargo is not None:
                self._delivery_distance += total_dist
            return True
        return False

    def _commit_travel(self, dist: float) -> None:
        """Deduct resources and mark arrival after reaching a stop."""
        self._gasoline_liters -= dist * 0.01
        self._age += 1
        if self._cargo is not None:
            self._delivery_distance += dist
        if hasattr(type(self._route), "advance_index"):
            self._route_index = self._route.advance_index(
                getattr(self, "_route_index", 0)
            )
        else:
            self._route.advance()
            self._route_index = getattr(self._route, "current_index", 0)
        self._waypoint_index = 1
        self._gasoline_liters = self._gasoline_capacity
        self._just_arrived = True

    def _next_target(self) -> tuple[tuple[float, float] | None, bool]:
        """Return (target_xy, is_final_waypoint).

        When the route has a road path for this leg, step toward the next
        road-tile waypoint instead of cutting straight to the stop. Falls
        back to the next stop's position when no path is available.
        """
        route_index = getattr(
            self, "_route_index", getattr(self._route, "current_index", 0)
        )
        segment = []
        if hasattr(type(self._route), "get_current_segment"):
            getter = self._route.get_current_segment
            try:
                result = getter(route_index)
            except TypeError:
                result = getter()
            if isinstance(result, list):
                segment = result

        if len(segment) >= 2:
            if self._waypoint_index >= len(segment):
                self._waypoint_index = len(segment) - 1
            if self._waypoint_index < 1:
                self._waypoint_index = 1
            wx, wy = segment[self._waypoint_index]
            return (float(wx), float(wy)), self._waypoint_index == len(segment) - 1

        if hasattr(type(self._route), "get_next_stop"):
            try:
                next_stop = self._route.get_next_stop(route_index)
            except TypeError:
                next_stop = self._route.get_next_stop()
        else:
            next_stop = self._route.get_next_stop()
        if next_stop is None:
            return None, False
        return (float(next_stop.x), float(next_stop.y)), True

    @classmethod
    def slope_factor_for_step(
        cls,
        game_map,
        current_position: tuple[float, float],
        target_position: tuple[float, float] | None,
    ) -> float:
        """Return a speed multiplier (0..1] for uphill movement."""
        if game_map is None or target_position is None:
            return 1.0
        current_tile = game_map.get_tile(int(current_position[0]), int(current_position[1]))
        target_tile = game_map.get_tile(int(target_position[0]), int(target_position[1]))
        if current_tile is None or target_tile is None:
            return 1.0
        current_height = getattr(current_tile, "height", None)
        target_height = getattr(target_tile, "height", None)
        if not isinstance(current_height, (int, float)):
            return 1.0
        if not isinstance(target_height, (int, float)):
            return 1.0
        height_diff = target_height - current_height
        if height_diff <= 0:
            return 1.0
        return max(cls.MIN_UPHILL_SPEED_FACTOR, 1.0 - height_diff * cls.HILL_SLOWDOWN_FACTOR)

    def get_slope_factor(self, target_position: tuple[float, float] | None = None) -> float:
        """Return the uphill speed multiplier (≤1.0) for the vehicle's next movement step."""
        route = getattr(self, "_route", None)
        if route is None or not getattr(route, "stops", None):
            return 1.0
        route_map = getattr(route, "_game_map", None)
        if target_position is None:
            target_position, _ = self._next_target()
        return self.slope_factor_for_step(route_map, self._current_position, target_position)

    def load(self, new_load) -> None:
        """Load cargo onto the vehicle, raising TypeError for wrong cargo type."""
        if self._cargo is not None:
            return
        if not isinstance(new_load, self._cargo_type):
            raise TypeError(f"{self._name} can only carry {self._cargo_type.__name__}")
        self._cargo = new_load
        self._delivery_distance = 0.0
    
    def unload(self):  # -> Entity
        """Unload and return the current cargo, leaving the vehicle empty."""
        load = self._cargo
        self._cargo=None
        return load
    
    def can_travel(self, needed) -> bool:
        """Return True if the vehicle is operational and has enough fuel for the given distance."""
        if self._state == vs.BROKEN:
            return False
        return self._check_gasoline(needed)

    def _check_gasoline(self,needed) -> bool:
        return self._gasoline_liters>=needed
