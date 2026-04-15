from src.core.tile_content import TileContent

class Stop(TileContent):
    def __init__(self,x,y,frame_height,frame_width):
        super().__init__(x,y,frame_height,frame_width,'stop')
        self._neighbour_object = None
        self._routes = set()
        self._inventory: dict[str, float] = {}

    @property
    def position(self)-> tuple[int,int]:
        return (self._x,self._y)

    @property
    def inventory(self) -> dict[str, float]:
        return self._inventory

    def add_cargo(self, cargo_type: str, amount: float) -> None:
        """Add goods or passengers to the stop's waiting inventory."""
        if amount > 0:
            self._inventory[cargo_type] = self._inventory.get(cargo_type, 0) + amount

    def take_cargo(self, cargo_type: str, amount: float) -> float:
        """Take up to `amount` of cargo_type from the stop. Returns amount taken."""
        available = self._inventory.get(cargo_type, 0)
        taken = min(amount, available)
        self._inventory[cargo_type] = available - taken
        return taken

    def set_neighbour_object(self, target):
        self._neighbour_object = target

    def get_neighbour_object(self):
        return self._neighbour_object

    def add_route(self, route):
        self._routes.add(route)

    def remove_route(self, route):
        self._routes.discard(route)

    def is_part_of_route(self):
        return len(self._routes)>0

    def load_vehicle(self, vehicle):
        if self._neighbour_object is None or getattr(vehicle, "_cargo", None) is not None:
            return None

        cargo_type = getattr(vehicle, "_cargo_type", None)
        capacity = getattr(vehicle, "_capacity", 0)
        if cargo_type is None or capacity <= 0:
            return None

        if hasattr(self._neighbour_object, "take"):
            amount = self._neighbour_object.take(cargo_type, capacity)
            if amount <= 0:
                return None
            cargo = cargo_type(amount)
            vehicle.load(cargo)
            return cargo

        from src.core.entities import Passenger

        if (
            isinstance(cargo_type, type)
            and issubclass(cargo_type, Passenger)
            and hasattr(self._neighbour_object, "take_waiting_passengers")
        ):
            cargo = self._neighbour_object.take_waiting_passengers(capacity)
            if cargo is None:
                return None
            vehicle.load(cargo)
            return cargo

        return None

    def unload_vehicle(self, vehicle):
        if self._neighbour_object is None or getattr(vehicle, "_cargo", None) is None:
            return None

        cargo = vehicle.unload()
        if hasattr(self._neighbour_object, "receive_cargo"):
            self._neighbour_object.receive_cargo(cargo)
        elif hasattr(self._neighbour_object, "add"):
            self._neighbour_object.add(cargo)
        return cargo
