import os
import pygame
import pygame_gui
from src.core.game_state import GameState
from src.states.State import State


SAVE_DIR = "saves"
SAVE_FILEPATH = os.path.join(SAVE_DIR, "savegame.json")


class PauseState(State):
    def __init__(self, game, play_state, screen_size: tuple[int, int] = (1024, 768)):
        super().__init__(game)
        self._play_state = play_state
        self.screen_size = screen_size
        self.manager = pygame_gui.UIManager(screen_size, 'game/assets/theme.json')
        self._btn_resume = None
        self._btn_save = None
        self._btn_quit = None
        self._btn_exit = None
        self._confirm_dialog = None
        self._pending_action = None
        self._create_ui()

    def _create_ui(self) -> None:
        cx = self.screen_size[0] // 2
        cy = self.screen_size[1] // 2
        btn_w, btn_h = 200, 50
        spacing = 20

        labels = ["Resume", "Save Game", "Quit to Menu", "Exit to Desktop"]
        buttons = []
        for i, text in enumerate(labels):
            rect = pygame.Rect(0, 0, btn_w, btn_h)
            rect.center = (cx, cy + i * (btn_h + spacing))
            btn = pygame_gui.elements.UIButton(
                relative_rect=rect, text=text, manager=self.manager
            )
            buttons.append(btn)

        self._btn_resume, self._btn_save, self._btn_quit, self._btn_exit = buttons

    def handle_event(self, event) -> None:
        self.manager.process_events(event)

        if (
            event.type == pygame_gui.UI_CONFIRMATION_DIALOG_CONFIRMED
            and event.ui_element == self._confirm_dialog
        ):
            self._handle_confirmed_action()
            return

        if (
            event.type == pygame_gui.UI_WINDOW_CLOSE
            and event.ui_element == self._confirm_dialog
        ):
            self._clear_confirmation()
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self._confirm_dialog is not None:
                self._dismiss_confirmation()
                return
            self._resume()
            return

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if self._confirm_dialog is not None:
                return
            if event.ui_element == self._btn_resume:
                self._resume()
            elif event.ui_element == self._btn_save:
                self._save_game()
            elif event.ui_element == self._btn_quit:
                self._quit_to_menu()
            elif event.ui_element == self._btn_exit:
                self._exit_to_desktop()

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
        for i, btn in enumerate(
            [self._btn_resume, self._btn_save, self._btn_quit, self._btn_exit]
        ):
            btn.set_relative_position((cx - btn_w // 2, cy + i * (btn_h + spacing)))

    def _resume(self) -> None:
        self.game._game_state.run()
        self.game.change_state(self._play_state)

    def _save_game(self) -> None:
        os.makedirs(SAVE_DIR, exist_ok=True)
        self.game._game_state.save_game_state(SAVE_FILEPATH)
        self.game._window.show_feedback_label("Game saved!", 2.0)
        self._resume()

    def _quit_to_menu(self) -> None:
        if self._has_unsaved_progress():
            self._show_confirmation(
                action="quit_to_menu",
                title="Unsaved Progress",
                description=(
                    "You have unsaved progress. Return to the main menu and lose "
                    "these changes?"
                ),
                action_label="Main Menu",
            )
            return
        self.game.reset()

    def _exit_to_desktop(self) -> None:
        has_unsaved_progress = self._has_unsaved_progress()
        description = "Exit to desktop and close the game?"
        if has_unsaved_progress:
            description = (
                "You have unsaved progress. Exit to desktop and lose these changes?"
            )
        self._show_confirmation(
            action="exit_to_desktop",
            title="Exit to Desktop",
            description=description,
            action_label="Exit",
        )

    def _show_confirmation(
        self,
        *,
        action: str,
        title: str,
        description: str,
        action_label: str,
    ) -> None:
        if self._confirm_dialog is not None:
            return
        self._pending_action = action
        self._confirm_dialog = pygame_gui.windows.UIConfirmationDialog(
            rect=self._dialog_rect(),
            action_long_desc=description,
            manager=self.manager,
            window_title=title,
            action_short_name=action_label,
        )

    def _dialog_rect(self) -> pygame.Rect:
        width, height = self.game._window._screen.get_size()
        dialog_width = min(420, max(320, width - 80))
        dialog_height = 220
        return pygame.Rect(
            (width - dialog_width) // 2,
            (height - dialog_height) // 2,
            dialog_width,
            dialog_height,
        )

    def _handle_confirmed_action(self) -> None:
        action = self._pending_action
        self._clear_confirmation()
        if action == "quit_to_menu":
            self.game.reset()
        elif action == "exit_to_desktop":
            self.game.quit()

    def _dismiss_confirmation(self) -> None:
        if self._confirm_dialog is None:
            return
        self._confirm_dialog.kill()
        self._clear_confirmation()

    def _clear_confirmation(self) -> None:
        self._confirm_dialog = None
        self._pending_action = None

    def _has_unsaved_progress(self) -> bool:
        if not os.path.exists(SAVE_FILEPATH):
            return True

        try:
            saved_state = GameState.load_game_state(SAVE_FILEPATH)
        except (OSError, ValueError, TypeError, KeyError):
            return True

        return self.game._game_state.to_dict() != saved_state.to_dict()
