"""Mini Transport Tycoon — entry point."""

from __future__ import annotations

import sys

import pygame
from src.core.game_state import GameState
from src.core.map import Map
from src.core.terrain import Terrain
from src.infra.persistence import Persistence
from src.ui.game_window import GameWindow
from src.states.MainMenuState import MainMenuState

class Game:
    """Top-level game controller."""

    MAP_WIDTH = 64
    MAP_HEIGHT = 64

    def __init__(self, seed: int | None = None) -> None:
        # Build the world
        self._map = Map(width=self.MAP_WIDTH, height=self.MAP_HEIGHT)
        self._map.generate(seed=seed)

        self._game_state = GameState(game_map=self._map)
        self._terrain = Terrain(self._map)
        self._persistence = Persistence()

        # Build the UI
        self._window = GameWindow(self._map, self._terrain,self._game_state)

        self._state = MainMenuState(self)

    def run(self) -> None:
        """Main game loop."""
        # self._game_state.run()
        print(f"Map generated: {self._map}")
        print("Controls: WASD / Arrow keys to pan, ESC to quit")

        clock = self._window._clock
        # while self._window.running and self._game_state.running:
            # self._window.handle_input()
            # if not self._window.running or not self._game_state.running:
                # break

            # render() advances the shared window clock at the end of each frame.
            # self._game_state.tick(clock.get_time() / 1000.0)
            # self._window.render()

        # self.quit()
        while self._window.running:
            dt = clock.tick(60) /1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                self._state.handle_event(event)

            self._state.update(dt)
            self._state.render(self._window._screen)

            pygame.display.update()
            # pygame.display.flip()

    def quit(self) -> None:
        """Clean up and exit."""
        import pygame
        self._game_state.pause()
        pygame.quit()
        sys.exit()
    def change_state(self, new_state) -> None:
        self._state = new_state

def main() -> None:
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
