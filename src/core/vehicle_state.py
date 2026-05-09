from enum import Enum

class VehicleState(Enum):
    """Operational state of a vehicle."""

    NORMAL = 0
    BROKEN = 1
    IN_GARAGE = 4