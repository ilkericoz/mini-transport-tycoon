from enum import IntEnum
class SpeedType(IntEnum):
    PAUSE = (0 , "||")
    NORMAL = (1, '1x')
    FAST = (2, '2x')
    VERY_FAST = (3,'4x')
    def __new__(cls, value, label):
        obj = int.__new__(cls, value)
        obj._value_ = value
        obj.label = label
        return obj
    def __init__(self, value, label):
        self.label = label
