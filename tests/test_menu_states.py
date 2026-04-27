"""Tests for main menu, load menu, and game-over UI states."""

from __future__ import annotations

import builtins
from pathlib import Path

import pygame

from src.core.game_state import GameState
from src.infra.save_slots import NO_SAVES_MESSAGE, format_save_slot_label, list_save_slots
from src.states import game_over_state as game_over_state_module
from src.states import load_game_state as load_game_state_module
from src.states import main_menu_state as main_menu_state_module


class DummyManager:
    def __init__(self, screen_size, *args, **kwargs) -> None:
        self.window_resolution = screen_size
        self.processed_events: list[object] = []
        self.updated_with: list[float] = []
        self.draw_calls = 0

    def process_events(self, event) -> None:
        self.processed_events.append(event)

    def update(self, dt) -> None:
        self.updated_with.append(dt)

    def draw_ui(self, screen) -> None:
        self.draw_calls += 1

    def set_window_resolution(self, size: tuple[int, int]) -> None:
        self.window_resolution = size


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


class DummyWindow:
    def __init__(self) -> None:
        self.feedback_messages: list[tuple[str, float]] = []

    def show_feedback_label(self, text: str, duration: float = 2.0) -> None:
        self.feedback_messages.append((text, duration))


class DummyGame:
    def __init__(self) -> None:
        self._window = DummyWindow()
        self.state_changes: list[object] = []
        self.load_calls: list[str] = []
        self.reset_calls = 0

    def change_state(self, new_state) -> None:
        self.state_changes.append(new_state)

    def load_game(self, filepath: str) -> None:
        self.load_calls.append(filepath)

    def reset(self) -> None:
        self.reset_calls += 1


def _mock_image_load(*args, **kwargs):
    return pygame.Surface((32, 32))


def _patch_main_menu_ui(monkeypatch) -> None:
    monkeypatch.setattr(main_menu_state_module.pygame_gui, "UIManager", DummyManager)
    monkeypatch.setattr(
        main_menu_state_module.pygame_gui.elements,
        "UIButton",
        DummyButton,
    )
    monkeypatch.setattr(main_menu_state_module.pygame.image, "load", _mock_image_load)


def _patch_game_over_ui(monkeypatch) -> None:
    monkeypatch.setattr(game_over_state_module.pygame_gui, "UIManager", DummyManager)
    monkeypatch.setattr(
        game_over_state_module.pygame_gui.elements,
        "UIButton",
        DummyButton,
    )


def _patch_load_game_ui(monkeypatch) -> None:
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
    monkeypatch.setattr(load_game_state_module.pygame.image, "load", _mock_image_load)


def test_main_menu_new_game_button_enters_play_state(monkeypatch):
    _patch_main_menu_ui(monkeypatch)
    game = DummyGame()

    class FakePlayState:
        def __init__(self, new_game) -> None:
            self.game = new_game

    monkeypatch.setattr(main_menu_state_module, "PlayState", FakePlayState)
    state = main_menu_state_module.MainMenuState(game)

    state.handle_event(
        pygame.event.Event(
            main_menu_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state.buttons[0]},
        )
    )

    assert isinstance(game.state_changes[-1], FakePlayState)


def test_main_menu_play_demo_builds_demo_and_shows_feedback(monkeypatch):
    _patch_main_menu_ui(monkeypatch)
    game = DummyGame()
    demo_calls: list[DummyGame] = []

    class FakePlayState:
        def __init__(self, new_game) -> None:
            self.game = new_game

    monkeypatch.setattr(main_menu_state_module, "PlayState", FakePlayState)
    monkeypatch.setattr(
        "src.infra.demo_scenario.build_demo_scenario",
        lambda incoming_game: (demo_calls.append(incoming_game), ("ok", "Demo ready"))[1],
    )

    state = main_menu_state_module.MainMenuState(game)
    state.handle_event(
        pygame.event.Event(
            main_menu_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state.buttons[1]},
        )
    )

    assert demo_calls == [game]
    assert isinstance(game.state_changes[-1], FakePlayState)
    assert game._window.feedback_messages[-1] == ("Demo ready", 5.0)


def test_main_menu_load_game_button_opens_load_state(monkeypatch):
    _patch_main_menu_ui(monkeypatch)
    game = DummyGame()

    class FakeLoadGameState:
        def __init__(self, new_game) -> None:
            self.game = new_game

    monkeypatch.setattr("src.states.load_game_state.LoadGameState", FakeLoadGameState)

    state = main_menu_state_module.MainMenuState(game)
    state.handle_event(
        pygame.event.Event(
            main_menu_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state.buttons[2]},
        )
    )

    assert isinstance(game.state_changes[-1], FakeLoadGameState)


