"""Re-exports core entity classes from the game package."""

from __future__ import annotations
from abc import ABC, abstractmethod

from src.core.TileContent import TileContent  # noqa: F401
from src.core.Plain import Plain              # noqa: F401
from src.core.MultiTile import MultiTile      # noqa: F401
from src.core.Stop import Stop                # noqa: F401


class Placable(ABC):
    """Interface for objects that can be placed on the map."""

    @abstractmethod
    def is_placable(self) -> bool:
        ...
class Entity:
    def __init__(self, amount: float):
        self.amount = amount

class IronOre(Entity):
    pass


class Rice(Entity):
    pass


class Steel(Entity):
    pass


class Passenger(Entity):
    pass
