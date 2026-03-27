from State import State
class PlayState(State):
    def __init__(self, game):
        super().__init__(game)

    def handle_event(self, event):
        self.game._window.handle_input()


    def update(self, dt):
        self.game._game_state.tick(dt)

    def render(self, screen):
        self.game._window.render()