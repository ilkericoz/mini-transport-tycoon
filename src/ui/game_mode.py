from enum import Enum, auto

class GameMode(Enum):
    NORMAL = auto()
    ROAD_BUILD = auto()
    TERRAFORM = auto()
    DEMOLISH = auto()
    SELECT = auto()
    STOP_PLACE = auto()
    ROUTE_BUILD = auto()

    @property
    def label(self) -> str:
        return {
            GameMode.NORMAL: "Select",
            GameMode.ROAD_BUILD: "Roads",
            GameMode.TERRAFORM: "Terraform",
            GameMode.DEMOLISH: "Demolish",
            GameMode.SELECT: "Inspect",
            GameMode.STOP_PLACE: "Stops",
            GameMode.ROUTE_BUILD: "Routes",
        }[self]
