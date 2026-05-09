from enum import IntEnum
class SpeedType(IntEnum):
    """Simulation speed levels with a human-readable label."""
    PAUSE = (0 , "||")
    NORMAL = (1, '2x')
    FAST = (2, '4x')
    VERY_FAST = (3,'8x')
    def __new__(cls, value, label):
        obj = int.__new__(cls, value)
        obj._value_ = value
        obj.label = label
        return obj
    def __init__(self, value, label):
        self.label = label
