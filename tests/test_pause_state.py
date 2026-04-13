"""Tests for pause menu exit and unsaved-progress handling."""

from __future__ import annotations

from pathlib import Path

import pygame

from src.core.game_state import GameState
from src.states import PauseState as pause_state_module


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

    def set_relative_position(self, position) -> None:
        self.relative_rect.topleft = position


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
        self.reset_calls = 0
        self.quit_calls = 0
        self.state_changes: list[object] = []

    def reset(self) -> None:
        self.reset_calls += 1

    def quit(self) -> None:
        self.quit_calls += 1

    def change_state(self, new_state) -> None:
        self.state_changes.append(new_state)


def _patch_pause_ui(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(pause_state_module.pygame_gui, "UIManager", DummyManager)
    monkeypatch.setattr(pause_state_module.pygame_gui.elements, "UIButton", DummyButton)
    monkeypatch.setattr(
        pause_state_module.pygame_gui.windows,
        "UIConfirmationDialog",
        DummyDialog,
    )
    monkeypatch.setattr(pause_state_module, "SAVE_DIR", str(tmp_path))
    monkeypatch.setattr(
        pause_state_module,
        "SAVE_FILEPATH",
        str(tmp_path / "savegame.sqlite"),
    )


def _make_pause_state(monkeypatch, tmp_path: Path, game_state: GameState | None = None):
    _patch_pause_ui(monkeypatch, tmp_path)
    return pause_state_module.PauseState(DummyGame(game_state), DummyPlayState())


def test_has_unsaved_progress_is_false_when_save_matches_state(monkeypatch, tmp_path):
    pause_state = _make_pause_state(monkeypatch, tmp_path, GameState())

    pause_state.game._game_state.save_game_state(pause_state_module.SAVE_FILEPATH)

    assert pause_state._has_unsaved_progress() is False


def test_has_unsaved_progress_is_true_when_state_differs_from_save(monkeypatch, tmp_path):
    pause_state = _make_pause_state(monkeypatch, tmp_path, GameState())
    pause_state.game._game_state.save_game_state(pause_state_module.SAVE_FILEPATH)
    pause_state.game._game_state.spend(100)

    assert pause_state._has_unsaved_progress() is True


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
    assert pause_state._confirm_dialog.action_long_desc == "Exit to desktop and close the game?"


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
