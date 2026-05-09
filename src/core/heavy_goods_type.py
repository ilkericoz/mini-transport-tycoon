from enum import Enum

from src.core.entities import IronOre, Rice, Steel


class HeavyGoodsType(Enum):
    """Freight truck variants with cargo class, speed, capacity, price, and sprite metadata."""
    STEEL_LARGE = ('steel_large',100,100,0.30,200,2000,600,20)
    STEEL_SMALL = ('steel_small',100,100,0.50,100,1200,400,12)
    RICE_LARGE = ('rice_large',140,140,0.35,180,1600,500,14)
    RICE_SMALL = ('rice_small',100,100,0.60,90,900,300,8)
    IRON_LARGE = ('iron_large',140,140,0.25,220,2200,650,22)
    IRON_SMALL = ('iron_small',100,100,0.45,120,1300,420,13)

    def __init__(self,filename, width, height, speed, capacity,price,gas_capacity,maintenance_cost):
        """Store sprite and stat parameters for this freight truck variant."""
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
        """Return the cargo class this truck type carries.

        Derived from the enum name prefix so adding e.g. COAL_LARGE only
        requires updating this mapping once.
        """
        prefix = self.name.split('_', 1)[0]
        mapping = {
            'STEEL': Steel,
            'RICE': Rice,
            'IRON': IronOre,
        }
        try:
            return mapping[prefix]
        except KeyError as exc:
            raise ValueError(
                f"HeavyGoodsType.{self.name} has no cargo class mapping"
            ) from exc