import os
import pygame
import pygame_gui
from src.states.State import State


SAVE_DIR = "saves"


class PauseState(State):
    def __init__(self, game, play_state, screen_size: tuple[int, int] = (1024, 768)):
        super().__init__(game)
        self._play_state = play_state
        self.screen_size = screen_size
        self.manager = pygame_gui.UIManager(screen_size, 'game/assets/theme.json')
        self._btn_resume = None
        self._btn_save = None
        self._btn_quit = None
        self._create_ui()

    def _create_ui(self) -> None:
        cx = self.screen_size[0] // 2
        cy = self.screen_size[1] // 2
        btn_w, btn_h = 200, 50
        spacing = 20

        labels = ["Resume", "Save Game", "Quit to Menu"]
        buttons = []
        for i, text in enumerate(labels):
            rect = pygame.Rect(0, 0, btn_w, btn_h)
            rect.center = (cx, cy + i * (btn_h + spacing))
            btn = pygame_gui.elements.UIButton(
                relative_rect=rect, text=text, manager=self.manager
            )
            buttons.append(btn)

        self._btn_resume, self._btn_save, self._btn_quit = buttons

    def handle_event(self, event) -> None:
        self.manager.process_events(event)

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._resume()
            return

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self._btn_resume:
                self._resume()
            elif event.ui_element == self._btn_save:
                self._save_game()
            elif event.ui_element == self._btn_quit:
                from src.states.MainMenuState import MainMenuState
                self.game.reset()

    def update(self, dt) -> None:
        self.manager.update(dt)

    def render(self, screen) -> None:
        # Draw the game in the background (frozen)
        self._play_state.render(screen)

        # Dark overlay
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))

        current_size = screen.get_size()
        font = pygame.font.Font(None, 64)
        title = font.render("PAUSED", True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(current_size[0] // 2, current_size[1] // 2 - 100)))

        self._update_layout(screen)
        self.manager.draw_ui(screen)

    def _update_layout(self, screen) -> None:
        w, h = screen.get_size()
        cx = w // 2
        cy = h // 2
        btn_w, btn_h = 200, 50
        spacing = 20
        for i, btn in enumerate([self._btn_resume, self._btn_save, self._btn_quit]):
            btn.set_relative_position((cx - btn_w // 2, cy + i * (btn_h + spacing)))

    def _resume(self) -> None:
        self.game._game_state.run()
        self.game.change_state(self._play_state)

    def _save_game(self) -> None:
        os.makedirs(SAVE_DIR, exist_ok=True)
        filepath = os.path.join(SAVE_DIR, "savegame.json")
        self.game._game_state.save_game_state(filepath)
        self.game._window.show_feedback_label(f"Game saved!", 2.0)
        self._resume()
