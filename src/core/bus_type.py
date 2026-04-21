from enum import Enum

from src.core.entities import Passenger


class BusType(Enum):
    LARGE = ('bus_large',210,210,0.07,100,1200,500,12)
    SMALL = ('bus_small',100,100,0.12,50,700,300,6)

    def __init__(self,filename, width, height, speed, capacity,price,gas_capacity,maintenance_cost):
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