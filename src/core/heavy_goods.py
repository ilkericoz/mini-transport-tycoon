from src.core.heavy_goods_type import HeavyGoodsType
from src.core.vehicle import Vehicle


class HeavyGoods(Vehicle):
    """Freight truck vehicle, parameterised by HeavyGoodsType."""
    def __init__(self, direction, current_position, vehicle_type: HeavyGoodsType, cargo_type=None):
        """Create a HeavyGoods truck from a HeavyGoodsType variant."""
        vt = vehicle_type
        # Fall back to the cargo class that matches the truck variant so
        # callers (the shop, save/load, tests) never accidentally pin the
        # cargo_type to `object`, which makes Stop.load_vehicle silently
        # refuse every load.
        if cargo_type is None:
            cargo_type = vt.cargo_class
        super().__init__(
            speed=vt.speed, maintenance_cost=vt.maintenance_cost,
            capacity=vt.capacity, direction=direction,
            gasoline_capacity=vt.gas_capacity, gasoline_liters=vt.gas_capacity,
            price=vt.price, age=0, name=vt.filename,
            sprite_size=(vt.width, vt.height),
            current_position=current_position,
            maintenance_level=0, cargo_type=cargo_type,
        )
