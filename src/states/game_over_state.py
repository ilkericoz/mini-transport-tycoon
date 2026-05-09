import pygame
import pygame_gui
from src.states.state import State


class GameOverState(State):
    """Bankruptcy screen shown when the player runs out of money."""

    def __init__(self, game, screen_size: tuple[int, int] = (1024, 768)):
        """Initialise the UI manager and build the game-over buttons."""
        super().__init__(game)
        self.screen_size = screen_size
        self.manager = pygame_gui.UIManager(screen_size, 'game/assets/theme.json')
        self._btn_menu = None
        self._create_ui()

    def _create_ui(self) -> None:
        """Build the 'Main Menu' button centred on screen."""
        cx, cy = self.screen_size[0] // 2, self.screen_size[1] // 2
        rect = pygame.Rect(0, 0, 200, 50)
        rect.center = (cx, cy + 80)
        self._btn_menu = pygame_gui.elements.UIButton(
            relative_rect=rect,
            text="Main Menu",
            manager=self.manager,
        )

    def handle_event(self, event) -> None:
        """Route UI events; return to main menu on button press."""
        self.manager.process_events(event)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self._btn_menu:
                self.game.reset()

    def update(self, dt) -> None:
        """Tick the UI manager."""
        self.manager.update(dt)

    def render(self, screen) -> None:
        """Draw the dark background, title text, subtitle, and UI button."""
        screen.fill((20, 20, 30))
        current_size = screen.get_size()

        font_big = pygame.font.Font(None, 72)
        title = font_big.render("GAME OVER", True, (200, 50, 50))
        screen.blit(title, title.get_rect(center=(current_size[0] // 2, current_size[1] // 2 - 40)))

        font_small = pygame.font.Font(None, 36)
        subtitle = font_small.render("You went bankrupt!", True, (220, 220, 220))
        screen.blit(subtitle, subtitle.get_rect(center=(current_size[0] // 2, current_size[1] // 2 + 20)))

        self._update_layout(screen)
        self.manager.draw_ui(screen)

    def _update_layout(self, screen) -> None:
        """Reposition buttons when the window is resized."""
        w, h = screen.get_size()

        if (w, h) != self.screen_size:
            self.manager.set_window_resolution((w, h))
            self.screen_size = (w, h)

        self._btn_menu.set_relative_position((w // 2 - 100, h // 2 + 60))