def test_main_menu_exit_button_quits_and_exits(monkeypatch):
    _patch_main_menu_ui(monkeypatch)
    game = DummyGame()
    quit_calls: list[bool] = []
    exit_calls: list[bool] = []

    monkeypatch.setattr(main_menu_state_module.pygame, "quit", lambda: quit_calls.append(True))
    monkeypatch.setattr(builtins, "exit", lambda: exit_calls.append(True))

    state = main_menu_state_module.MainMenuState(game)
    state.handle_event(
        pygame.event.Event(
            main_menu_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state.buttons[3]},
        )
    )

    assert quit_calls == [True]
    assert exit_calls == [True]


def test_main_menu_update_and_render_refresh_layout(monkeypatch):
    _patch_main_menu_ui(monkeypatch)
    state = main_menu_state_module.MainMenuState(DummyGame())
    screen = pygame.Surface((800, 600))

    state.update(0.25)
    state.render(screen)

    assert state.manager.updated_with == [0.25]
    assert state.manager.draw_calls == 1
    assert state.manager.window_resolution == (800, 600)
    assert state._bg_size == (800, 600)
    assert state.buttons[0].relative_rect.topleft == (300, 300)


def test_game_over_button_resets_game(monkeypatch):
    _patch_game_over_ui(monkeypatch)
    game = DummyGame()
    state = game_over_state_module.GameOverState(game)

    state.handle_event(
        pygame.event.Event(
            game_over_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state._btn_menu},
        )
    )

    assert game.reset_calls == 1


def test_game_over_update_and_render_reflow_layout(monkeypatch):
    _patch_game_over_ui(monkeypatch)
    state = game_over_state_module.GameOverState(DummyGame())
    screen = pygame.Surface((640, 480))

    state.update(0.5)
    state.render(screen)

    assert state.manager.updated_with == [0.5]
    assert state.manager.draw_calls == 1
    assert state.manager.window_resolution == (640, 480)
    assert state._btn_menu.relative_rect.topleft == (220, 300)


def _make_load_state(monkeypatch, tmp_path: Path):
    _patch_load_game_ui(monkeypatch)
    return load_game_state_module.LoadGameState(DummyGame(), save_dir=str(tmp_path))


def test_load_menu_invalid_selection_disables_button_and_does_not_load(monkeypatch, tmp_path):
    state = _make_load_state(monkeypatch, tmp_path)
    state.save_list.selected_item = "Not a real save"

    state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_SELECTION_LIST_NEW_SELECTION,
            {"ui_element": state.save_list},
        )
    )
    state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state.load_button},
        )
    )

    assert state._selected_save_label is None
    assert state._get_selected_save_slot() is None
    assert state.load_button.enabled is False
    assert state.game.load_calls == []


def test_load_menu_update_and_render_reflow_layout(monkeypatch, tmp_path):
    state = _make_load_state(monkeypatch, tmp_path)
    screen = pygame.Surface((900, 700))

    state.update(0.75)
    state.render(screen)

    assert state.manager.updated_with == [0.75]
    assert state.manager.draw_calls == 1
    assert state.manager.window_resolution == (900, 700)
    assert state._bg_size == (900, 700)
    assert state.save_list.relative_rect.topleft == (240, 190)
    assert state.back_button.relative_rect.topleft == (290, 350)
    assert state.load_button.relative_rect.topleft == (460, 350)


def test_load_menu_returns_selected_slot(monkeypatch, tmp_path):
    save_path = tmp_path / "Campaign Alpha.sqlite"
    GameState().save_game_state(str(save_path))
    state = _make_load_state(monkeypatch, tmp_path)
    expected_slot = list_save_slots(str(tmp_path))[0]
    expected_label = format_save_slot_label(expected_slot)

    state.save_list.selected_item = expected_label
    state.handle_event(
        pygame.event.Event(
            load_game_state_module.pygame_gui.UI_SELECTION_LIST_NEW_SELECTION,
            {"ui_element": state.save_list},
        )
    )

    assert state.load_button.enabled is True
    assert state._get_selected_save_slot() == expected_slot


def test_load_menu_starts_with_no_selected_slot(monkeypatch, tmp_path):
    state = _make_load_state(monkeypatch, tmp_path)

    assert state.save_list.item_list == [NO_SAVES_MESSAGE]
    assert state._get_selected_save_slot() is None
