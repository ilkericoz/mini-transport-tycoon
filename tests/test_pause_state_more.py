"""Additional branch coverage for PauseState."""

from __future__ import annotations

from pathlib import Path

import pygame
import pytest

from src.core.game_state import GameState
from src.infra.save_slots import format_save_slot_label, list_save_slots
from src.states import pause_state as pause_state_module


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


class DummyWindow:
    def __init__(self) -> None:
        self._screen = pygame.Surface((1024, 768))
        self.feedback_messages: list[tuple[str, float]] = []

    def show_feedback_label(self, text: str, duration: float = 2.0) -> None:
        self.feedback_messages.append((text, duration))


class DummyPlayState:
    def __init__(self) -> None:
        self.render_calls = 0

    def render(self, screen) -> None:
        self.render_calls += 1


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


def _make_pause_state(
    monkeypatch,
    tmp_path: Path,
    game_state: GameState | None = None,
    play_state: DummyPlayState | None = None,
):
    _patch_pause_ui(monkeypatch)
    play = play_state or DummyPlayState()
    return pause_state_module.PauseState(
        DummyGame(game_state),
        play,
        save_dir=str(tmp_path),
    )


def _make_dialog(state) -> DummyDialog:
    return DummyDialog(
        pygame.Rect(0, 0, 320, 220),
        "Confirm action",
        state.manager,
        "Confirm",
        "OK",
    )


