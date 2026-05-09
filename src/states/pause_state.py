from __future__ import annotations

import os
from pathlib import Path

import pygame
import pygame_gui

from src.core.game_state import GameState
from src.infra.save_slots import (
    NO_SAVES_MESSAGE,
    SAVE_DIR,
    SaveSlot,
    build_save_path,
    find_save_slot_by_name,
    format_save_slot_label,
    list_save_slots,
)
from src.states.state import State


class PauseState(State):
    """Pause overlay with resume, save, quit-to-menu, and exit controls."""

    def __init__(
        self,
        game,
        play_state,
        screen_size: tuple[int, int] = (1024, 768),
        save_dir: str = SAVE_DIR,
    ):
        """Initialise the pause menu, storing a reference to the active PlayState."""
        super().__init__(game)
        self._play_state = play_state
        self.screen_size = screen_size
        self.save_dir = save_dir
        self.manager = pygame_gui.UIManager(screen_size, "game/assets/theme.json")
        self._btn_resume = None
        self._btn_save = None
        self._btn_quit = None
        self._btn_exit = None
        self._confirm_dialog = None
        self._pending_action: str | tuple[str, str] | None = None
        self._save_menu_active = False
        self._save_slot_list = None
        self._save_name_entry = None
        self._btn_create_save = None
        self._btn_overwrite_save = None
        self._btn_delete_save = None
        self._btn_save_back = None
        self._save_slots_by_label: dict[str, SaveSlot] = {}
        self._selected_save_label: str | None = None
        self._create_ui()

    def _create_ui(self) -> None:
        """Build the four pause-menu buttons centred on screen."""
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
        """Route events to confirmation dialog, save-menu, or main buttons."""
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

        if (
            event.type == pygame_gui.UI_SELECTION_LIST_NEW_SELECTION
            and event.ui_element == self._save_slot_list
        ):
            self._handle_save_slot_selection()
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self._confirm_dialog is not None:
                self._dismiss_confirmation()
                return
            if self._save_menu_active:
                self._close_save_menu()
                return
            self._resume()
            return

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if self._confirm_dialog is not None:
                return
            if self._save_menu_active:
                self._handle_save_menu_button(event.ui_element)
                return
            if event.ui_element == self._btn_resume:
                self._resume()
            elif event.ui_element == self._btn_save:
                self._open_save_menu()
            elif event.ui_element == self._btn_quit:
                self._quit_to_menu()
            elif event.ui_element == self._btn_exit:
                self._exit_to_desktop()

    def update(self, dt) -> None:
        """Tick the UI manager."""
        self.manager.update(dt)

    def render(self, screen) -> None:
        """Render the underlying play scene, a dim overlay, and the pause UI."""
        self._play_state.render(screen)

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))

        # Only show the "PAUSED" banner on the root pause view — when the
        # save sub-view is active it replaces the pause menu rather than
        # stacking on top of it.
        if not self._save_menu_active:
            current_size = screen.get_size()
            font = pygame.font.Font(None, 64)
            title = font.render("PAUSED", True, (255, 255, 255))
            screen.blit(
                title,
                title.get_rect(center=(current_size[0] // 2, current_size[1] // 2 - 100)),
            )

        self._update_layout(screen)
        if self._save_menu_active:
            self._draw_save_menu_panel(screen)
        self.manager.draw_ui(screen)

    def _draw_save_menu_panel(self, screen) -> None:
        """Draw the semi-transparent save-menu panel background and title."""
        panel_rect = self._save_panel_rect(screen)
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        panel_surface.fill((24, 24, 24, 240))
        screen.blit(panel_surface, panel_rect.topleft)
        pygame.draw.rect(screen, (210, 210, 210), panel_rect, width=2, border_radius=10)

        font = pygame.font.Font(None, 44)
        title = font.render("SAVE GAME", True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(panel_rect.centerx, panel_rect.top + 28)))

    def _update_layout(self, screen) -> None:
        """Reposition buttons and save-menu widgets to the current window size."""
        w, h = screen.get_size()

        if (w, h) != self.screen_size:
            self.manager.set_window_resolution((w, h))
            self.screen_size = (w, h)

        cx = w // 2
        cy = h // 2
        btn_w, btn_h = 200, 50
        spacing = 20
        for i, btn in enumerate(
            [self._btn_resume, self._btn_save, self._btn_quit, self._btn_exit]
        ):
            btn.set_relative_position((cx - btn_w // 2, cy + i * (btn_h + spacing)))

        if self._save_menu_active:
            self._update_save_menu_layout(screen)

    def _update_save_menu_layout(self, screen) -> None:
        """Position the save-menu widgets inside their panel frame."""
        if self._save_slot_list is None or self._save_name_entry is None:
            return

        panel_rect = self._save_panel_rect(screen)
        padding = 20
        list_height = 150
        button_width = 225
        button_gap = 10

        left = panel_rect.left + padding
        top = panel_rect.top + 55

        self._save_slot_list.set_relative_position((left, top))
        self._save_name_entry.set_relative_position((left, top + list_height + 15))

        self._btn_create_save.set_relative_position((left, top + list_height + 65))
        self._btn_overwrite_save.set_relative_position(
            (left + button_width + button_gap, top + list_height + 65)
        )
        self._btn_delete_save.set_relative_position((left, top + list_height + 120))
        self._btn_save_back.set_relative_position(
            (left + button_width + button_gap, top + list_height + 120)
        )

    def _resume(self) -> None:
        """Unpause the game and return to PlayState."""
        self.game._game_state.run()
        self.game.change_state(self._play_state)

    def _open_save_menu(self) -> None:
        """Hide the main pause buttons and show the save-slot panel."""
        if self._save_menu_active:
            return

        self._save_menu_active = True
        for btn in (self._btn_resume, self._btn_save, self._btn_quit, self._btn_exit):
            if btn is not None:
                btn.hide()
        self._save_slot_list = pygame_gui.elements.UISelectionList(
            relative_rect=pygame.Rect(0, 0, 460, 150),
            item_list=[NO_SAVES_MESSAGE],
            manager=self.manager,
        )
        self._save_name_entry = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(0, 0, 460, 40),
            manager=self.manager,
            placeholder_text="Enter a save name",
        )
        self._btn_create_save = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 225, 45),
            text="Create Save",
            manager=self.manager,
        )
        self._btn_overwrite_save = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 225, 45),
            text="Overwrite",
            manager=self.manager,
        )
        self._btn_delete_save = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 225, 45),
            text="Delete Save",
            manager=self.manager,
        )
        self._btn_save_back = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 225, 45),
            text="Back",
            manager=self.manager,
        )

        current_save_path = getattr(self.game, "current_save_path", None)
        if current_save_path:
            self._save_name_entry.set_text(Path(current_save_path).stem)

        self._refresh_save_slots()
        self._update_save_action_buttons()

    def _close_save_menu(self) -> None:
        """Destroy all save-menu widgets and restore the main pause buttons."""
        if not self._save_menu_active:
            return

        for element in [
            self._save_slot_list,
            self._save_name_entry,
            self._btn_create_save,
            self._btn_overwrite_save,
            self._btn_delete_save,
            self._btn_save_back,
        ]:
            if element is not None:
                element.kill()

        self._save_menu_active = False
        self._save_slot_list = None
        self._save_name_entry = None
        self._btn_create_save = None
        self._btn_overwrite_save = None
        self._btn_delete_save = None
        self._btn_save_back = None
        self._save_slots_by_label = {}
        self._selected_save_label = None

        for btn in (self._btn_resume, self._btn_save, self._btn_quit, self._btn_exit):
            if btn is not None:
                btn.show()

    def _handle_save_menu_button(self, ui_element) -> None:
        """Route a button press inside the save-menu sub-view."""
        if ui_element == self._btn_create_save:
            self._create_save()
        elif ui_element == self._btn_overwrite_save:
            self._confirm_overwrite_selected_save()
        elif ui_element == self._btn_delete_save:
            self._confirm_delete_selected_save()
        elif ui_element == self._btn_save_back:
            self._close_save_menu()

    def _handle_save_slot_selection(self) -> None:
        """Update the name entry and action-button states when a slot is selected."""
        if self._save_slot_list is None:
            return

        selected_label = self._save_slot_list.get_single_selection()
        if selected_label in self._save_slots_by_label:
            self._selected_save_label = selected_label
            selected_slot = self._save_slots_by_label[selected_label]
            if self._save_name_entry is not None:
                self._save_name_entry.set_text(selected_slot.name)
        else:
            self._selected_save_label = None

        self._update_save_action_buttons()

    def _update_save_action_buttons(self) -> None:
        """Enable or disable overwrite/delete buttons based on the current selection."""
        if self._btn_overwrite_save is None or self._btn_delete_save is None:
            return

        selected_slot = self._get_selected_save_slot()
        if selected_slot is None:
            self._btn_overwrite_save.disable()
            self._btn_delete_save.disable()
            return

        self._btn_overwrite_save.enable()
        self._btn_delete_save.enable()

    def _refresh_save_slots(self) -> None:
        """Reload save files from disk and repopulate the slot list widget."""
        if self._save_slot_list is None:
            return

        save_slots = list_save_slots(self.save_dir)
        self._save_slots_by_label = {
            format_save_slot_label(save_slot): save_slot for save_slot in save_slots
        }
        item_list = list(self._save_slots_by_label)
        if not item_list:
            item_list = [NO_SAVES_MESSAGE]
        self._save_slot_list.set_item_list(item_list)
        self._selected_save_label = None

    def _create_save(self) -> None:
        """Save to a new slot, prompting for confirmation if the name already exists."""
        save_name = ""
        if self._save_name_entry is not None:
            save_name = self._save_name_entry.get_text()

        existing_slot = find_save_slot_by_name(
            save_name, list(self._save_slots_by_label.values())
        )
        if existing_slot is not None:
            self._show_confirmation(
                action=("overwrite_save", str(existing_slot.path)),
                title="Overwrite Save",
                description=(
                    f'Overwrite "{existing_slot.name}" with your current progress?'
                ),
                action_label="Overwrite",
            )
            return

        try:
            save_path = build_save_path(save_name, self.save_dir)
        except ValueError:
            self.game._window.show_feedback_label("Enter a save name.", 2.0)
            return

        self._save_to_path(save_path)

    def _confirm_overwrite_selected_save(self) -> None:
        """Ask for confirmation before overwriting the currently selected slot."""
        selected_slot = self._get_selected_save_slot()
        if selected_slot is None:
            self.game._window.show_feedback_label("Select a save to overwrite.", 2.0)
            return

        self._show_confirmation(
            action=("overwrite_save", str(selected_slot.path)),
            title="Overwrite Save",
            description=(
                f'Overwrite "{selected_slot.name}" with your current progress?'
            ),
            action_label="Overwrite",
        )

    def _confirm_delete_selected_save(self) -> None:
        """Ask for confirmation before deleting the currently selected slot."""
        selected_slot = self._get_selected_save_slot()
        if selected_slot is None:
            self.game._window.show_feedback_label("Select a save to delete.", 2.0)
            return

        self._show_confirmation(
            action=("delete_save", str(selected_slot.path)),
            title="Delete Save",
            description=f'Delete "{selected_slot.name}"? This cannot be undone.',
            action_label="Delete",
        )

    def _save_to_path(self, save_path: Path) -> None:
        """Persist game state to save_path and refresh the slot list."""
        self.game._game_state.save_game_state(str(save_path))
        self.game.current_save_path = str(save_path)
        self.game._window.show_feedback_label("Game saved!", 2.0)
        self._refresh_save_slots()
        if self._save_name_entry is not None:
            self._save_name_entry.set_text(save_path.stem)
        self._update_save_action_buttons()

    def _delete_save(self, save_path: Path) -> None:
        """Delete the file at save_path, clear the name entry, and refresh the list."""
        if save_path.exists():
            save_path.unlink()

        if getattr(self.game, "current_save_path", None) == str(save_path):
            self.game.current_save_path = None

        self.game._window.show_feedback_label("Save deleted.", 2.0)
        if self._save_name_entry is not None:
            self._save_name_entry.set_text("")
        self._refresh_save_slots()
        self._update_save_action_buttons()

    def _get_selected_save_slot(self) -> SaveSlot | None:
        """Return the SaveSlot for the currently highlighted list item, or None."""
        if self._selected_save_label is None:
            return None
        return self._save_slots_by_label.get(self._selected_save_label)

    def _quit_to_menu(self) -> None:
        """Prompt if unsaved progress exists, then reset to the main menu."""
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
        """Show a confirmation dialog before closing the application."""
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
        action: str | tuple[str, str],
        title: str,
        description: str,
        action_label: str,
    ) -> None:
        """Display a confirmation dialog and store the pending action."""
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
        """Return a centred Rect for the confirmation dialog."""
        width, height = self.game._window._screen.get_size()
        dialog_width = min(420, max(320, width - 80))
        dialog_height = 220
        return pygame.Rect(
            (width - dialog_width) // 2,
            (height - dialog_height) // 2,
            dialog_width,
            dialog_height,
        )

    def _save_panel_rect(self, screen) -> pygame.Rect:
        """Return the Rect for the save-menu panel, centred on screen."""
        width, height = screen.get_size()
        panel_width = 500
        panel_height = 400
        return pygame.Rect(
            (width - panel_width) // 2,
            max(40, (height - panel_height) // 2 - 30),
            panel_width,
            panel_height,
        )

    def _handle_confirmed_action(self) -> None:
        """Execute the pending action after the user confirms the dialog."""
        action = self._pending_action
        self._clear_confirmation()
        if action == "quit_to_menu":
            self.game.reset()
        elif action == "exit_to_desktop":
            self.game.quit()
        elif isinstance(action, tuple):
            action_name, action_path = action
            if action_name == "overwrite_save":
                self._save_to_path(Path(action_path))
            elif action_name == "delete_save":
                self._delete_save(Path(action_path))

    def _dismiss_confirmation(self) -> None:
        """Kill the confirmation dialog without taking action."""
        if self._confirm_dialog is None:
            return
        self._confirm_dialog.kill()
        self._clear_confirmation()

    def _clear_confirmation(self) -> None:
        """Reset dialog and pending-action references after a dialog closes."""
        self._confirm_dialog = None
        self._pending_action = None

    def _has_unsaved_progress(self) -> bool:
        """Return True when in-memory game state differs from the last save."""
        current_save_path = getattr(self.game, "current_save_path", None)
        if not current_save_path or not os.path.exists(current_save_path):
            return True

        try:
            saved_state = GameState.load_game_state(current_save_path)
        except (OSError, ValueError, TypeError, KeyError):
            return True

        return self.game._game_state.to_dict() != saved_state.to_dict()
