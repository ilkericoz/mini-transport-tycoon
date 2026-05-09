from enum import Enum

from src.core.entities import Passenger


class BusType(Enum):
    """Bus variants with speed, capacity, price, and sprite metadata."""
    LARGE = ('bus_large',210,210,0.35,100,1200,500,12)
    SMALL = ('bus_small',100,100,0.60,50,700,300,6)

    def __init__(self,filename, width, height, speed, capacity,price,gas_capacity,maintenance_cost):
        """Store sprite and stat parameters for this bus variant."""
        self.filename = filename
        self.width = width
        self.height = height
        self.speed = speed
        self.capacity = capacity
        self.price = price
        self.gas_capacity= gas_capacity
        self.maintenance_cost=maintenance_cost

    @property
    def cargo_class(self) -> type:
        """Every bus variant carries passengers."""
        return Passenger