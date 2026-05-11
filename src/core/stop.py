from src.core.tile_content import TileContent
from src.core.entities import IronOre, Passenger, Rice, Steel

CARGO_CLASS_TO_KEY: dict[type, str] = {
    Rice: "rice",
    IronOre: "iron_ore",
    Steel: "steel",
    Passenger: "passenger",
}


class Stop(TileContent):
    """A road stop where vehicles load/unload cargo or passengers."""

    DEFAULT_FRAME_HEIGHT = 46
    DEFAULT_FRAME_WIDTH = 48

    def __init__(
        self,
        x: int,
        y: int,
        frame_height: int = DEFAULT_FRAME_HEIGHT,
        frame_width: int = DEFAULT_FRAME_WIDTH,
    ):
        """Create a stop tile content at map position (x, y)."""
        super().__init__(x,y,frame_height,frame_width,'stop')
        self._neighbour_object = None
        self._routes = set()
        self._inventory: dict[str, float] = {}

    @property
    def position(self) -> tuple[int, int]:
        """Grid (x, y) coordinates of this stop."""
        return (self._x, self._y)

    @property
    def inventory(self) -> dict[str, float]:
        """Waiting cargo/passenger amounts keyed by cargo type string."""
        return self._inventory

    def restore_inventory(self, inventory: dict[str, float]) -> None:
        """Overwrite the inventory from a saved dict (used by save/load)."""
        self._inventory = {
            str(cargo_type): float(amount)
            for cargo_type, amount in inventory.items()
        }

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
        """Attach the adjacent city or facility that this stop serves."""
        self._neighbour_object = target

    def get_neighbour_object(self):
        """Return the adjacent city or facility, or None."""
        return self._neighbour_object

    def add_route(self, route):
        """Register a route as using this stop."""
        self._routes.add(route)

    def remove_route(self, route):
        """Deregister a route from this stop."""
        self._routes.discard(route)

    def is_part_of_route(self):
        """Return True if at least one route uses this stop."""
        return len(self._routes) > 0

    def load_vehicle(self, vehicle):
        """Load cargo or passengers from the stop's inventory onto the vehicle."""
        if getattr(vehicle, "_cargo", None) is not None:
            return None

        cargo_type = getattr(vehicle, "_cargo_type", None)
        capacity = getattr(vehicle, "_capacity", 0)
        if cargo_type is None or capacity <= 0:
            return None
        if cargo_type is Passenger:
            amount = self.take_cargo("passenger", capacity)
            if amount <= 0:
                return None
            cargo = Passenger(amount)
            vehicle.load(cargo)
            return cargo
        key = CARGO_CLASS_TO_KEY.get(cargo_type)
        if key is None:
            return None

        amount = self.take_cargo(key, capacity)
        remaining_capacity = max(0.0, capacity - amount)
        if remaining_capacity > 0:
            take_output_cargo = getattr(self._neighbour_object, "take_output_cargo", None)
            if callable(take_output_cargo):
                amount += take_output_cargo(key, remaining_capacity)
        if amount <= 0:
            return None

        cargo = cargo_type(amount)
        vehicle.load(cargo)
        return cargo

    def unload_vehicle(self, vehicle):
        """Unload cargo from the vehicle into the adjacent neighbour's storage."""
        if self._neighbour_object is None or getattr(vehicle, "_cargo", None) is None:
            return None

        cargo = vehicle.unload()
        neighbour = self._neighbour_object

        # if hasattr(neighbour, "receive_cargo"):
        #     neighbour.receive_cargo(cargo)
        # elif hasattr(neighbour, "storage"):
        if hasattr(neighbour, "storage"):
            key = CARGO_CLASS_TO_KEY.get(type(cargo))
            if key is not None:
                neighbour.storage[key] = neighbour.storage.get(key, 0.0) + cargo.amount
        return cargo





# class Stop(TileContent):
#     """A road stop where vehicles load/unload cargo or passengers."""

#     DEFAULT_FRAME_HEIGHT = 46
#     DEFAULT_FRAME_WIDTH = 48

