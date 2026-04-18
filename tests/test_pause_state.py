"""Tests for pause menu save management and quit confirmations."""

from __future__ import annotations

from pathlib import Path

import pygame

from src.core.game_state import GameState
from src.infra.save_slots import NO_SAVES_MESSAGE, format_save_slot_label, list_save_slots
from src.states import pause_state as pause_state_module


class DummyManager:
    def __init__(self, *args, **kwargs) -> None:
        pass

    def process_events(self, event) -> None:
        pass

    def update(self, dt) -> None:
        pass

    def draw_ui(self, screen) -> None:
        pass


class DummyButton:
    def __init__(self, relative_rect, text, manager) -> None:
        self.relative_rect = relative_rect
        self.text = text
        self.manager = manager
        self.enabled = True
        self.killed = False
        self.visible = True

    def set_relative_position(self, position) -> None:
        self.relative_rect.topleft = position

    def enable(self) -> None:
        self.enabled = True

    def disable(self) -> None:
        self.enabled = False

    def hide(self) -> None:
        self.visible = False

    def show(self) -> None:
        self.visible = True

    def kill(self) -> None:
        self.killed = True


class DummySelectionList:
    def __init__(self, relative_rect, item_list, manager) -> None:
        self.relative_rect = relative_rect
        self.item_list = list(item_list)
        self.manager = manager
        self.selected_item = None
        self.killed = False

    def set_relative_position(self, position) -> None:
        self.relative_rect.topleft = position

    def set_item_list(self, item_list) -> None:
        self.item_list = list(item_list)
        self.selected_item = None

    def get_single_selection(self):
        return self.selected_item

    def kill(self) -> None:
        self.killed = True


class DummyTextEntryLine:
    def __init__(self, relative_rect, manager, placeholder_text=None) -> None:
        self.relative_rect = relative_rect
        self.manager = manager
        self.placeholder_text = placeholder_text
        self._text = ""
        self.killed = False

    def set_relative_position(self, position) -> None:
        self.relative_rect.topleft = position

    def set_text(self, text: str) -> None:
        self._text = text

    def get_text(self) -> str:
        return self._text

    def kill(self) -> None:
        self.killed = True


class DummyDialog:
    def __init__(
        self,
        rect,
        action_long_desc,
        manager,
        window_title,
        action_short_name,
    ) -> None:
        self.rect = rect
        self.action_long_desc = action_long_desc
        self.manager = manager
        self.window_title = window_title
        self.action_short_name = action_short_name
        self.killed = False

    def kill(self) -> None:
        self.killed = True


class DummyScreen:
    def get_size(self) -> tuple[int, int]:
        return (1024, 768)


class DummyWindow:
    def __init__(self) -> None:
        self._screen = DummyScreen()
        self.feedback_messages: list[tuple[str, float]] = []

    def show_feedback_label(self, text: str, duration: float = 2.0) -> None:
        self.feedback_messages.append((text, duration))


class DummyPlayState:
    def render(self, screen) -> None:
        pass


class DummyGame:
    def __init__(self, game_state: GameState | None = None) -> None:
        self._game_state = game_state or GameState()
        self._window = DummyWindow()
        self.current_save_path: str | None = None
        self.reset_calls = 0
        self.quit_calls = 0
        self.state_changes: list[object] = []

    def reset(self) -> None:
        self.reset_calls += 1

    def quit(self) -> None:
        self.quit_calls += 1

    def change_state(self, new_state) -> None:
        self.state_changes.append(new_state)


def _patch_pause_ui(monkeypatch) -> None:
    monkeypatch.setattr(pause_state_module.pygame_gui, "UIManager", DummyManager)
    monkeypatch.setattr(pause_state_module.pygame_gui.elements, "UIButton", DummyButton)
    monkeypatch.setattr(
        pause_state_module.pygame_gui.elements,
        "UISelectionList",
        DummySelectionList,
    )
    monkeypatch.setattr(
        pause_state_module.pygame_gui.elements,
        "UITextEntryLine",
        DummyTextEntryLine,
    )
    monkeypatch.setattr(
        pause_state_module.pygame_gui.windows,
        "UIConfirmationDialog",
        DummyDialog,
    )


def _make_pause_state(monkeypatch, tmp_path: Path, game_state: GameState | None = None):
    _patch_pause_ui(monkeypatch)
    return pause_state_module.PauseState(
        DummyGame(game_state), DummyPlayState(), save_dir=str(tmp_path)
    )


def _select_first_save(pause_state) -> str:
    label = next(iter(pause_state._save_slots_by_label))
    pause_state._save_slot_list.selected_item = label
    pause_state._handle_save_slot_selection()
    return label


def test_has_unsaved_progress_is_false_when_current_save_matches_state(
    monkeypatch, tmp_path
):
    pause_state = _make_pause_state(monkeypatch, tmp_path, GameState())
    filepath = tmp_path / "slot_a.sqlite"
    pause_state.game._game_state.save_game_state(str(filepath))
    pause_state.game.current_save_path = str(filepath)

    assert pause_state._has_unsaved_progress() is False


def test_has_unsaved_progress_is_true_when_state_differs_from_current_save(
    monkeypatch, tmp_path
):
    pause_state = _make_pause_state(monkeypatch, tmp_path, GameState())
    filepath = tmp_path / "slot_a.sqlite"
    pause_state.game._game_state.save_game_state(str(filepath))
    pause_state.game.current_save_path = str(filepath)
    pause_state.game._game_state.spend(100)

    assert pause_state._has_unsaved_progress() is True


