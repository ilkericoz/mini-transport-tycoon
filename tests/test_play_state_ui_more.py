"""Additional coverage for PlayState event handling and UI helpers."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pygame
import pytest

from src.core.action_stop_result import ActionStopResult
from src.core.bus_type import BusType
from src.core.game_state import GameState
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.map import CityData, FacilityData, Map
from src.core.place_road_result import PlaceRoadResult
from src.core.route import Route
from src.core.tile import Tile
from src.core.vehicle_state import VehicleState
from src.states import play_state as play_state_module
from src.ui.game_mode import GameMode
from tests.helpers import make_mock_surface


class DummyUIManager:
    def __init__(self) -> None:
        self.hovering = False

    def get_hovering_any_element(self) -> bool:
        return self.hovering


class DummyButton:
    def __init__(self, relative_rect, text, manager, object_id=None) -> None:
        self.relative_rect = relative_rect
        self.text = text
        self.manager = manager
        self.object_id = object_id
        self.killed = False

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


class DummyPanel:
    def __init__(self, *args, **kwargs) -> None:
        self.visible = False
        self.route_picker_open = False
        self.on_resize_calls: list[tuple] = []
        self.rebuild_calls: list[tuple] = []
        self.handle_button_result = None
        self.picker_button_result = None
        self.open_route_picker_calls: list[object] = []

    def toggle(self) -> None:
        self.visible = not self.visible

    def on_resize(self, *args) -> None:
        self.on_resize_calls.append(args)

    def rebuild(self, *args) -> None:
        self.rebuild_calls.append(args)

    def hide(self) -> None:
        self.visible = False

    def update(self, *args, **kwargs) -> None:
        pass

    def _close_route_picker(self) -> None:
        self.route_picker_open = False

    def handle_button(self, ui_element):
        return self.handle_button_result

    def handle_picker_button(self, ui_element):
        return self.picker_button_result

    def open_route_picker(self, vehicle) -> None:
        self.open_route_picker_calls.append(vehicle)
        self.route_picker_open = True


class DummyInspectPanel(DummyPanel):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.show_calls: list[tuple[str, object]] = []
        self.update_calls: list[object] = []

    def show_vehicle(self, vehicle, screen_pos, screen_size) -> None:
        self.visible = True
        self.show_calls.append(("vehicle", vehicle))

    def show_stop(self, stop, screen_pos, screen_size) -> None:
        self.visible = True
        self.show_calls.append(("stop", stop))

    def show_city(self, city, screen_pos, screen_size) -> None:
        self.visible = True
        self.show_calls.append(("city", city))

    def show_facility(self, facility, screen_pos, screen_size) -> None:
        self.visible = True
        self.show_calls.append(("facility", facility))

    def show_tile(self, tile, screen_pos, screen_size) -> None:
        self.visible = True
        self.show_calls.append(("tile", tile))

    def update(self, selected_tile) -> None:
        self.update_calls.append(selected_tile)


class DummyTooltip:
    def __init__(self, *args, **kwargs) -> None:
        self.render_calls: list[tuple] = []

    def render(self, *args) -> None:
        self.render_calls.append(args)


class DummyFloatingText:
    def __init__(self, text: str, x: float, y: float) -> None:
        self.text = text
        self.x = x
        self.y = y
        self.alive = True
        self.update_calls: list[float] = []
        self.render_calls: list[tuple] = []

    def update(self, dt: float) -> None:
        self.update_calls.append(dt)

    def render(self, *args) -> None:
        self.render_calls.append(args)


class DummyCamera:
    def __init__(self) -> None:
        self.moves: list[tuple[int, int]] = []
        self._offset = (0.0, 0.0)

    def get_offset(self) -> tuple[float, float]:
        return self._offset

    def move(self, dx: int, dy: int) -> None:
        self.moves.append((dx, dy))
        self._offset = (self._offset[0] + dx, self._offset[1] + dy)


class DummyMinimap:
    def __init__(self, rect: pygame.Rect) -> None:
        self.rect = rect

    def contains_point(self, x: int, y: int, screen_size: tuple[int, int]) -> bool:
        return self.rect.collidepoint(x, y)


class DummyWindow:
    def __init__(self, mode: GameMode = GameMode.NORMAL) -> None:
        self._screen = pygame.Surface((800, 600))
        self._ui_manager = DummyUIManager()
        self._camera = DummyCamera()
        self._minimap = DummyMinimap(pygame.Rect(720, 10, 60, 60))
        self._bottom_panel_height = 80
        self._mode = mode
        self._hover_tile = None
        self.feedback_messages: list[tuple[str, float]] = []
        self.stateful_events: list[object] = []
        self.resize_callbacks: list = []
        self.render_world_calls = 0
        self.render_minimap_overlay_calls = 0
        self.render_ui_calls = 0
        self.handle_input_calls = 0
        self.update_calls: list[float] = []
        self.next_tile: tuple[int, int] | None = None
        self.minimap_clicked = False
        self.mode_changes: list[GameMode] = []

    @property
    def mode(self) -> GameMode:
        return self._mode

    def set_mode(self, mode: GameMode) -> None:
        self._mode = mode
        self.mode_changes.append(mode)

    def add_resize_callback(self, callback) -> None:
        self.resize_callbacks.append(callback)

    def handle_event(self, event) -> None:
        self.stateful_events.append(event)

    def handle_input(self) -> None:
        self.handle_input_calls += 1

    def update(self, dt: float) -> None:
        self.update_calls.append(dt)

    def handle_minimap_click(self, pos: tuple[int, int]) -> bool:
        return self.minimap_clicked

    def screen_to_tile(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        return self.next_tile

    def show_feedback_label(self, text: str, duration: float = 2.0) -> None:
        self.feedback_messages.append((text, duration))

    def render_world(self) -> None:
        self.render_world_calls += 1

    def render_minimap_overlay(self) -> None:
        self.render_minimap_overlay_calls += 1

    def render_ui(self) -> None:
        self.render_ui_calls += 1


class DummyGame:
    def __init__(self, window: DummyWindow, game_state: GameState) -> None:
        self._window = window
        self._game_state = game_state
        self._map = game_state.game_map
        self._terrain = SimpleNamespace(
            can_build=lambda tile: True,
            can_terraform_raise=lambda tile: True,
            can_terraform_lower=lambda tile: True,
        )
        self.state_changes: list[object] = []

    def change_state(self, new_state) -> None:
        self.state_changes.append(new_state)


def _patch_play_state_ui(monkeypatch) -> None:
    monkeypatch.setattr(play_state_module.pygame_gui.elements, "UIButton", DummyButton)
    monkeypatch.setattr(play_state_module.pygame_gui.windows, "UIConfirmationDialog", DummyDialog)
    monkeypatch.setattr(play_state_module, "VehicleShopPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "FleetPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "RoutePanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "InspectPanel", DummyInspectPanel)
    monkeypatch.setattr(play_state_module, "FinancesPanel", DummyPanel)
    monkeypatch.setattr(play_state_module, "HoverTooltip", DummyTooltip)
    monkeypatch.setattr(play_state_module, "FloatingText", DummyFloatingText)


def _make_map(width: int = 8, height: int = 8) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = [
        [Tile(x, y, height=1.0) for x in range(width)]
        for y in range(height)
    ]
    return game_map


def _make_game_state() -> GameState:
    return GameState(game_map=_make_map(), player_capital=1_500)


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_stop(_mock_load, x: int, y: int):
    from src.core.stop import Stop

    return Stop(x, y, 32, 32)


def _make_route_for_drawing() -> SimpleNamespace:
    return SimpleNamespace(
        id=7,
        full_path=[(1, 1), (2, 1), (3, 1)],
        stops=[SimpleNamespace(x=1, y=1), SimpleNamespace(x=3, y=1)],
    )


def _make_play_state(monkeypatch, mode: GameMode = GameMode.NORMAL):
    _patch_play_state_ui(monkeypatch)
    game_state = _make_game_state()
    window = DummyWindow(mode=mode)
    game = DummyGame(window, game_state)
    state = play_state_module.PlayState(game, screen_size=window._screen.get_size())
    return state, window, game_state, game


def test_on_window_resize_rebuilds_buttons_panels_and_finances_snapshot(monkeypatch):
    state, _window, _game_state, _game = _make_play_state(monkeypatch)
    state._finances_panel.visible = True
    old_buttons = [state._finances_btn, state._routes_btn, state._shop_btn, state._fleet_btn]

    state._on_window_resize(1024, 768)

    assert all(button.killed for button in old_buttons)
    assert state._vehicle_shop.on_resize_calls[-1] == (1024, 768)
    assert state._fleet_panel.on_resize_calls[-1] == (1024, 768, [], [])
    assert state._route_panel.on_resize_calls[-1][0:2] == (1024, 768)
    assert state._finances_panel.on_resize_calls[-1][0:2] == (1024, 768)
    assert state._route_panel_snapshot is None
    assert state._finances_snapshot == state._finances_panel_state()


def test_escape_closes_route_picker_before_any_other_pause_action(monkeypatch):
    state, _window, _game_state, _game = _make_play_state(monkeypatch)
    state._fleet_panel.route_picker_open = True

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert state._fleet_panel.route_picker_open is False


def test_escape_dismisses_route_delete_dialog(monkeypatch):
    state, _window, _game_state, _game = _make_play_state(monkeypatch)
    dialog = DummyDialog(pygame.Rect(0, 0, 320, 220), "Delete?", None, "Delete", "Delete")
    state._route_delete_dialog = dialog

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert dialog.killed is True
    assert state._route_delete_dialog is None
    assert state._pending_route_delete is None


def test_escape_cancels_route_edit_before_other_actions(monkeypatch):
    state, _window, _game_state, _game = _make_play_state(monkeypatch)
    state._route_edit_target = SimpleNamespace(id=3)
    cancelled: list[bool] = []
    monkeypatch.setattr(state, "_cancel_route_edit", lambda: cancelled.append(True))

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert cancelled == [True]


def test_escape_clears_route_selection_with_feedback(monkeypatch):
    state, window, _game_state, _game = _make_play_state(monkeypatch)
    state._route_selected_stops = [object()]

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert state._route_selected_stops == []
    assert window.feedback_messages[-1] == ("Route cancelled", 2.0)


def test_escape_hides_inspect_panel_before_pausing(monkeypatch):
    state, _window, _game_state, _game = _make_play_state(monkeypatch)
    state._inspect_panel.visible = True

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert state._inspect_panel.visible is False


def test_escape_pauses_game_and_enters_pause_state(monkeypatch):
    state, _window, game_state, game = _make_play_state(monkeypatch)

    class FakePauseState:
        def __init__(self, new_game, play_state) -> None:
            self.game = new_game
            self.play_state = play_state

    monkeypatch.setattr("src.states.pause_state.PauseState", FakePauseState)

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_ESCAPE}))

    assert game_state.running is False
    assert isinstance(game.state_changes[-1], FakePauseState)
    assert game.state_changes[-1].play_state is state


def test_keyboard_shortcuts_toggle_routes_and_confirm_route_build(monkeypatch):
    state, window, _game_state, _game = _make_play_state(monkeypatch, mode=GameMode.ROUTE_BUILD)
    confirms: list[str] = []
    state._route_selected_stops = [object(), object()]
    monkeypatch.setattr(state, "_route_build_confirm", lambda: confirms.append("confirm"))

    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_r}))
    state.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN}))

    assert state._show_routes is False
    assert window.feedback_messages[0] == ("Routes hidden", 1.0)
    assert confirms == ["confirm"]


def test_panel_toggle_buttons_flip_visibility_and_dirty_flags(monkeypatch):
    state, _window, _game_state, _game = _make_play_state(monkeypatch)

    for button in (state._finances_btn, state._routes_btn, state._shop_btn, state._fleet_btn):
        state.handle_event(
            pygame.event.Event(
                play_state_module.pygame_gui.UI_BUTTON_PRESSED,
                {"ui_element": button},
            )
        )

    assert state._finances_panel.visible is True
    assert state._route_panel.visible is True
    assert state._vehicle_shop.visible is True
    assert state._fleet_panel.visible is True
    assert state._finances_dirty is True
    assert state._route_panel_snapshot is None
    assert state._fleet_dirty is True


def test_handle_event_cancels_route_edit_when_mode_switches_away(monkeypatch):
    state, window, _game_state, _game = _make_play_state(monkeypatch)
    window.set_mode(GameMode.NORMAL)
    state._route_edit_target = SimpleNamespace(id=4)
    cancelled: list[bool] = []
    monkeypatch.setattr(state, "_cancel_route_edit", lambda: cancelled.append(True))

    state.handle_event(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (40, 40)}))

    assert cancelled == [True]


def test_handle_event_clears_selection_and_hides_inspect_panel_when_leaving_modes(monkeypatch):
    state, window, _game_state, _game = _make_play_state(monkeypatch)
    window.set_mode(GameMode.NORMAL)
    state._route_selected_stops = [object()]
    state._inspect_panel.visible = True

    state.handle_event(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (40, 40)}))

    assert state._route_selected_stops == []
    assert state._inspect_panel.visible is False
    assert state._hover_tile is None


def test_mousemotion_updates_hover_tile_and_drag_path(monkeypatch):
    state, window, _game_state, _game = _make_play_state(monkeypatch, mode=GameMode.ROAD_BUILD)
    state._drag_start = (1, 1)
    state._is_dragging = True
    window.next_tile = (3, 2)

    state.handle_event(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (80, 80)}))

    assert state._hover_tile == (3, 2)
    assert state._drag_tiles == [(1, 1), (2, 1), (3, 1), (3, 2)]


def test_mousebuttondown_ignores_hovered_ui_and_minimap_click(monkeypatch):
    state, window, _game_state, _game = _make_play_state(monkeypatch, mode=GameMode.SELECT)
    window._ui_manager.hovering = True
    window.next_tile = (2, 2)
    inspected: list[tuple[int, int]] = []
    monkeypatch.setattr(state, "_inspect_click", lambda tile_pos, screen_pos: inspected.append(tile_pos))

    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (50, 50)})
    )
    window._ui_manager.hovering = False
    window.minimap_clicked = True
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (50, 50)})
    )

    assert inspected == []
    assert state._hover_tile is None


def test_mousebuttondown_routes_actions_by_mode(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch, mode=GameMode.TERRAFORM)
    window.next_tile = (2, 2)
    game_state.terraform_raise = lambda x, y: "success"

    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (60, 60)})
    )

    assert window.feedback_messages[-1] == ("Terraformed!", 1.0)

    window.set_mode(GameMode.SELECT)
    inspected: list[tuple[int, int]] = []
    monkeypatch.setattr(state, "_inspect_click", lambda tile_pos, screen_pos: inspected.append(tile_pos))
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (60, 60)})
    )
    assert inspected == [(2, 2)]

    window.set_mode(GameMode.DEMOLISH)
    demolished: list[tuple[int, int]] = []
    monkeypatch.setattr(state, "_demolish_mode", lambda tile_pos: demolished.append(tile_pos))
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (60, 60)})
    )
    assert demolished == [(2, 2)]

    window.set_mode(GameMode.STOP_PLACE)
    game_state.place_stop = lambda x, y: ActionStopResult.NO_ROAD
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (60, 60)})
    )
    assert window.feedback_messages[-1] == ("Not on road", 2.0)

    window.set_mode(GameMode.ROUTE_BUILD)
    route_clicks: list[tuple[int, int]] = []
    monkeypatch.setattr(state, "_route_build_click", lambda tile_pos: route_clicks.append(tile_pos))
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (60, 60)})
    )
    assert route_clicks == [(2, 2)]

    window.set_mode(GameMode.ROAD_BUILD)
    state._hover_tile = (2, 2)
    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (60, 60)})
    )
    assert state._drag_start == (2, 2)
    assert state._drag_tiles == [(2, 2)]
    assert state._is_dragging is True


def test_mousebuttonup_finishes_drag_build_and_clears_drag_state(monkeypatch):
    state, window, _game_state, _game = _make_play_state(monkeypatch, mode=GameMode.ROAD_BUILD)
    state._is_dragging = True
    state._drag_start = (1, 1)
    state._drag_tiles = [(1, 1), (2, 1)]
    placed: list[bool] = []
    monkeypatch.setattr(state, "_place_drag_roads", lambda: placed.append(True))

    state.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONUP, {"button": 1, "pos": (60, 60)})
    )

    assert placed == [True]
    assert state._is_dragging is False
    assert state._drag_start is None
    assert state._drag_tiles == []


def test_update_rebuilds_panels_spawns_floating_text_and_changes_to_game_over(monkeypatch):
    state, window, game_state, game = _make_play_state(monkeypatch)
    route = _make_route_for_drawing()
    game_state._routes.append(route)
    state._floating_texts = [DummyFloatingText("old", 0, 0)]
    state._floating_texts[0].alive = False
    state._fleet_panel.visible = True
    state._fleet_dirty = True
    state._route_panel.visible = True
    state._finances_panel.visible = True
    state._finances_dirty = True
    state._inspect_panel.visible = True
    state._selected_tile = "selected"

    tick_calls: list[float] = []
    monkeypatch.setattr(game_state, "tick", lambda dt: tick_calls.append(dt))
    monkeypatch.setattr(game_state, "consume_recent_deliveries", lambda: [(12, 3.0, 4.0)])
    monkeypatch.setattr(game_state, "check_low_funds_warning", lambda: "WARNING: Low funds!")
    game_state._is_over = True

    class FakeGameOverState:
        def __init__(self, new_game) -> None:
            self.game = new_game

    monkeypatch.setattr("src.states.game_over_state.GameOverState", FakeGameOverState)

    state.update(0.5)

    assert tick_calls == [0.5]
    assert window.handle_input_calls == 1
    assert window.update_calls == [0.5]
    assert len(state._floating_texts) == 1
    assert isinstance(state._floating_texts[0], DummyFloatingText)
    assert state._fleet_panel.rebuild_calls == [([], [route])]
    assert state._route_panel.rebuild_calls == [(game_state,)]
    assert state._finances_panel.rebuild_calls == [(game_state,)]
    assert window.feedback_messages[-1] == ("WARNING: Low funds!", 3.0)
    assert isinstance(game.state_changes[-1], FakeGameOverState)
    assert state._inspect_panel.update_calls == ["selected"]


def test_update_resets_hidden_panel_snapshots(monkeypatch):
    state, _window, game_state, _game = _make_play_state(monkeypatch)
    state._route_panel_snapshot = ("stale",)
    state._finances_snapshot = ("stale",)
    monkeypatch.setattr(game_state, "tick", lambda dt: None)
    monkeypatch.setattr(game_state, "consume_recent_deliveries", lambda: [])
    monkeypatch.setattr(game_state, "check_low_funds_warning", lambda: None)

    state.update(0.1)

    assert state._route_panel_snapshot is None
    assert state._finances_snapshot is None


def test_render_draws_overlays_and_tooltip_in_road_build_mode(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch, mode=GameMode.ROAD_BUILD)
    route = _make_route_for_drawing()
    game_state._routes.append(route)
    state._floating_texts = [DummyFloatingText("+$10", 1.0, 1.0)]
    state._is_dragging = True
    state._drag_tiles = [(1, 1), (2, 1)]
    state._hover_tile = (3, 3)
    window._hover_tile = (3, 3)
    screen = pygame.Surface((800, 600))
    monkeypatch.setattr(play_state_module.pygame.mouse, "get_pos", lambda: (50, 60))

    state.render(screen)

    assert window.render_world_calls == 1
    assert window.render_minimap_overlay_calls == 1
    assert window.render_ui_calls == 1
    assert state._hover_tooltip.render_calls[-1][1:] == ((50, 60), (3, 3))
    assert True in state._build_preview_cache


def test_render_draws_mode_specific_highlights(monkeypatch):
    state, window, game_state, game = _make_play_state(monkeypatch, mode=GameMode.TERRAFORM)
    screen = pygame.Surface((800, 600))
    state._hover_tile = (2, 2)
    window._hover_tile = (2, 2)
    game._terrain = SimpleNamespace(
        can_build=lambda tile: True,
        can_terraform_raise=lambda tile: True,
        can_terraform_lower=lambda tile: True,
    )
    monkeypatch.setattr(play_state_module.pygame.mouse, "get_pos", lambda: (10, 10))

    state.render(screen)
    window.set_mode(GameMode.STOP_PLACE)
    game_state._can_place_stop = lambda x, y: (True, ActionStopResult.SUCCESS)
    state.render(screen)
    window.set_mode(GameMode.DEMOLISH)
    tile = game_state.game_map.get_tile(2, 2)
    assert tile is not None
    tile.has_road = True
    state.render(screen)
    window.set_mode(GameMode.ROUTE_BUILD)
    state._route_selected_stops = [_make_stop(1, 1), _make_stop(2, 1)]
    state.render(screen)

    assert window.render_world_calls == 4
    assert window.render_ui_calls == 4


def test_update_drag_path_and_secondary_click_release(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    state._drag_start = (1, 1)
    state._hover_tile = (3, 2)
    state._update_drag_path()

    assert state._drag_tiles == [(1, 1), (2, 1), (3, 1), (3, 2)]

    window.next_tile = (2, 2)
    game_state.terraform_lower = lambda x, y: "Blocked"
    state._handle_secondary_click_release((20, 20), GameMode.TERRAFORM)
    called: list[bool] = []
    monkeypatch.setattr(state, "_route_build_confirm", lambda: called.append(True))
    state._handle_secondary_click_release((20, 20), GameMode.ROUTE_BUILD)

    assert window.feedback_messages[-1] == ("Blocked", 2.0)
    assert called == [True]


def test_place_drag_roads_reports_success_or_failure(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    state._drag_tiles = [(1, 1), (2, 1), (3, 1)]
    game_state.game_map.get_tile(2, 1).has_road = True
    results = {
        (1, 1): PlaceRoadResult.SUCCESS,
        (3, 1): PlaceRoadResult.INSUFFICIENT_FUNDS,
    }
    game_state.place_road = lambda x, y: results[(x, y)]

    state._place_drag_roads()

    assert window.feedback_messages[-1] == ("Built 1 road(s)", 2.0)

    state._drag_tiles = [(4, 1)]
    game_state.place_road = lambda x, y: PlaceRoadResult.TERRAIN_TOO_STEEP
    state._place_drag_roads()
    assert window.feedback_messages[-1] == ("terrain_too_steep", 2.0)


def test_draw_build_preview_uses_validation_and_caches_surface(monkeypatch):
    state, window, game_state, game = _make_play_state(monkeypatch, mode=GameMode.STOP_PLACE)
    screen = pygame.Surface((100, 100))
    game_state._can_place_stop = lambda x, y: (True, ActionStopResult.SUCCESS)

    state._draw_build_preview(screen, 1, 1, 0, 0, 16)
    first = state._get_build_preview_surface(16, True)
    second = state._get_build_preview_surface(16, True)

    assert first is second
    assert True in state._build_preview_cache


def test_route_build_click_requires_stop_and_toggles_selected_stops(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    stop = _make_stop(1, 1)
    game_state.game_map.get_tile(1, 1).set_content(stop)

    state._route_build_click((0, 0))
    state._route_build_click((1, 1))
    state._route_build_click((1, 1))

    assert window.feedback_messages[0] == ("Click on a stop", 2.0)
    assert window.feedback_messages[1][0].startswith("Stop 1 selected")
    assert window.feedback_messages[2] == ("Stop removed from route", 2.0)


def test_route_build_confirm_handles_edit_and_create_outcomes(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    stops = [_make_stop(1, 1), _make_stop(2, 1)]
    state._route_selected_stops = [stops[0]]
    state._route_build_confirm()
    assert window.feedback_messages[-1] == ("Need at least 2 stops", 2.0)

    state._route_selected_stops = list(stops)
    route = SimpleNamespace(id=5)
    state._route_edit_target = route
    finished: list[bool] = []
    monkeypatch.setattr(state, "_finish_route_edit", lambda: finished.append(True))
    game_state.update_route = lambda route_obj, stop_list: (True, "updated")
    state._route_build_confirm()
    assert finished == [True]
    assert window.feedback_messages[-1] == ("Route #5 updated!", 2.0)

    state._route_edit_target = route
    game_state.update_route = lambda route_obj, stop_list: (False, "bad route")
    state._route_build_confirm()
    assert window.feedback_messages[-1] == ("bad route", 2.0)

    state._route_edit_target = None
    created_route = SimpleNamespace(id=6)
    game_state.create_route = lambda stop_list: (created_route, "Route created")
    state._route_build_confirm()
    assert window.feedback_messages[-1] == ("Route #6 created!", 2.0)
    assert state._fleet_dirty is True
    assert state._route_selected_stops == []

    state._route_selected_stops = [_make_stop(1, 1), _make_stop(2, 1)]
    game_state.create_route = lambda stop_list: (None, "No route")
    state._route_build_confirm()
    assert window.feedback_messages[-1] == ("No route", 2.0)


def test_handle_panel_buttons_dispatches_all_supported_actions(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    vehicle = object()
    route = object()
    called: list[tuple[str, object]] = []

    state._route_panel.handle_button_result = ("modify", route)
    monkeypatch.setattr(state, "_begin_route_edit", lambda route_obj: called.append(("modify", route_obj)))
    assert state._handle_panel_buttons("route-btn") is True

    state._route_panel.handle_button_result = ("delete", route)
    monkeypatch.setattr(state, "_show_route_delete_confirmation", lambda route_obj: called.append(("delete", route_obj)))
    assert state._handle_panel_buttons("route-btn") is True

    state._route_panel.handle_button_result = None
    state._vehicle_shop.handle_button_result = (BusType.SMALL, "Bus")
    monkeypatch.setattr(state, "_buy_vehicle", lambda vtype, category: called.append((category, vtype)))
    assert state._handle_panel_buttons("shop-btn") is True

    state._vehicle_shop.handle_button_result = None
    state._fleet_panel.picker_button_result = ("assign", vehicle, route)
    game_state.assign_vehicle_to_route = lambda vehicle_obj, route_obj: (True, "Vehicle assigned")
    assert state._handle_panel_buttons("picker-btn") is True
    assert window.feedback_messages[-1] == ("Vehicle assigned", 2.0)

    state._fleet_panel.picker_button_result = ("unassign", vehicle, route)
    game_state.unassign_vehicle = lambda vehicle_obj: (False, "Cannot unassign")
    assert state._handle_panel_buttons("picker-btn") is True
    assert window.feedback_messages[-1] == ("Cannot unassign", 2.0)

    state._fleet_panel.picker_button_result = None
    state._fleet_panel.handle_button_result = ("assign", vehicle)
    assert state._handle_panel_buttons("fleet-btn") is True
    assert state._fleet_panel.open_route_picker_calls == [vehicle]

    state._fleet_panel.handle_button_result = ("stop", vehicle)
    game_state.stop_vehicle = lambda vehicle_obj: (True, "Vehicle stopped")
    assert state._handle_panel_buttons("fleet-btn") is True
    assert window.feedback_messages[-1] == ("Vehicle stopped", 2.0)

    state._fleet_panel.handle_button_result = ("resume", vehicle)
    game_state.resume_vehicle = lambda vehicle_obj: (True, "Vehicle resumed")
    assert state._handle_panel_buttons("fleet-btn") is True

    state._fleet_panel.handle_button_result = ("sell", vehicle)
    game_state.sell_vehicle = lambda vehicle_obj: (True, "Vehicle sold")
    assert state._handle_panel_buttons("fleet-btn") is True

    state._fleet_panel.handle_button_result = ("other", vehicle)
    assert state._handle_panel_buttons("fleet-btn") is True

    state._fleet_panel.handle_button_result = None
    assert state._handle_panel_buttons("nothing") is False


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
@pytest.mark.parametrize(
    ("category", "vehicle_type", "expected_type_name"),
    [
        ("Bus", BusType.SMALL, "Bus"),
        ("Truck", HeavyGoodsType.RICE_SMALL, "HeavyGoods"),
    ],
)
def test_buy_vehicle_creates_expected_vehicle_and_marks_fleet_dirty(
    _mock_load,
    monkeypatch,
    category: str,
    vehicle_type,
    expected_type_name: str,
):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    captured: list[str] = []
    game_state.purchase_vehicle = lambda vehicle: (captured.append(type(vehicle).__name__), (True, "Purchased"))[1]

    state._buy_vehicle(vehicle_type, category)

    assert captured == [expected_type_name]
    assert window.feedback_messages[-1] == ("Purchased", 2.0)
    assert state._fleet_dirty is True


def test_route_panel_state_edit_flow_and_delete_confirmation_helpers(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    route = SimpleNamespace(id=8, stops=[SimpleNamespace(x=1, y=1), SimpleNamespace(x=2, y=1)])
    game_state._routes.append(route)
    game_state.get_route_vehicle_count = lambda route_obj: 3

    assert state._route_panel_state() == ((8, 2, 3),)

    state._route_delete_dialog = object()
    state._begin_route_edit(route)
    assert state._route_edit_target is None

    state._route_delete_dialog = None
    state._begin_route_edit(route)
    assert state._route_edit_target is route
    assert state._route_selected_stops == list(route.stops)
    assert window.mode_changes[-1] == GameMode.ROUTE_BUILD
    assert window.feedback_messages[-1][0].startswith("Editing Route #8")

    state._finish_route_edit()
    assert state._route_edit_target is None
    assert state._route_selected_stops == []
    assert window.mode_changes[-1] == GameMode.NORMAL

    state._route_edit_target = route
    state._route_edit_previous_mode = GameMode.SELECT
    state._cancel_route_edit()
    assert window.feedback_messages[-1] == ("Route #8 edit cancelled", 2.0)

    state._route_edit_target = route
    state._show_route_delete_confirmation(route)
    assert window.feedback_messages[-1] == ("Finish the current route edit first", 2.0)

    state._route_edit_target = None
    state._show_route_delete_confirmation(route)
    assert isinstance(state._route_delete_dialog, DummyDialog)
    state._pending_route_delete = route
    deleted: list[object] = []
    game_state.delete_route = lambda route_obj: deleted.append(route_obj)
    state._confirm_route_delete()
    assert deleted == [route]
    assert window.feedback_messages[-1] == ("Route #8 deleted", 2.0)

    state._show_route_delete_confirmation(route)
    dialog = state._route_delete_dialog
    state._dismiss_route_delete_confirmation()
    assert dialog.killed is True
    assert state._route_delete_dialog is None
    assert state._pending_route_delete is None
    assert state._route_dialog_rect() == pygame.Rect(190, 190, 420, 220)


def test_inspect_click_shows_vehicle_stop_city_facility_or_tile(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    vehicle = SimpleNamespace(_current_position=(1.1, 1.0))
    game_state._owned_vehicles.append(vehicle)
    state._inspect_click((1, 1), (10, 10))
    assert state._inspect_panel.show_calls[-1] == ("vehicle", vehicle)

    stop = _make_stop(2, 2)
    game_state.game_map.get_tile(2, 2).set_content(stop)
    state._inspect_click((2, 2), (10, 10))
    assert state._inspect_panel.show_calls[-1] == ("stop", stop)

    city = CityData(x=3, y=3, rows=1, cols=1, name="Town", population=100)
    game_state.game_map._cities.append(city)
    state._inspect_click((3, 3), (10, 10))
    assert state._inspect_panel.show_calls[-1] == ("city", city)

    facility = FacilityData(x=4, y=4, rows=1, cols=1, name="Farm", facility_type="farm")
    game_state.game_map._facilities.append(facility)
    state._inspect_click((4, 4), (10, 10))
    assert state._inspect_panel.show_calls[-1] == ("facility", facility)

    state._inspect_click((5, 5), (10, 10))
    assert state._inspect_panel.show_calls[-1][0] == "tile"


def test_demolish_mode_handles_stop_and_road_paths(monkeypatch):
    state, window, game_state, _game = _make_play_state(monkeypatch)
    stop_tile = game_state.game_map.get_tile(1, 1)
    road_tile = game_state.game_map.get_tile(2, 2)
    blocked_road_tile = game_state.game_map.get_tile(3, 3)
    assert stop_tile is not None and road_tile is not None and blocked_road_tile is not None
    stop_tile.set_content(_make_stop(1, 1))
    road_tile.has_road = True
    blocked_road_tile.has_road = True

    game_state.can_demolish_stop = lambda x, y: (False, ActionStopResult.CANT_REMOVE_IN_ROUTE)
    state._demolish_mode((1, 1))
    assert window.feedback_messages[-1] == ("Cant remove stop in route", 2.0)

    game_state.can_demolish_stop = lambda x, y: (True, ActionStopResult.SUCCESS)
    game_state.demolish_stop = lambda x, y: ActionStopResult.SUCCESS
    state._demolish_mode((1, 1))
    assert window.feedback_messages[-1] == ("Success", 2.0)

    game_state.demolish_road = lambda x, y: "success"
    state._demolish_mode((2, 2))
    assert window.feedback_messages[-1] == ("Road demolished", 1.0)

    game_state.demolish_road = lambda x, y: "Road used by active route"
    state._demolish_mode((3, 3))
    assert window.feedback_messages[-1] == ("Road used by active route", 2.0)
