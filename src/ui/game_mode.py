from enum import Enum, auto

class GameMode(Enum):
    """Active build/interaction mode shown in the bottom toolbar."""

    NORMAL = auto()
    ROAD_BUILD = auto()
    TERRAFORM = auto()
    DEMOLISH = auto()
    SELECT = auto()
    STOP_PLACE = auto()
    ROUTE_BUILD = auto()

    @property
    def label(self) -> str:
        """Short display name used on the toolbar button."""
        return {
            GameMode.NORMAL: "Select",
            GameMode.ROAD_BUILD: "Roads",
            GameMode.TERRAFORM: "Terraform",
            GameMode.DEMOLISH: "Demolish",
            GameMode.SELECT: "Inspect",
            GameMode.STOP_PLACE: "Stops",
            GameMode.ROUTE_BUILD: "Routes",
        }[self]
