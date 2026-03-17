"""Re-exports core entity classes from the game package."""

from __future__ import annotations
from abc import ABC, abstractmethod

from game.TileContent import TileContent  # noqa: F401
from game.Plain import Plain              # noqa: F401
from game.MultiTile import MultiTile      # noqa: F401
from game.Stop import Stop                # noqa: F401


class Placable(ABC):
    """Interface for objects that can be placed on the map."""

    @abstractmethod
    def is_placable(self) -> bool:
        ...
