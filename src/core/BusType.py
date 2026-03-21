from enum import Enum

class BusType(Enum):
    LARGE = ('bus_large',210,210,0.07,100)
    SMALL = ('bus_small',100,100,0.12,50)

    def __init__(self,filename, width, height, speed, capacity):
        self.filename = filename
        self.width = width
        self.height = height
        self.speed = speed
        self.capacity = capacity