def test_handle_event_confirmation_confirmed_executes_pending_action(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state._pending_action = "exit_to_desktop"
    state._confirm_dialog = _make_dialog(state)

    state.handle_event(
        pygame.event.Event(
            pause_state_module.pygame_gui.UI_CONFIRMATION_DIALOG_CONFIRMED,
            {"ui_element": state._confirm_dialog},
        )
    )

    assert state.game.quit_calls == 1
    assert state._confirm_dialog is None
    assert state._pending_action is None


def test_handle_event_window_close_clears_confirmation(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    dialog = _make_dialog(state)
    state._pending_action = "exit_to_desktop"
    state._confirm_dialog = dialog

    state.handle_event(
        pygame.event.Event(
            pause_state_module.pygame_gui.UI_WINDOW_CLOSE,
            {"ui_element": dialog},
        )
    )

    assert dialog.killed is False
    assert state._confirm_dialog is None
    assert state._pending_action is None


def test_handle_event_selection_updates_selected_save_and_entry(monkeypatch, tmp_path):
    save_path = tmp_path / "Campaign Alpha.sqlite"
    GameState().save_game_state(str(save_path))
    state = _make_pause_state(monkeypatch, tmp_path)
    state._open_save_menu()
    label = format_save_slot_label(list_save_slots(str(tmp_path))[0])
    state._save_slot_list.selected_item = label

    state.handle_event(
        pygame.event.Event(
            pause_state_module.pygame_gui.UI_SELECTION_LIST_NEW_SELECTION,
            {"ui_element": state._save_slot_list},
        )
    )

    assert state._selected_save_label == label
    assert state._save_name_entry.get_text() == "Campaign Alpha"
    assert state._btn_overwrite_save.enabled is True
    assert state._btn_delete_save.enabled is True


def test_escape_closes_save_menu_before_resuming(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state._open_save_menu()

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert state._save_menu_active is False
    assert state._save_slot_list is None
    assert all(btn.visible for btn in (state._btn_resume, state._btn_save, state._btn_quit, state._btn_exit))
    assert state.game.state_changes == []


def test_escape_resumes_game_from_root_pause_menu(monkeypatch, tmp_path):
    game_state = GameState(running=False)
    play_state = DummyPlayState()
    state = _make_pause_state(monkeypatch, tmp_path, game_state=game_state, play_state=play_state)

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert state.game._game_state.running is True
    assert state.game.state_changes == [play_state]


def test_button_press_is_ignored_while_confirmation_is_open(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state._confirm_dialog = _make_dialog(state)
    calls: list[str] = []
    monkeypatch.setattr(state, "_resume", lambda: calls.append("resume"))

    state.handle_event(
        pygame.event.Event(
            pause_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state._btn_resume},
        )
    )

    assert calls == []


@pytest.mark.parametrize(
    ("button_attr", "method_name"),
    [
        ("_btn_resume", "_resume"),
        ("_btn_save", "_open_save_menu"),
        ("_btn_quit", "_quit_to_menu"),
        ("_btn_exit", "_exit_to_desktop"),
    ],
)
def test_root_buttons_dispatch_to_expected_handlers(
    monkeypatch,
    tmp_path,
    button_attr: str,
    method_name: str,
):
    state = _make_pause_state(monkeypatch, tmp_path)
    calls: list[str] = []
    monkeypatch.setattr(state, method_name, lambda: calls.append(method_name))

    state.handle_event(
        pygame.event.Event(
            pause_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": getattr(state, button_attr)},
        )
    )

    assert calls == [method_name]


def test_save_menu_button_event_delegates_to_save_menu_handler(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state._open_save_menu()
    pressed: list[object] = []
    monkeypatch.setattr(state, "_handle_save_menu_button", lambda ui_element: pressed.append(ui_element))

    state.handle_event(
        pygame.event.Event(
            pause_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": state._btn_create_save},
        )
    )

    assert pressed == [state._btn_create_save]


def test_render_updates_root_layout_and_save_panel_layout(monkeypatch, tmp_path):
    play_state = DummyPlayState()
    state = _make_pause_state(monkeypatch, tmp_path, play_state=play_state)
    screen = pygame.Surface((900, 700))

    state.update(0.2)
    state.render(screen)
    state._open_save_menu()
    state.render(screen)

    assert play_state.render_calls == 2
    assert state.manager.updated_with == [0.2]
    assert state.manager.draw_calls == 2
    assert state.manager.window_resolution == (900, 700)
    assert state._btn_resume.relative_rect.topleft == (350, 350)
    assert state._save_slot_list.relative_rect.topleft == (220, 175)
    assert state._btn_save_back.relative_rect.topleft == (455, 445)


def test_open_save_menu_prefills_current_save_name(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state.game.current_save_path = str(tmp_path / "campaign_alpha.sqlite")

    state._open_save_menu()

    assert state._save_name_entry.get_text() == "campaign_alpha"


def test_close_save_menu_kills_elements_and_restores_root_buttons(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state._open_save_menu()
    elements = [
        state._save_slot_list,
        state._save_name_entry,
        state._btn_create_save,
        state._btn_overwrite_save,
        state._btn_delete_save,
        state._btn_save_back,
    ]

    state._close_save_menu()

    assert state._save_menu_active is False
    assert all(getattr(element, "killed", False) for element in elements)
    assert all(btn.visible for btn in (state._btn_resume, state._btn_save, state._btn_quit, state._btn_exit))


def test_create_save_with_blank_name_shows_feedback(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state._open_save_menu()

    state._create_save()

    assert state.game._window.feedback_messages[-1] == ("Enter a save name.", 2.0)


def test_overwrite_and_delete_without_selection_show_feedback(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state._open_save_menu()

    state._confirm_overwrite_selected_save()
    state._confirm_delete_selected_save()

    assert state.game._window.feedback_messages == [
        ("Select a save to overwrite.", 2.0),
        ("Select a save to delete.", 2.0),
    ]


def test_show_confirmation_is_noop_when_dialog_is_already_open(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    dialog = _make_dialog(state)
    state._confirm_dialog = dialog
    state._pending_action = "existing"

    state._show_confirmation(
        action="new",
        title="New",
        description="New description",
        action_label="Go",
    )

    assert state._confirm_dialog is dialog
    assert state._pending_action == "existing"


def test_invalid_save_slot_selection_clears_selection(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state._open_save_menu()
    state._save_slot_list.selected_item = "Missing save"

    state._handle_save_slot_selection()

    assert state._selected_save_label is None
    assert state._btn_overwrite_save.enabled is False
    assert state._btn_delete_save.enabled is False


def test_dialog_and_save_panel_rect_scale_with_screen_size(monkeypatch, tmp_path):
    state = _make_pause_state(monkeypatch, tmp_path)
    state.game._window._screen = pygame.Surface((500, 360))

    dialog_rect = state._dialog_rect()
    panel_rect = state._save_panel_rect(pygame.Surface((500, 360)))

    assert dialog_rect == pygame.Rect(40, 70, 420, 220)
    assert panel_rect == pygame.Rect(0, 40, 500, 400)