#     def __init__(self, x: int, y: int, frame_height: int = DEFAULT_FRAME_HEIGHT,
#                  frame_width: int = DEFAULT_FRAME_WIDTH):
#         super().__init__(x, y, frame_height, frame_width, "stop")

#         self._neighbour_object = None
#         self._routes = set()
#         self._inventory: dict[str, float] = {}

#     # -------------------------
#     # BASIC ACCESSORS
#     # -------------------------

#     @property
#     def position(self) -> tuple[int, int]:
#         return self._x, self._y

#     @property
#     def inventory(self) -> dict[str, float]:
#         return self._inventory

#     def restore_inventory(self, inventory: dict[str, float]) -> None:
#         self._inventory = {
#             str(k): float(v)
#             for k, v in inventory.items()
#         }

#     def add_cargo(self, cargo_type: str, amount: float) -> None:
#         if amount > 0:
#             self._inventory[cargo_type] = self._inventory.get(cargo_type, 0.0) + amount

#     def take_cargo(self, cargo_type: str, amount: float) -> float:
#         available = self._inventory.get(cargo_type, 0.0)
#         taken = min(amount, available)
#         self._inventory[cargo_type] = available - taken
#         return taken

#     def set_neighbour_object(self, target) -> None:
#         self._neighbour_object = target

#     def get_neighbour_object(self):
#         return self._neighbour_object

#     def add_route(self, route) -> None:
#         self._routes.add(route)

#     def remove_route(self, route) -> None:
#         self._routes.discard(route)

#     def is_part_of_route(self) -> bool:
#         return bool(self._routes)

#     def load_vehicle(self, vehicle):
#         """Load cargo or passengers into a vehicle."""
#         if getattr(vehicle, "_cargo", None) is not None:
#             return None

#         cargo_type = getattr(vehicle, "_cargo_type", None)
#         capacity = getattr(vehicle, "_capacity", 0)

#         if not cargo_type or capacity <= 0:
#             return None

#         if cargo_type is Passenger:
#             return self._load_passenger(vehicle, capacity)

#         return self._load_generic_cargo(vehicle, cargo_type, capacity)

#     def _load_passenger(self, vehicle, capacity: float):
#         amount = self.take_cargo("passenger", capacity)
#         if amount <= 0:
#             return None

#         cargo = Passenger(amount)
#         vehicle.load(cargo)
#         return cargo

#     def _load_generic_cargo(self, vehicle, cargo_type, capacity: float):
#         key = CARGO_CLASS_TO_KEY.get(cargo_type)
#         if key is None:
#             return None

#         amount = self.take_cargo(key, capacity)

#         remaining_capacity = max(0.0, capacity - amount)

#         if remaining_capacity > 0:
#             neighbour = self._neighbour_object
#             if neighbour:
#                 take_output = getattr(neighbour, "take_output_cargo", None)
#                 if callable(take_output):
#                     amount += take_output(key, remaining_capacity)

#         if amount <= 0:
#             return None

#         cargo = cargo_type(amount)
#         vehicle.load(cargo)
#         return cargo

#     def _fill_from_neighbour(self, key: str, amount: float, capacity: float) -> float:
#         """Pull extra cargo from neighbour if available."""
#         neighbour = self._neighbour_object
#         if not neighbour:
#             return amount

#         take_output = getattr(neighbour, "take_output_cargo", None)
#         if callable(take_output):
#             remaining = max(0.0, capacity - amount)
#             amount += take_output(key, remaining)

#         return amount

#     def unload_vehicle(self, vehicle):
#         """Unload cargo into neighbour entity."""
#         if self._neighbour_object is None:
#             return None

#         cargo = vehicle.unload()
#         if cargo is None:
#             return None

#         neighbour = self._neighbour_object

#         if hasattr(neighbour, "receive_cargo"):
#             neighbour.receive_cargo(cargo)
#             return cargo

#         self._store_fallback(neighbour, cargo)
#         return cargo

#     def _store_fallback(self, neighbour, cargo):
#         storage = getattr(neighbour, "storage", None)
#         if storage is None:
#             return

#         key = CARGO_CLASS_TO_KEY.get(type(cargo))
#         if key is None:
#             return

#         storage[key] = storage.get(key, 0.0) + cargo.amount