from enum import Enum

class HeavyGoodsType(Enum):
    STEEL_LARGE = ('steel_large',100,100,0.06,200)
    STEEL_SMALL = ('steel_small',100,100,0.1,100)
    RICE_LARGE = ('rice_large',140,140,0.07,180)
    RICE_SMALL = ('rice_small',100,100,0.12,90)
    IRON_LARGE = ('iron_large',140,0.05,220)
    IRON_SMALL = ('iron_small',100,100,0.09,120)

    def __init__(self,filename, width, height, speed, capacity):
        self.filename = filename
        self.width = width
        self.height = height
        self.speed = speed
        self.capacity = capacity