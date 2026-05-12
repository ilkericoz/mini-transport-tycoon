from __future__ import annotations

import pygame
import pygame_gui

from src.infra.save_slots import (
    NO_SAVES_MESSAGE,
    SAVE_DIR,
    SaveSlot,
    format_save_slot_label,
    list_save_slots,
)
from src.states.state import State
from pathlib import Path


class LoadGameState(State):
    """State for browsing, loading, and deleting save slots."""

    def __init__(
        self,
        game,
        screen_size: tuple[int, int] = (1024, 768),
        save_dir: str = SAVE_DIR,
    ):
        """Build the save-slot list and navigation buttons."""
        super().__init__(game)
        self.screen_size = screen_size
        self.save_dir = save_dir
        self.manager = pygame_gui.UIManager(screen_size, "game/assets/theme.json")
        self.save_list = None
        self.load_button = None
        self.back_button = None
        self._save_slots_by_label: dict[str, SaveSlot] = {}
        self._selected_save_label: str | None = None
        self._build_ui()
        background = pygame.image.load("game/assets/images/bg.png").convert()
        self.background = pygame.transform.scale(background, (screen_size[0], screen_size[1]))
        self._bg_scaled = None
        self._bg_size = (0, 0)

    def handle_event(self, event):
        """Route UI events: selection, load, back, and delete buttons."""
        self.manager.process_events(event)

        if (
            event.type == pygame_gui.UI_SELECTION_LIST_NEW_SELECTION
            and event.ui_element == self.save_list
        ):
            self._handle_save_selection()
            return

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.back_button:
                from src.states.main_menu_state import MainMenuState

                self.game.change_state(MainMenuState(self.game))
            elif event.ui_element == self.load_button:
                selected_save = self._get_selected_save_slot()
                if selected_save is not None:
                    self.game.load_game(str(selected_save.path))
            elif event.ui_element == self.delete_button:
                selected_save = self._get_selected_save_slot()
                if selected_save is not None:
                    screen_w, screen_h = self.screen_size
                    pygame_gui.windows.UIConfirmationDialog(
                        rect=pygame.Rect( (screen_w - 300) // 2, (screen_h - 200) // 2, 300, 200),
                        manager=self.manager,
                        window_title="Delete Save",
                        action_long_desc=f'Delete "{selected_save.name}"? This cannot be undone.',
                        action_short_name="Delete",
                        blocking=True,
                    )
                    self._pending_delete_path = selected_save.path
        if event.type == pygame_gui.UI_CONFIRMATION_DIALOG_CONFIRMED:
            if getattr(self, "_pending_delete_path", None):
                self._delete_save(self._pending_delete_path)
                self._pending_delete_path = None

    def update(self, dt):
        """Tick the UI manager."""
        self.manager.update(dt)

    def render(self, screen):
        """Draw the background image, title, and UI elements."""
        screen.fill((30, 30, 30))
        current_size = screen.get_size()
        if self._bg_scaled is None or current_size != self._bg_size:
            self._bg_scaled = pygame.transform.scale(self.background, current_size)
            self._bg_size = current_size
        screen.blit(self._bg_scaled, (0, 0))
        self._update_layout(screen)
        font = pygame.font.Font(None, 64)
        title = font.render("Load Game", True, (255, 255, 255))
        title_rect = title.get_rect(center=(current_size[0] // 2, 100))
        screen.blit(title, title_rect)
        self.manager.draw_ui(screen)

    def _build_ui(self):
        """Create the save-slot list, load, back, and delete buttons."""
        self.save_list = pygame_gui.elements.UISelectionList(
            relative_rect=pygame.Rect(0, 0, 420, 140),
            item_list=[NO_SAVES_MESSAGE],
            manager=self.manager,
        )

        self.back_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 150, 50),
            text="Back to Menu",
            manager=self.manager,
        )

        self.delete_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 150, 50),
            text="Delete Save",
            manager=self.manager,
        )        

        self.load_button = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(0, 0, 150, 50),
            text="Load Game",
            manager=self.manager,
        )

        self._refresh_save_list()
        self.load_button.disable()
        self.delete_button.disable()

    def _refresh_save_list(self) -> None:
        """Reload save slots from disk and repopulate the list widget."""
        save_slots = list_save_slots(self.save_dir)
        self._save_slots_by_label = {
            format_save_slot_label(save_slot): save_slot for save_slot in save_slots
        }
        item_list = list(self._save_slots_by_label)
        if not item_list:
            item_list = [NO_SAVES_MESSAGE]
        self.save_list.set_item_list(item_list)
        self._selected_save_label = None
        self.load_button.disable()
        self.delete_button.disable()

    def _handle_save_selection(self) -> None:
        """Enable or disable action buttons based on the selected list item."""
        selected_label = self.save_list.get_single_selection()
        if selected_label in self._save_slots_by_label:
            self._selected_save_label = selected_label
            self.load_button.enable()
            self.delete_button.enable()
            return

        self._selected_save_label = None
        self.load_button.disable()
        self.delete_button.disable()

    def _get_selected_save_slot(self) -> SaveSlot | None:
        """Return the SaveSlot matching the current list selection, or None."""
        if self._selected_save_label is None:
            return None
        return self._save_slots_by_label.get(self._selected_save_label)

    def _update_layout(self, screen):
        """Reposition all UI elements to match the current window size."""
        width, height = screen.get_size()

        if (width, height) != self.screen_size:
            self.manager.set_window_resolution((width, height))
            self.screen_size = (width, height)

        center_x = width // 2
        center_y = height // 2
        list_width, list_height = 420, 140
        button_width = 150
        button_height = 50
        spacing = 20

        self.save_list.set_relative_position(
            (center_x - list_width // 2, center_y - list_height - spacing)
        )
        self.back_button.set_relative_position(
            (center_x - button_width - spacing // 2, center_y)
        )
        self.load_button.set_relative_position((center_x + spacing // 2, center_y))
        self.delete_button.set_relative_position((center_x + spacing // 2, center_y+button_height+spacing))

    def _delete_save(self, save_path) -> None:
        """Delete the save file at save_path and refresh the slot list."""
        save_path = Path(save_path)

        if save_path.exists():
            save_path.unlink()

        if getattr(self.game, "current_save_path", None) == str(save_path):
            self.game.current_save_path = None

        self.game._window.show_feedback_label("Save deleted.", 2.0)

        self._refresh_save_list()