from enum import Enum

class HeavyGoodsType(Enum):
    STEEL_LARGE = ('steel_large',100,100,0.06,200,2000,600,20)
    STEEL_SMALL = ('steel_small',100,100,0.1,100,1200,400,12)
    RICE_LARGE = ('rice_large',140,140,0.07,180,1600,500,14)
    RICE_SMALL = ('rice_small',100,100,0.12,90,900,300,8)
    IRON_LARGE = ('iron_large',140,140,0.05,220,2200,650,22)
    IRON_SMALL = ('iron_small',100,100,0.09,120,1300,420,13)

    def __init__(self,filename, width, height, speed, capacity,price,gas_capacity,maintenance_cost):
        self.filename = filename
        self.width = width
        self.height = height
        self.speed = speed
        self.capacity = capacity
        self.price = price
        self.gas_capacity= gas_capacity
        self.maintenance_cost=maintenance_cost