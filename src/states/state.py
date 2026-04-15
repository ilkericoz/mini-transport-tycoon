class State:
    def __init__(self, game):
        self.game = game

    def handle_event(self, event) -> None: pass
    def update(self, dt) -> None: pass
    def render(self, screen) -> None: pass