from src.core.HeavyGoodsType import HeavyGoodsType as goodstype
from src.core.Vehicle import Vehicle
class HeavyGoods(Vehicle):
    def __init__(self,direction,current_position,vehicle_type:goodstype,cargo_type=object):
        sprite_size = (vehicle_type.width,vehicle_type.height)
        super().__init__(speed=vehicle_type.speed, 
                         maintenance_cost=vehicle_type.maintenance_cost, 
                         capacity=vehicle_type.capacity,
                        direction=direction, 
                        gasoline_capacity=vehicle_type.gas_capacity,
                        gasoline_liters=vehicle_type.gas_capacity, 
                        price=vehicle_type.price, age=0,
                        name=vehicle_type.filename,
                        sprite_size=sprite_size,
                        current_position=current_position,
                        maintenance_level=0,
                        cargo_type=cargo_type)