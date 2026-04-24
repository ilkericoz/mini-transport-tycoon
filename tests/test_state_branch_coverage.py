"""Branch-sweep tests to drive `src/states` to full coverage."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pygame

from src.core.action_stop_result import ActionStopResult
from src.core.place_road_result import PlaceRoadResult
from src.states import play_state as play_state_module
from src.ui.game_mode import GameMode
from tests.test_pause_state_more import DummyDialog as PauseDialog
from tests.test_pause_state_more import _make_pause_state
from tests.test_play_state_ui_more import DummyDialog as PlayDialog
from tests.test_play_state_ui_more import _make_play_state
from tests.test_play_state_ui_more import _make_route_for_drawing
from tests.test_play_state_ui_more import _make_stop


def test_pause_state_covers_remaining_guard_and_dispatch_branches(monkeypatch, tmp_path: Path):
    state = _make_pause_state(monkeypatch, tmp_path)

    state._update_save_menu_layout(pygame.Surface((800, 600)))
    state._open_save_menu()
    save_list = state._save_slot_list
    state._open_save_menu()
    assert state._save_slot_list is save_list

    create_calls: list[str] = []
    overwrite_calls: list[str] = []
    delete_calls: list[str] = []
    close_calls: list[str] = []
    monkeypatch.setattr(state, "_create_save", lambda: create_calls.append("create"))
    monkeypatch.setattr(
        state,
        "_confirm_overwrite_selected_save",
        lambda: overwrite_calls.append("overwrite"),
    )
    monkeypatch.setattr(
        state,
        "_confirm_delete_selected_save",
        lambda: delete_calls.append("delete"),
    )
    monkeypatch.setattr(state, "_close_save_menu", lambda: close_calls.append("close"))

    state._handle_save_menu_button(state._btn_create_save)
    state._handle_save_menu_button(state._btn_overwrite_save)
    state._handle_save_menu_button(state._btn_delete_save)
    state._handle_save_menu_button(state._btn_save_back)

    assert create_calls == ["create"]
    assert overwrite_calls == ["overwrite"]
    assert delete_calls == ["delete"]
    assert close_calls == ["close"]

    state._save_slot_list = None
    state._handle_save_slot_selection()
    state._btn_overwrite_save = None
    state._btn_delete_save = None
    state._update_save_action_buttons()
    state._refresh_save_slots()

    state._save_menu_active = False
    state._close_save_menu()


def test_pause_state_close_save_menu_is_noop_when_inactive(monkeypatch, tmp_path: Path):
    state = _make_pause_state(monkeypatch, tmp_path)

    state._save_menu_active = False
    state._close_save_menu()

    assert state._save_menu_active is False


def test_pause_state_confirms_overwrite_and_handles_pending_actions(monkeypatch, tmp_path: Path):
    save_path = tmp_path / "Campaign.sqlite"
    state = _make_pause_state(monkeypatch, tmp_path)
    state.game._game_state.save_game_state(str(save_path))
    state._open_save_menu()
    label = next(iter(state._save_slots_by_label))
    state._save_slot_list.selected_item = label
    state._handle_save_slot_selection()

    state._confirm_overwrite_selected_save()
    assert state._pending_action == ("overwrite_save", str(save_path))

    saved_paths: list[Path] = []
    state._pending_action = ("overwrite_save", str(save_path))
    state._confirm_dialog = PauseDialog(
        pygame.Rect(0, 0, 320, 220),
        "Overwrite",
        state.manager,
        "Overwrite Save",
        "Overwrite",
    )
    monkeypatch.setattr(state, "_save_to_path", lambda path: saved_paths.append(path))
    state._handle_confirmed_action()
    assert saved_paths == [save_path]

    state._pending_action = "quit_to_menu"
    state._confirm_dialog = PauseDialog(
        pygame.Rect(0, 0, 320, 220),
        "Quit",
        state.manager,
        "Quit",
        "Quit",
    )
    state._handle_confirmed_action()
    assert state.game.reset_calls == 1

    state._dismiss_confirmation()
    missing_path = tmp_path / "missing.sqlite"
    state.game.current_save_path = str(missing_path)
    assert state._has_unsaved_progress() is True

    state.game.current_save_path = str(save_path)
    monkeypatch.setattr(
        "src.core.game_state.GameState.load_game_state",
        lambda path: (_ for _ in ()).throw(TypeError("bad save")),
    )
    assert state._has_unsaved_progress() is True


def test_play_state_covers_remaining_event_guard_branches(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)

    state._on_window_resize(640, 480)
    assert state._finances_snapshot is None

    route = SimpleNamespace(id=3, stops=[SimpleNamespace(x=1, y=1)])
    dialog = PlayDialog(
        pygame.Rect(0, 0, 320, 220),
        "Delete",
        state._ui_mgr,
        "Delete Route",
        "Delete",
    )
    state._route_delete_dialog = dialog
    confirmed: list[str] = []
    monkeypatch.setattr(state, "_confirm_route_delete", lambda: confirmed.append("confirm"))
    state.handle_event(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (5, 5)}))

    state._route_delete_dialog = dialog
    state.handle_event(
        pygame.event.Event(
            play_state_module.pygame_gui.UI_CONFIRMATION_DIALOG_CONFIRMED,
            {"ui_element": dialog},
        )
    )
    assert confirmed == ["confirm"]

    cleared: list[str] = []
    state._route_delete_dialog = dialog
    monkeypatch.setattr(
        state,
        "_clear_route_delete_confirmation",
        lambda: cleared.append("clear"),
    )
    state.handle_event(
        pygame.event.Event(
            play_state_module.pygame_gui.UI_WINDOW_CLOSE,
            {"ui_element": dialog},
        )
    )
    assert cleared == ["clear"]

    state._route_delete_dialog = dialog
    window.stateful_events.clear()
    state.handle_event(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (10, 10)}))
    assert window.stateful_events
    state._route_delete_dialog = None

    state._route_panel.handle_button_result = ("modify", route)
    state.handle_event(
        pygame.event.Event(
            play_state_module.pygame_gui.UI_BUTTON_PRESSED,
            {"ui_element": object()},
        )
    )
    assert state._route_edit_target is route

    state._route_edit_target = None
    window.set_mode(GameMode.TERRAFORM)
    window.next_tile = (1, 1)
    window.feedback_messages.clear()
    game_state.terraform_raise = lambda x, y: "blocked"
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (10, 10)})
    )
    assert window.feedback_messages[-1] == ("blocked", 2.0)

    window.feedback_messages.clear()
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 4, "pos": (10, 10)})
    )
    assert window.feedback_messages == []

    state._update_drag_path()
    state._camera_drag_last_pos = None
    state._update_camera_drag((10, 10))
    state._camera_drag_last_pos = (10, 10)
    state._update_camera_drag((10, 10))

    window.next_tile = None
    state._handle_secondary_click_release((10, 10), GameMode.TERRAFORM)
    window.next_tile = (1, 1)
    game_state.terraform_lower = lambda x, y: "success"
    state._handle_secondary_click_release((10, 10), GameMode.TERRAFORM)
    assert window.feedback_messages[-1] == ("Terraformed!", 1.0)

    state._drag_tiles = [(999, 999)]
    state._place_drag_roads()

    state._get_build_preview_surface(16, False)
    state._route_build_click((999, 999))

    state._route_panel.handle_button_result = None
    state._fleet_panel.picker_button_result = ("unassign", object(), object())
    state._route_panel_snapshot = object()
    game_state.unassign_vehicle = lambda vehicle: (True, "Vehicle unassigned")
    state._handle_panel_buttons(object())
    assert state._route_panel_snapshot is None

    state._route_edit_target = route
    state._begin_route_edit(route)
    other_route = SimpleNamespace(id=4, stops=[SimpleNamespace(x=2, y=2)])
    state._begin_route_edit(other_route)
    assert window.feedback_messages[-1] == ("Finish the current route edit first", 2.0)

    state._route_edit_target = None
    state._route_delete_dialog = dialog
    state._show_route_delete_confirmation(route)
    state._route_delete_dialog = None
    state._show_route_delete_confirmation(route)
    old_dialog = state._route_delete_dialog
    state._show_route_delete_confirmation(route)
    assert state._route_delete_dialog is old_dialog

    state._route_delete_dialog = None
    state._dismiss_route_delete_confirmation()


def test_play_state_confirm_route_delete_noop_without_pending_route(monkeypatch):
    state, _window, game_state, _game = _make_play_state(monkeypatch)
    state._route_delete_dialog = PlayDialog(
        pygame.Rect(0, 0, 320, 220),
        "Delete",
        state._ui_mgr,
        "Delete Route",
        "Delete",
    )
    state._pending_route_delete = None
    deleted: list[object] = []
    game_state.delete_route = lambda route: deleted.append(route)

    state._confirm_route_delete()

    assert deleted == []
    assert state._route_delete_dialog is None


def test_play_state_covers_remaining_render_and_inspection_branches(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    screen = pygame.Surface((800, 600))
    window._hover_tile = (1, 1)

    # ROAD_BUILD single-hover preview and low-funds color branch
    window.set_mode(GameMode.ROAD_BUILD)
    state._hover_tile = (1, 1)
    state._is_dragging = False
    game_state._player_capital = 0
    state.render(screen)

    # TERRAFORM preview branches and low-funds cost branch
    window.set_mode(GameMode.TERRAFORM)
    state._hover_tile = (1, 1)
    game_state._player_capital = 0
    terrain_options = [
        (lambda tile: True, lambda tile: False),
        (lambda tile: False, lambda tile: True),
        (lambda tile: False, lambda tile: False),
    ]
    for can_raise, can_lower in terrain_options:
        state.game._terrain.can_terraform_raise = can_raise
        state.game._terrain.can_terraform_lower = can_lower
        state.render(screen)

    # STOP_PLACE low-funds cost branch
    window.set_mode(GameMode.STOP_PLACE)
    state._hover_tile = (1, 1)
    game_state._player_capital = 0
    game_state._can_place_stop = lambda x, y: (False, ActionStopResult.NO_ROAD)
    state.render(screen)

    # route path continue branch
    window.set_mode(GameMode.NORMAL)
    game_state._routes = [
        SimpleNamespace(id=1, full_path=[(1, 1)], stops=[SimpleNamespace(x=1, y=1)])
    ]
    state._render_route_paths(screen)

    # inspect and demolish early returns
    state._inspect_click((999, 999), (10, 10))
    state._demolish_mode((999, 999))
