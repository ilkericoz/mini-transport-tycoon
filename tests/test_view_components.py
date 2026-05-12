"""Coverage-oriented tests for view/widget modules under `src.ui`."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pygame

from src.core.bus_type import BusType
from src.core.game_state import GameState
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.map import CityData, FacilityData, Map
from src.core.stop import Stop
from src.core.tile import Plain, Tile
from src.core.vehicle_state import VehicleState
from src.ui import finances_panel as finances_panel_module
from src.ui import hover_tooltip as hover_tooltip_module
from src.ui import inspect_panel as inspect_panel_module
from src.ui import route_panel as route_panel_module
from src.ui import vehicle_panel as vehicle_panel_module
from src.ui.camera import Camera
from src.ui.finances_panel import FinancesPanel
from src.ui.floating_text import FloatingText
from src.ui.hover_tooltip import HoverTooltip
from src.ui.inspect_panel import InspectPanel
from src.ui.minimap import Minimap
from src.ui.route_panel import RoutePanel
from src.ui.sprite_manager import SpriteManager
from src.ui.vehicle_panel import FleetPanel, VehicleShopPanel
from tests.helpers import make_mock_surface


class DummyPanelElement:
    def __init__(self, relative_rect, manager, container=None, **kwargs) -> None:
        self.relative_rect = pygame.Rect(relative_rect)
        self.manager = manager
        self.container = container
        self.kwargs = kwargs
        self.killed = False

    def kill(self) -> None:
        self.killed = True


class DummyLabelElement(DummyPanelElement):
    def __init__(self, relative_rect, text, manager, container=None, **kwargs) -> None:
        super().__init__(relative_rect, manager, container=container, **kwargs)
        self.text = text
        self.rect = pygame.Rect(relative_rect)

    def set_dimensions(self, size: tuple[int, int]) -> None:
        self.rect.size = size

    def set_relative_position(self, pos: tuple[int, int]) -> None:
        self.rect.topleft = pos


class DummyButtonElement(DummyLabelElement):
    def __init__(self, relative_rect, text, manager, container=None, object_id=None, **kwargs) -> None:
        super().__init__(relative_rect, text, manager, container=container, **kwargs)
        self.object_id = object_id
        self.selected = False
        self.is_enabled = True

    def select(self) -> None:
        self.selected = True

    def unselect(self) -> None:
        self.selected = False

    def disable(self) -> None:
        self.is_enabled = False

    def enable(self) -> None:
        self.is_enabled = True


class DummyScrollingContainer(DummyPanelElement):
    def __init__(self, relative_rect, manager, container=None, **kwargs) -> None:
        super().__init__(relative_rect, manager, container=container, **kwargs)
        self.scrollable_area_dimensions = None

    def set_scrollable_area_dimensions(self, dims) -> None:
        self.scrollable_area_dimensions = dims


def _patch_panel_ui(monkeypatch, module) -> None:
    monkeypatch.setattr(module.pygame_gui.elements, "UIPanel", DummyPanelElement)
    monkeypatch.setattr(module.pygame_gui.elements, "UILabel", DummyLabelElement)
    monkeypatch.setattr(module.pygame_gui.elements, "UIButton", DummyButtonElement)
    if hasattr(module.pygame_gui.elements, "UIScrollingContainer"):
        monkeypatch.setattr(
            module.pygame_gui.elements,
            "UIScrollingContainer",
            DummyScrollingContainer,
        )


def _make_map(width: int = 8, height: int = 8) -> Map:
    game_map = Map(width=width, height=height)
    game_map._tiles = []
    for y in range(height):
        row = []
        for x in range(width):
            tile = Tile(x, y, height=float((x + y) % 3))
            tile.set_content(Plain(x, y))
            row.append(tile)
        game_map._tiles.append(row)
    return game_map


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_stop(x: int, y: int, _mock_load=None) -> Stop:
    return Stop(x, y, 32, 32)


@patch("src.ui.sprite.pygame.image.load", return_value=make_mock_surface())
def _make_vehicle(_mock_load):
    from src.core.vehicle import Vehicle

    return Vehicle(
        speed=1.0,
        maintenance_cost=10,
        capacity=12,
        direction=0,
        gasoline_liters=20,
        gasoline_capacity=30,
        price=100,
        age=0,
        name="city_bus",
        sprite_size=(32, 32),
        current_position=(1.5, 2.5),
        maintenance_level=50,
        cargo_type=object,
    )


def _make_finance_state(**overrides):
    base = dict(
        player_capital=1_250,
        income_log={"ticket_sales": 300},
        total_income=300,
        vehicle_maintenance_interval=30.0,
        recurring_vehicle_maintenance=25,
        expense_log={"fuel_cost": 75},
        total_expenses=75,
        owned_vehicles=[object(), object()],
        routes=[object()],
        stops=[object(), object(), object()],
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_camera_clamps_speed_position_and_visible_range():
    camera = Camera(
        map_width_px=200,
        map_height_px=150,
        screen_width=80,
        screen_height=40,
    )

    assert camera.x == 0.0
    assert camera.y == 0.0
    assert camera.speed == Camera.DEFAULT_SPEED

    camera.speed = 0
    assert camera.speed == 1

    camera.move(-10, -5)
    assert camera.get_offset() == (0.0, 0.0)

    camera.move(500, 500)
    assert camera.x == 120.0
    assert camera.y == 160.0

    camera.update_screen_size(100, 60)
    assert camera.get_offset() == (100.0, 140.0)
    assert camera.get_visible_tile_range(32) == (2, 3, 8, 8)


def test_floating_text_render_updates_pixels_and_skips_when_expired():
    surface = pygame.Surface((128, 128), pygame.SRCALPHA)
    font = pygame.font.Font(None, 24)
    text = FloatingText("+$20", 1.0, 1.0)

    text.render(surface, font, cam_x=0, cam_y=0, tile_size=32)
    assert surface.get_bounding_rect().width > 0

    expired_surface = pygame.Surface((128, 128), pygame.SRCALPHA)
    text.update(FloatingText.DURATION + 0.1)
    text.render(expired_surface, font, cam_x=0, cam_y=0, tile_size=32)
    assert expired_surface.get_bounding_rect().width == 0


def test_sprite_manager_loads_existing_sheets_and_handles_missing_or_bad_frames(monkeypatch, tmp_path: Path):
    sprite_manager = SpriteManager()
    fake_surface = pygame.Surface((16, 16))

    class FakeSheet:
        def __init__(self, filepath: str, frame_width: int, frame_height: int) -> None:
            self.filepath = filepath
            self.frame_width = frame_width
            self.frame_height = frame_height

        def get(self, row: int, col: int):
            if row == 9:
                raise IndexError("bad frame")
            return fake_surface

    existing = tmp_path / "sheet.png"
    existing.write_bytes(b"data")

    monkeypatch.setattr("src.ui.sprite_manager.SpriteSheet", FakeSheet)
    sprite_manager.load_sheet("bus", str(existing), 16, 16)
    assert sprite_manager.get_sprite("bus", 0, 0) is fake_surface
    assert sprite_manager.get_sprite("bus", 9, 0) is None

    missing = tmp_path / "missing.png"
    sprite_manager.load_sheet("missing", str(missing), 16, 16)
    assert sprite_manager.get_sprite("missing", 0, 0) is None


def test_finances_panel_toggle_rebuild_resize_hide_and_line_variants(monkeypatch):
    _patch_panel_ui(monkeypatch, finances_panel_module)
    panel = FinancesPanel(manager=object(), screen_size=(800, 600))
    finance_state = _make_finance_state()

    assert panel.visible is False
    panel.toggle()
    assert panel.visible is True

    panel.rebuild(finance_state)
    assert panel._panel is not None
    assert len(panel._elements) == len(panel._build_lines(finance_state))

    rebuilt = []
    monkeypatch.setattr(panel, "rebuild", lambda game_state: rebuilt.append(game_state))
    panel.on_resize(640, 480, finance_state)
    assert rebuilt == [finance_state]

    panel.hide()
    assert panel.visible is False
    assert panel._elements == []

    empty_state = _make_finance_state(
        income_log={},
        total_income=0,
        expense_log={},
        total_expenses=150,
    )
    lines = FinancesPanel(manager=object(), screen_size=(800, 600))._build_lines(empty_state)
    assert ("  No income yet", "dim") in lines
    assert ("  No expenses yet", "dim") in lines
    assert ("Net: $-150", "net") in lines


def test_hover_tooltip_builds_stop_city_and_facility_lines_and_renders(monkeypatch):
    game_map = _make_map()
    city = CityData(x=2, y=2, rows=2, cols=2, name="Budapest", population=240)
    city._waiting_passengers = 7.0
    facility = FacilityData(x=5, y=5, rows=2, cols=2, name="Farm A", facility_type="farm")
    facility.storage["rice"] = 3.5
    game_map.cities.append(city)
    game_map.facilities.append(facility)

    stop = _make_stop(1, 1)
    stop.set_neighbour_object(SimpleNamespace(name="Depot"))
    stop.add_cargo("passenger", 4.0)
    game_map.get_tile(1, 1).set_content(stop)

    tooltip = HoverTooltip(
        game_map,
        game_state=SimpleNamespace(get_facility_output_waiting=lambda fac: 6.5),
    )

    stop_lines = tooltip._build_lines(1, 1)
    assert stop_lines[0] == ("Stop (1, 1)", True)
    assert ("Serves: Depot", False) in stop_lines

    city_lines = tooltip._build_lines(2, 2)
    assert city_lines[0] == ("City — Budapest", True)
    assert ("Waiting passengers: 7", False) in city_lines

    facility_lines = tooltip._build_lines(5, 5)
    assert facility_lines[0] == ("Farm — Farm A", True)
    assert ("Output:   6.5", False) in facility_lines

    assert tooltip._build_lines(99, 99) == []

    draw_calls = []
    monkeypatch.setattr(tooltip, "_draw_box", lambda screen, mouse_pos, lines: draw_calls.append((mouse_pos, lines)))
    screen = pygame.Surface((120, 90), pygame.SRCALPHA)
    tooltip.render(screen, (20, 20), (1, 1))
    tooltip.render(screen, (20, 20), None)
    assert len(draw_calls) == 1


def test_hover_tooltip_draw_box_and_facility_output_fallback_render_pixels():
    game_map = _make_map()
    tooltip = HoverTooltip(game_map)
    facility = FacilityData(x=0, y=0, rows=1, cols=1, name="Mill", facility_type="steel_mill")
    facility.storage["steel"] = 4.0
    assert tooltip._facility_output_waiting(facility) == 4.0

    screen = pygame.Surface((64, 48), pygame.SRCALPHA)
    tooltip._draw_box(screen, (60, 42), [("Header", True), ("Value", False)])
    assert screen.get_bounding_rect().width > 0


def test_inspect_panel_shows_all_entity_types_and_dispatches_updates(monkeypatch):
    _patch_panel_ui(monkeypatch, inspect_panel_module)
    state = SimpleNamespace(
        terrain=SimpleNamespace(get_height=lambda x, y: 3),
        get_facility_output_waiting=lambda facility: 2.5,
        is_road_used_in_route=lambda x, y: (True, SimpleNamespace(id=9)),
    )
    panel = InspectPanel(manager=object(), game_state=state)

    city = CityData(x=1, y=1, rows=2, cols=2, name="City", population=120)
    city._waiting_passengers = 4.0
    panel.show_city(city, (40, 40), (300, 200))
    assert panel.visible is True
    assert panel._elements[0].text == "City: City"

    facility = FacilityData(x=2, y=2, rows=1, cols=1, name="Mine A", facility_type="mine")
    facility.storage["iron_ore"] = 3.0
    panel.show_facility(facility, (40, 40), (300, 200))
    assert any("Facility: Mine" == label.text for label in panel._elements)

    stop = _make_stop(3, 3)
    stop.set_neighbour_object(SimpleNamespace(name="Station"))
    stop.add_cargo("rice", 2.0)
    panel.show_stop(stop, (40, 40), (300, 200))
    assert any(label.text == "Cargo waiting:" for label in panel._elements)

    vehicle = _make_vehicle()
    vehicle._state = VehicleState.NORMAL
    vehicle._route = SimpleNamespace(id=4)
    vehicle._cargo = SimpleNamespace(amount=5.0)
    panel.show_vehicle(vehicle, (40, 40), (300, 200))
    assert panel._elements[0].text == "Vehicle: City Bus"

    tile = Tile(4, 4, height=2.0)
    tile.has_road = True
    panel.show_tile(tile, (40, 40), (300, 200))
    assert any(label.text == "In Route: 9" for label in panel._elements)

    calls = []
    monkeypatch.setattr(panel, "show_city", lambda *args: calls.append("city"))
    monkeypatch.setattr(panel, "show_facility", lambda *args: calls.append("facility"))
    monkeypatch.setattr(panel, "show_vehicle", lambda *args: calls.append("vehicle"))
    monkeypatch.setattr(panel, "show_stop", lambda *args: calls.append("stop"))
    monkeypatch.setattr(panel, "show_tile", lambda *args: calls.append("tile"))
    panel._last_position = [(10, 10), (200, 120)]

    panel.update(city)
    panel.update(facility)
    panel.update(vehicle)
    panel.update(stop)
    panel.update(tile)

    assert calls == ["city", "facility", "vehicle", "stop", "tile"]
    panel.hide()
    assert panel.visible is False


def test_inspect_panel_facility_output_waiting_falls_back_without_game_state(monkeypatch):
    _patch_panel_ui(monkeypatch, inspect_panel_module)
    panel = InspectPanel(manager=object(), game_state=None)
    facility = FacilityData(x=0, y=0, rows=1, cols=1, name="Farm", facility_type="farm")
    facility.storage["rice"] = 4.0

    assert panel._facility_output_waiting(facility) == 4.0


def test_minimap_layout_render_contains_point_and_click_handling(monkeypatch):
    game_map = _make_map(6, 5)
    game_map.get_tile(1, 1).has_road = True
    city = CityData(x=0, y=0, rows=1, cols=1, name="City", population=50)
    facility = FacilityData(x=3, y=2, rows=2, cols=2, name="Farm", facility_type="farm")
    game_map.cities.append(city)
    game_map.facilities.append(facility)

    camera = SimpleNamespace(
        offset=(16.0, 24.0),
        moves=[],
        get_offset=lambda: camera.offset,
        move=lambda dx, dy: camera.moves.append((dx, dy)),
    )
    minimap = Minimap(game_map, camera, bottom_padding=20)
    minimap.set_bottom_padding(-10)
    assert minimap._bottom_padding == 0

    screen = pygame.Surface((220, 180), pygame.SRCALPHA)
    minimap.render(screen)
    assert screen.get_bounding_rect().width > 0

    frame_rect, map_rect = minimap._get_layout(screen.get_size())
    assert minimap.contains_point(frame_rect.centerx, frame_rect.centery, screen.get_size()) is True
    assert minimap.contains_point(0, 0, screen.get_size()) is False

    base = minimap._build_minimap_surface((game_map.width, game_map.height))
    assert base.get_at((1, 1))[:3] == Minimap.ROAD_COLOR
    assert base.get_at((3, 2))[:3] == Minimap.FACILITY_COLOR

    monkeypatch.setattr("src.ui.minimap.pygame.display.get_surface", lambda: None)
    assert minimap.handle_click(frame_rect.centerx, frame_rect.centery) is False

    display = pygame.Surface(screen.get_size())
    monkeypatch.setattr("src.ui.minimap.pygame.display.get_surface", lambda: display)
    assert minimap.handle_click(0, 0) is False
    assert minimap.handle_click(frame_rect.centerx, frame_rect.centery) is True
    assert camera.moves

    camera.offset = (10_000.0, 10_000.0)
    viewport = minimap._get_viewport_rect(map_rect, screen.get_size())
    assert map_rect.contains(viewport)


def test_route_panel_toggles_rebuilds_empty_state_and_handles_unknown_buttons(monkeypatch):
    _patch_panel_ui(monkeypatch, route_panel_module)
    panel = RoutePanel(manager=object(), screen_size=(800, 600))

    assert panel.visible is False
    panel.toggle()
    assert panel.visible is True

    game_state = SimpleNamespace(routes=[], get_route_vehicle_count=lambda route: 0)
    panel.rebuild(game_state)
    assert panel._panel is not None
    assert panel._route_rows == []
    assert any(element.text == "No routes built yet" for element in panel._elements)
    assert panel.handle_button(object()) is None

    rebuilt = []
    monkeypatch.setattr(panel, "rebuild", lambda state: rebuilt.append(state))
    panel.on_resize(900, 700, game_state)
    assert rebuilt == [game_state]

    panel.hide()
    assert panel.visible is False


def test_vehicle_shop_and_fleet_panels_cover_visibility_rows_and_picker_actions(monkeypatch):
    _patch_panel_ui(monkeypatch, vehicle_panel_module)

    shop = VehicleShopPanel(manager=object(), screen_size=(800, 600))
    assert shop.visible is False
    shop.show()
    assert shop.visible is True
    assert len(shop._buttons) == len(BusType) + len(HeavyGoodsType)
    first_button, first_type, first_category = next(iter(shop._buttons.values()))
    assert shop.handle_button(first_button) == (first_type, first_category)
    shop.on_resize(900, 700)
    assert shop._panel is not None
    shop.hide()
    assert shop.visible is False
    assert shop.handle_button(object()) is None

    route = SimpleNamespace(
        id=5,
        stops=[
            SimpleNamespace(x=0, y=0, get_neighbour_object=lambda: SimpleNamespace(name="Very Long Name A")),
            SimpleNamespace(x=1, y=1, get_neighbour_object=lambda: SimpleNamespace(name="Very Long Name B")),
        ],
        is_cargo_compatible=lambda cargo_type: cargo_type is str,
    )
    idle_vehicle = SimpleNamespace(
        _name="city_bus",
        _state=VehicleState.IN_GARAGE,
        _route=route,
        _cargo_type=str,
    )
    normal_vehicle = SimpleNamespace(
        _name="city_bus",
        _state=VehicleState.NORMAL,
        _route=route,
        _cargo_type=str,
    )

    fleet = FleetPanel(manager=object(), screen_size=(800, 600))
    fleet.open_route_picker(idle_vehicle)
    assert fleet.route_picker_open is False

    fleet.show()
    fleet.rebuild([idle_vehicle, normal_vehicle], [route])
    assert fleet.visible is True
    assert len(fleet._vehicle_rows) == 2
    assert FleetPanel._describe_stop(route.stops[0]) == "Very Long Name A"
    assert FleetPanel._describe_route(route, max_length=18).startswith("Route #5:")

    idle_row, normal_row = fleet._vehicle_rows
    assert fleet.handle_button(idle_row["resume_btn"]) == ("resume", idle_vehicle)
    assert fleet.handle_button(idle_row["assign_btn"]) == ("assign", idle_vehicle)
    assert fleet.handle_button(normal_row["stop_btn"]) == ("stop", normal_vehicle)
    assert fleet.handle_button(normal_row["sell_btn"]) == ("sell", normal_vehicle)
    assert fleet.handle_button(object()) is None

    fleet.open_route_picker(idle_vehicle)
    assert fleet.route_picker_open is True
    assert fleet._picker_unassign_btn is not None
    route_button = fleet._picker_rows[0]["button"]
    assert route_button.is_enabled is True
    assert fleet.handle_picker_button(object()) is None
    assert fleet.handle_picker_button(route_button) == ("assign", idle_vehicle, route)

    fleet.open_route_picker(idle_vehicle)
    assert fleet.handle_picker_button(fleet._picker_unassign_btn) == ("unassign", idle_vehicle, None)

    fleet.open_route_picker(idle_vehicle)
    assert fleet.handle_picker_button(fleet._picker_cancel_btn) == ("cancel", idle_vehicle, None)
    assert fleet.route_picker_open is False

    incompatible_route = SimpleNamespace(
        id=6,
        stops=[],
        is_cargo_compatible=lambda cargo_type: False,
    )
    fleet.rebuild([idle_vehicle], [incompatible_route])
    fleet.open_route_picker(idle_vehicle)
    assert fleet._picker_rows[0]["button"].is_enabled is False

    rebuilt = []
    monkeypatch.setattr(fleet, "rebuild", lambda vehicles, routes=None: rebuilt.append((vehicles, routes)))
    fleet.on_resize(1024, 768, [idle_vehicle], [route])
    assert rebuilt == [([idle_vehicle], [route])]

    fleet.hide()
    assert fleet.visible is False
    assert fleet._vehicle_rows == []
