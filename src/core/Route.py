from src.core.Stop import Stop
class Route:
    def __init__(self, stops: list[Stop], loop=True):
        self.stops = stops
        self.loop = loop
        self.current_index = 0

    def get_current_stop(self)->Stop:
        return self.stops[self.current_index]

    def get_next_stop(self)->Stop:
        if self.current_index + 1 < len(self.stops):
            return self.stops[self.current_index + 1]
        return self.stops[0] if self.loop else None

    def advance(self)->None:
        if self.current_index + 1 < len(self.stops):
            self.current_index += 1
        elif self.loop:
            self.current_index = 0