import pygame
import pygame_gui
from src.states.state import State
from src.states.play_state import PlayState

SAVE_DIR = "saves"


class MainMenuState(State):
    """The main menu with New Game, Play Demo, Load Game, and Exit buttons."""

    def __init__(self, game, screen_size: tuple[int, int] = (1024, 768)):
        """Build the main-menu UI and load the background image."""
        super().__init__(game)
        self.screen_size = screen_size
        self.manager = pygame_gui.UIManager(screen_size, 'game/assets/theme.json')
        self.buttons = self.create_buttons()
        background = pygame.image.load("game/assets/images/bg.png").convert()
        self.background = pygame.transform.scale(background, (screen_size[0], screen_size[1]))
        self._bg_scaled = None
        self._bg_size = (0, 0)

    def handle_event(self, event) -> None:
        """Dispatch button presses to new-game, demo, load, or exit actions."""
        self.manager.process_events(event)

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.buttons[0]:
                self.game.change_state(PlayState(self.game))
            elif event.ui_element == self.buttons[1]:
                self._play_demo()
            elif event.ui_element == self.buttons[2]:
                self._load_game()
            elif event.ui_element == self.buttons[3]:
                pygame.quit()
                exit()

    def _play_demo(self) -> None:
        """Launch the pre-built demo scenario and switch to PlayState."""
        from src.infra.demo_scenario import build_demo_scenario
        ok, msg = build_demo_scenario(self.game)
        play = PlayState(self.game)
        self.game.change_state(play)
        self.game._window.show_feedback_label(msg, 5.0)

    def _load_game(self) -> None:
        """Switch to LoadGameState so the player can pick a save file."""
        from src.states.load_game_state import LoadGameState
        self.game.change_state(LoadGameState(self.game))

    def update(self, dt) -> None:
        """Tick the UI manager."""
        self.manager.update(dt)

    def render(self, screen) -> None:
        """Draw the background image, title text, and menu buttons."""
        current_size = screen.get_size()

        if self._bg_scaled is None or current_size != self._bg_size:
            self._bg_scaled = pygame.transform.scale(self.background, current_size)
            self._bg_size = current_size
        screen.blit(self._bg_scaled, (0, 0))
        self._update_layout(screen)
        font = pygame.font.Font(None, 64)
        title = font.render("Mini Transport Tycoon", True, (255, 255, 255))
        text_rect = title.get_rect(center=(current_size[0] // 2, 200))
        screen.blit(title, text_rect)
        self.manager.draw_ui(screen)

    def create_buttons(self) -> None:
        """Create and return the four main-menu buttons centred on screen."""
        center_screen = (self.screen_size[0]//2,self.screen_size[1]//2)
        button_width = 200
        button_height = 50
        button_spacing = 20
        main_menu_buttons_names = ['New Game', 'Play Demo', 'Load Game', 'Exit']
        buttons=[]
        for i, text in enumerate(main_menu_buttons_names):
            rect = pygame.Rect(0, 0, button_width, button_height)
            rect.centerx = center_screen[0]
            rect.y = center_screen[1] + i * (button_height + button_spacing)

            button = pygame_gui.elements.UIButton(
                relative_rect=rect,
                text=text,
                manager=self.manager
            )
            buttons.append(button)
        return buttons

    def _update_layout(self, screen) -> None:
        """Reposition buttons when the window is resized."""
        width, height = screen.get_size()

        if (width, height) != self.screen_size:
            self.manager.set_window_resolution((width, height))
            self.screen_size = (width, height)

        center_x = width // 2
        center_y = height // 2

        button_width = 200
        button_height = 50
        spacing = 20

        for i, button in enumerate(self.buttons):
            button.set_relative_position((
                center_x - button_width // 2,
                center_y + i * (button_height + spacing)
            ))
    