from enum import IntEnum
class SpeedType(IntEnum):
    """Simulation speed levels with a human-readable label."""
    PAUSE = (0 , "||")
    NORMAL = (1, '2x')
    FAST = (2, '4x')
    VERY_FAST = (3,'8x')
    def __new__(cls, value, label):
        """Construct the IntEnum member and attach the display label."""
        obj = int.__new__(cls, value)
        obj._value_ = value
        obj.label = label
        return obj

    def __init__(self, value, label):
        """Store the display label (redundant with __new__ but required by IntEnum protocol)."""
        self.label = label
