"""Tests for the load game menu."""

from __future__ import annotations

import pygame

from src.core.game_state import GameState
from src.infra.save_slots import NO_SAVES_MESSAGE, format_save_slot_label, list_save_slots
from src.states import load_game_state as load_game_state_module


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

    def set_relative_position(self, position) -> None:
        self.relative_rect.topleft = position

    def enable(self) -> None:
        self.enabled = True

    def disable(self) -> None:
        self.enabled = False


class DummySelectionList:
    def __init__(self, relative_rect, item_list, manager) -> None:
        self.relative_rect = relative_rect
        self.item_list = list(item_list)
        self.manager = manager
        self.selected_item = None

    def set_relative_position(self, position) -> None:
        self.relative_rect.topleft = position

    def set_item_list(self, item_list) -> None:
        self.item_list = list(item_list)
        self.selected_item = None

    def get_single_selection(self):
        return self.selected_item


class DummyBackground:
    def convert(self):
        return self


class DummyGame:
    def __init__(self) -> None:
        self.load_calls: list[str] = []
        self.state_changes: list[object] = []

    def load_game(self, filepath: str) -> None:
        self.load_calls.append(filepath)

    def change_state(self, new_state) -> None:
        self.state_changes.append(new_state)


def _patch_load_ui(monkeypatch) -> None:
    monkeypatch.setattr(load_game_state_module.pygame_gui, "UIManager", DummyManager)
    monkeypatch.setattr(
        load_game_state_module.pygame_gui.elements,
        "UIButton",
        DummyButton,
    )
    monkeypatch.setattr(
        load_game_state_module.pygame_gui.elements,
        "UISelectionList",
        DummySelectionList,
    )
    monkeypatch.setattr(
        load_game_state_module.pygame.image,
        "load",
        lambda *args, **kwargs: DummyBackground(),
    )
    monkeypatch.setattr(
        load_game_state_module.pygame.transform,
        "scale",
        lambda surface, size: surface,
    )


def _make_load_state(monkeypatch, tmp_path):
    _patch_load_ui(monkeypatch)
    return load_game_state_module.LoadGameState(DummyGame(), save_dir=str(tmp_path))


def test_load_menu_shows_no_saves_found_and_disables_load(monkeypatch, tmp_path):
    load_state = _make_load_state(monkeypatch, tmp_path)

    assert load_state.save_list.item_list == [NO_SAVES_MESSAGE]
    assert load_state.load_button.enabled is False


def test_load_menu_lists_saves_with_timestamps_and_loads_selected_save(
    monkeypatch, tmp_path
):
    save_path = tmp_path / "Campaign Alpha.sqlite"
    GameState().save_game_state(str(save_path))
    load_state = _make_load_state(monkeypatch, tmp_path)
    expected_label = format_save_slot_label(list_save_slots(str(tmp_path))[0])

    assert load_state.save_list.item_list == [expected_label]

    load_state.save_list.selected_item = expected_label
    load_state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_SELECTION_LIST_NEW_SELECTION,
            {"ui_element": load_state.save_list},
        )
    )
    load_state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": load_state.load_button},
        )
    )

    assert load_state.load_button.enabled is True
    assert load_state.game.load_calls == [str(save_path)]


class DummyWindow:
    def show_feedback_label(self, text: str, duration: float) -> None:
        pass


def _make_load_state_with_window(monkeypatch, tmp_path):
    _patch_load_ui(monkeypatch)
    game = DummyGame()
    game._window = DummyWindow()
    state = load_game_state_module.LoadGameState(game, save_dir=str(tmp_path))
    return state


def test_delete_button_disabled_when_no_save_selected(monkeypatch, tmp_path):
    save_path = tmp_path / "MySave.sqlite"
    GameState().save_game_state(str(save_path))
    state = _make_load_state_with_window(monkeypatch, tmp_path)
    assert state.delete_button.enabled is False


def test_delete_button_enabled_after_selecting_save(monkeypatch, tmp_path):
    save_path = tmp_path / "MySave.sqlite"
    GameState().save_game_state(str(save_path))
    state = _make_load_state_with_window(monkeypatch, tmp_path)
    label = format_save_slot_label(list_save_slots(str(tmp_path))[0])
    state.save_list.selected_item = label
    state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_SELECTION_LIST_NEW_SELECTION,
            {"ui_element": state.save_list},
        )
    )
    assert state.delete_button.enabled is True


def test_delete_button_opens_confirmation_dialog(monkeypatch, tmp_path):
    save_path = tmp_path / "MySave.sqlite"
    GameState().save_game_state(str(save_path))
    state = _make_load_state_with_window(monkeypatch, tmp_path)
    label = format_save_slot_label(list_save_slots(str(tmp_path))[0])
    state.save_list.selected_item = label
    state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_SELECTION_LIST_NEW_SELECTION,
            {"ui_element": state.save_list},
        )
    )

    dialogs: list = []

    class DummyConfirmDialog:
        def __init__(self, **kwargs):
            dialogs.append(self)

    monkeypatch.setattr(
        load_game_state_module.pygame_gui.windows,
        "UIConfirmationDialog",
        DummyConfirmDialog,
    )
    state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state.delete_button},
        )
    )

    assert len(dialogs) == 1
    assert state._pending_delete_path == save_path


def test_confirm_dialog_deletes_save_and_refreshes_list(monkeypatch, tmp_path):
    save_path = tmp_path / "ToDelete.sqlite"
    GameState().save_game_state(str(save_path))
    assert save_path.exists()

    state = _make_load_state_with_window(monkeypatch, tmp_path)
    state._pending_delete_path = save_path

    state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_CONFIRMATION_DIALOG_CONFIRMED,
            {},
        )
    )

    assert not save_path.exists()
    assert state._pending_delete_path is None
    assert state.save_list.item_list == [NO_SAVES_MESSAGE]


def test_delete_clears_current_save_path_on_game(monkeypatch, tmp_path):
    save_path = tmp_path / "Active.sqlite"
    GameState().save_game_state(str(save_path))
    state = _make_load_state_with_window(monkeypatch, tmp_path)
    state.game.current_save_path = str(save_path)
    state._pending_delete_path = save_path

    state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_CONFIRMATION_DIALOG_CONFIRMED,
            {},
        )
    )

    assert state.game.current_save_path is None


def test_back_button_returns_to_main_menu(monkeypatch, tmp_path):
    load_state = _make_load_state(monkeypatch, tmp_path)

    class FakeMainMenuState:
        def __init__(self, game) -> None:
            self.game = game

    monkeypatch.setattr("src.states.main_menu_state.MainMenuState", FakeMainMenuState)

    load_state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": load_state.back_button},
        )
    )

    assert isinstance(load_state.game.state_changes[-1], FakeMainMenuState)
