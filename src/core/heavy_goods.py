from src.core.heavy_goods_type import HeavyGoodsType
from src.core.vehicle import Vehicle


class HeavyGoods(Vehicle):
    def __init__(self, direction, current_position, vehicle_type: HeavyGoodsType, cargo_type=object):
        vt = vehicle_type
        super().__init__(
            speed=vt.speed, maintenance_cost=vt.maintenance_cost,
            capacity=vt.capacity, direction=direction,
            gasoline_capacity=vt.gas_capacity, gasoline_liters=vt.gas_capacity,
            price=vt.price, age=0, name=vt.filename,
            sprite_size=(vt.width, vt.height),
            current_position=current_position,
            maintenance_level=0, cargo_type=cargo_type,
        )
