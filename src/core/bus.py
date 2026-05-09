from src.core.bus_type import BusType
from src.core.vehicle import Vehicle


class Bus(Vehicle):
    """Passenger bus vehicle, parameterised by BusType."""
    def __init__(self, direction, current_position, vehicle_type: BusType, cargo_type=None):
        """Create a Bus from a BusType variant, setting speed/capacity/price from its spec."""
        vt = vehicle_type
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
