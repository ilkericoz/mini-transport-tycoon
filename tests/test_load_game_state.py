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