def test_open_save_menu_shows_no_saves_found_when_directory_is_empty(
    monkeypatch, tmp_path
):
    pause_state = _make_pause_state(monkeypatch, tmp_path)

    pause_state._open_save_menu()

    assert pause_state._save_menu_active is True
    assert pause_state._save_slot_list.item_list == [NO_SAVES_MESSAGE]
    assert pause_state._btn_overwrite_save.enabled is False
    assert pause_state._btn_delete_save.enabled is False


def test_open_save_menu_lists_save_names_with_timestamps(monkeypatch, tmp_path):
    save_path = tmp_path / "Campaign One.sqlite"
    GameState().save_game_state(str(save_path))

    pause_state = _make_pause_state(monkeypatch, tmp_path)
    pause_state._open_save_menu()

    expected_label = format_save_slot_label(list_save_slots(str(tmp_path))[0])

    assert pause_state._save_slot_list.item_list == [expected_label]


def test_create_save_writes_named_slot_and_tracks_it(monkeypatch, tmp_path):
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    pause_state._open_save_menu()
    pause_state._save_name_entry.set_text("Campaign Alpha")

    pause_state._create_save()

    save_path = tmp_path / "Campaign Alpha.sqlite"
    assert save_path.exists()
    assert pause_state.game.current_save_path == str(save_path)
    assert pause_state.game._window.feedback_messages[-1] == ("Game saved!", 2.0)
    assert any(
        label.startswith("Campaign Alpha | ")
        for label in pause_state._save_slot_list.item_list
    )


def test_create_save_with_existing_name_requires_overwrite_confirmation(
    monkeypatch, tmp_path
):
    save_path = tmp_path / "Campaign Alpha.sqlite"
    GameState().save_game_state(str(save_path))
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    pause_state._open_save_menu()
    pause_state._save_name_entry.set_text("Campaign Alpha")

    pause_state._create_save()

    assert pause_state._pending_action == ("overwrite_save", str(save_path))
    assert pause_state._confirm_dialog.window_title == "Overwrite Save"


def test_delete_save_requires_confirmation_and_removes_file(monkeypatch, tmp_path):
    save_path = tmp_path / "Campaign Alpha.sqlite"
    GameState().save_game_state(str(save_path))
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    pause_state.game.current_save_path = str(save_path)
    pause_state._open_save_menu()
    _select_first_save(pause_state)

    pause_state._confirm_delete_selected_save()
    pause_state._handle_confirmed_action()

    assert save_path.exists() is False
    assert pause_state.game.current_save_path is None
    assert pause_state.game._window.feedback_messages[-1] == ("Save deleted.", 2.0)
    assert pause_state._save_slot_list.item_list == [NO_SAVES_MESSAGE]


def test_quit_to_menu_resets_immediately_when_progress_is_saved(monkeypatch, tmp_path):
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    monkeypatch.setattr(pause_state, "_has_unsaved_progress", lambda: False)

    pause_state._quit_to_menu()

    assert pause_state.game.reset_calls == 1
    assert pause_state._confirm_dialog is None


def test_quit_to_menu_requires_confirmation_when_progress_is_unsaved(
    monkeypatch, tmp_path
):
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    monkeypatch.setattr(pause_state, "_has_unsaved_progress", lambda: True)

    pause_state._quit_to_menu()

    assert pause_state.game.reset_calls == 0
    assert pause_state._pending_action == "quit_to_menu"
    assert pause_state._confirm_dialog.window_title == "Unsaved Progress"
    assert "unsaved progress" in pause_state._confirm_dialog.action_long_desc.lower()


def test_exit_to_desktop_always_opens_confirmation(monkeypatch, tmp_path):
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    monkeypatch.setattr(pause_state, "_has_unsaved_progress", lambda: False)

    pause_state._exit_to_desktop()

    assert pause_state.game.quit_calls == 0
    assert pause_state._pending_action == "exit_to_desktop"
    assert pause_state._confirm_dialog.window_title == "Exit to Desktop"
    assert (
        pause_state._confirm_dialog.action_long_desc
        == "Exit to desktop and close the game?"
    )


def test_exit_to_desktop_warns_about_unsaved_progress(monkeypatch, tmp_path):
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    monkeypatch.setattr(pause_state, "_has_unsaved_progress", lambda: True)

    pause_state._exit_to_desktop()

    assert pause_state.game.quit_calls == 0
    assert pause_state._pending_action == "exit_to_desktop"
    assert "unsaved progress" in pause_state._confirm_dialog.action_long_desc.lower()


def test_confirmed_exit_action_calls_game_quit(monkeypatch, tmp_path):
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    pause_state._pending_action = "exit_to_desktop"
    pause_state._confirm_dialog = DummyDialog(
        pygame.Rect(0, 0, 320, 220),
        "Exit to desktop and close the game?",
        pause_state.manager,
        "Exit to Desktop",
        "Exit",
    )

    pause_state._handle_confirmed_action()

    assert pause_state.game.quit_calls == 1
    assert pause_state._confirm_dialog is None
    assert pause_state._pending_action is None


def test_escape_dismisses_confirmation_dialog(monkeypatch, tmp_path):
    pause_state = _make_pause_state(monkeypatch, tmp_path)
    dialog = DummyDialog(
        pygame.Rect(0, 0, 320, 220),
        "Exit to desktop and close the game?",
        pause_state.manager,
        "Exit to Desktop",
        "Exit",
    )
    pause_state._pending_action = "exit_to_desktop"
    pause_state._confirm_dialog = dialog

    pause_state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert dialog.killed is True
    assert pause_state._confirm_dialog is None
    assert pause_state._pending_action is None
