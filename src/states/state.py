class State:
    """Abstract base class for all game states (menu, play, pause, etc.)."""

    def __init__(self, game):
        """Store the top-level Game controller."""
        self.game = game

    def handle_event(self, event) -> None:
        """Process a single pygame event."""

    def update(self, dt) -> None:
        """Advance state logic by dt seconds."""

    def render(self, screen) -> None:
        """Draw this state onto screen."""