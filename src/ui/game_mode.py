from enum import Enum, auto

class GameMode(Enum):
    NORMAL = auto()
    ROAD_BUILD = auto()
    TERRAFORM = auto()
    DEMOLISH = auto()
    SELECT = auto()
    STOP_PLACE = auto()
    ROUTE_BUILD = auto()