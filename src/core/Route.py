class Route:
    def __init__(self, stops, loop=True):
        self.stops = stops
        self.loop = loop
        self.current_index = 0

    def get_current_stop(self):
        return self.stops[self.current_index]

    def get_next_stop(self):
        if self.current_index + 1 < len(self.stops):
            return self.stops[self.current_index + 1]
        return self.stops[0] if self.loop else None

    def advance(self):
        if self.current_index + 1 < len(self.stops):
            self.current_index += 1
        elif self.loop:
            self.current_index = 0