"""Mini Transport Tycoon — entry point."""

from __future__ import annotations

import sys

import pygame
from src.core.game_state import GameState
from src.core.map import Map
from src.core.terrain import Terrain
from src.ui.game_window import GameWindow
from src.states.main_menu_state import MainMenuState

class Game:
    """Top-level game controller."""

    MAP_WIDTH = 64
    MAP_HEIGHT = 64

    def __init__(self, seed: int | None = None) -> None:
        """Set up map, game state, window, and initial menu state."""
        # Build the world
        self._map = Map(width=self.MAP_WIDTH, height=self.MAP_HEIGHT)
        self._map.generate(seed=seed)

        self._game_state = GameState(game_map=self._map)
        self._terrain = Terrain(self._map)
        # Build the UI
        self._window = GameWindow(self._map, self._terrain, self._game_state)
        self.current_save_path: str | None = None

        self._state = MainMenuState(self)

    def run(self) -> None:
        """Main game loop."""
        clock = self._window._clock

        while self._window.running:
            dt = clock.tick(60) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                self._state.handle_event(event)

            self._state.update(dt)
            self._state.render(pygame.display.get_surface())

            pygame.display.update()

    def reset(self) -> None:
        """Re-initialize the world and go back to main menu."""
        windowed_size = self._window._windowed_size
        self._map = Map(width=self.MAP_WIDTH, height=self.MAP_HEIGHT)
        self._map.generate()
        self._game_state = GameState(game_map=self._map)
        self._terrain = Terrain(self._map)
        self._window = GameWindow(self._map, self._terrain, self._game_state)
        self._window._windowed_size = windowed_size
        self.current_save_path = None
        self._state = MainMenuState(self)

    def load_game(self, filepath: str) -> None:
        """Load a saved game and transition to PlayState."""
        from src.states.play_state import PlayState
        windowed_size = self._window._windowed_size
        self._game_state = GameState.load_game_state(filepath)
        self._map = self._game_state.game_map
        self._terrain = Terrain(self._map)
        self._window = GameWindow(self._map, self._terrain, self._game_state)
        self._window._windowed_size = windowed_size
        self.current_save_path = filepath
        self._state = PlayState(self)

    def quit(self) -> None:
        """Clean up and exit."""
        self._game_state.pause()
        pygame.quit()
        sys.exit()

    def change_state(self, new_state) -> None:
        """Replace the active state (no cleanup of the old one)."""
        self._state = new_state

def main() -> None:
    """Create a Game instance and run the event loop."""
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
