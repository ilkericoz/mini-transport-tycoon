from enum import Enum

class VehicleState(Enum):
    NORMAL = 0
    BROKEN = 1
    OUT_OF_GASOLINE = 2
    MOVE_TO_GARAGE = 3
    IN_GARAGE = 4