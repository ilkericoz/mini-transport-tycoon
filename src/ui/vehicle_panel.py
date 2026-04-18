"""Vehicle purchase and fleet management panels."""

from __future__ import annotations

import pygame
import pygame_gui

from src.core.bus_type import BusType
from src.core.heavy_goods_type import HeavyGoodsType
from src.core.vehicle_state import VehicleState


class VehicleShopPanel:
    """Panel for purchasing vehicles."""

    PANEL_WIDTH = 320
    PANEL_HEIGHT = 400
    BUTTON_HEIGHT = 36
    PADDING = 8

    def __init__(self, manager: pygame_gui.UIManager, screen_size: tuple[int, int]) -> None:
        self._manager = manager
        self._visible = False
        self._panel = None
        self._buttons: dict[str, tuple[pygame_gui.elements.UIButton, object, str]] = {}
        self._screen_size = screen_size

    @property
    def visible(self) -> bool:
        return self._visible

    def toggle(self) -> None:
        if self._visible:
            self.hide()
        else:
            self.show()

    def show(self) -> None:
        if self._visible:
            return
        self._visible = True
        self._build()

    def hide(self) -> None:
        if not self._visible:
            return
        self._visible = False
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._buttons.clear()

    def on_resize(self, width: int, height: int) -> None:
        """Update cached screen size and rebuild the panel if visible."""
        self._screen_size = (width, height)
        if self._visible:
            if self._panel:
                self._panel.kill()
                self._panel = None
            self._buttons.clear()
            self._build()

    def _build(self) -> None:
        sw, sh = self._screen_size
        x = sw // 2 - self.PANEL_WIDTH // 2
        y = sh // 2 - self.PANEL_HEIGHT // 2
        self._panel = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(x, y, self.PANEL_WIDTH, self.PANEL_HEIGHT),
            manager=self._manager,
        )

        # Title
        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(0, 4, self.PANEL_WIDTH, 28),
            text="Vehicle Shop",
            manager=self._manager,
            container=self._panel,
        )

        y_offset = 36
        self._buttons.clear()

        # Bus types
        for bt in BusType:
            self._add_vehicle_row(bt, "Bus", y_offset)
            y_offset += self.BUTTON_HEIGHT + self.PADDING

        # HeavyGoods types
        for ht in HeavyGoodsType:
            self._add_vehicle_row(ht, "HeavyGoods", y_offset)
            y_offset += self.BUTTON_HEIGHT + self.PADDING

    def _add_vehicle_row(self, vtype, category: str, y_offset: int) -> None:
        name = vtype.name.replace("_", " ").title()
        text = f"{name}  ${vtype.price}  spd:{vtype.speed}  cap:{vtype.capacity}"
        btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(
                self.PADDING, y_offset,
                self.PANEL_WIDTH - self.PADDING * 2, self.BUTTON_HEIGHT,
            ),
            text=text,
            manager=self._manager,
            container=self._panel,
        )
        key = f"{category}_{vtype.name}"
        self._buttons[key] = (btn, vtype, category)

    def handle_button(self, ui_element) -> tuple[object, str] | None:
        """Check if a button press belongs to this panel. Returns (vtype, category) or None."""
        for key, (btn, vtype, category) in self._buttons.items():
            if ui_element == btn:
                return vtype, category
        return None


class FleetPanel:
    """Panel showing owned vehicles with route assignment controls."""

    PANEL_WIDTH = 560
    PANEL_HEIGHT = 420
    ROW_HEIGHT = 58
    PADDING = 8
    ROUTE_CONTROL_WIDTH = 240
    UNASSIGN_OPTION_ID = "__unassign__"
    NO_ROUTES_OPTION_ID = "__no_routes__"

    def __init__(self, manager: pygame_gui.UIManager, screen_size: tuple[int, int]) -> None:
        self._manager = manager
        self._visible = False
        self._panel = None
        self._vehicle_rows: list[dict] = []
        self._screen_size = screen_size

    @property
    def visible(self) -> bool:
        return self._visible

    def toggle(self) -> None:
        if self._visible:
            self.hide()
        else:
            self.show()

    def show(self) -> None:
        self._visible = True

    def hide(self) -> None:
        self._visible = False
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._vehicle_rows.clear()

    def on_resize(self, width: int, height: int, vehicles=None, routes=None) -> None:
        """Update cached screen size and re-anchor the panel if visible."""
        self._screen_size = (width, height)
        if self._visible and vehicles is not None:
            self.rebuild(vehicles, routes)

    def rebuild(self, vehicles, routes=None) -> None:
        """Rebuild the panel with the current vehicle list."""
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._vehicle_rows.clear()

        if not self._visible:
            return

        routes = list(routes or [])
        sw, sh = self._screen_size
        needed_height = max(self.PANEL_HEIGHT, 40 + len(vehicles) * (self.ROW_HEIGHT + self.PADDING))
        x = sw - self.PANEL_WIDTH - 10
        y = 60

        self._panel = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(x, y, self.PANEL_WIDTH, min(needed_height, sh - 120)),
            manager=self._manager,
        )

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(0, 4, self.PANEL_WIDTH, 28),
            text=f"Fleet ({len(vehicles)} vehicles)",
            manager=self._manager,
            container=self._panel,
        )

        y_offset = 36
        for vehicle in vehicles:
            row = self._build_vehicle_row(vehicle, routes, y_offset)
            self._vehicle_rows.append(row)
            y_offset += self.ROW_HEIGHT + self.PADDING

    @classmethod
    def _describe_stop(cls, stop) -> str:
        target = stop.get_neighbour_object() if hasattr(stop, "get_neighbour_object") else None
        name = getattr(target, "name", None)
        if name:
            return str(name)
        return f"({stop.x},{stop.y})"

    @classmethod
    def _describe_route(cls, route, *, max_length: int = 48) -> str:
        stop_names = [cls._describe_stop(stop) for stop in getattr(route, "stops", [])]
        stop_summary = " -> ".join(stop_names)
        if len(stop_summary) > max_length:
            stop_summary = f"{stop_summary[:max_length - 3]}..."
        if stop_summary:
            return f"Route #{route.id}: {stop_summary}"
        return f"Route #{route.id}"

    def _build_vehicle_row(self, vehicle, routes, y_offset: int) -> dict:
        display_name = vehicle._name.replace("_", " ").title()
        state_str = vehicle._state.name.replace("_", " ").title()
        route_str = (
            self._describe_route(vehicle._route)
            if vehicle._route is not None
            else "Assigned route: none"
        )
        info_width = self.PANEL_WIDTH - self.PADDING * 3 - self.ROUTE_CONTROL_WIDTH
        controls_x = self.PADDING * 2 + info_width

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(self.PADDING, y_offset, info_width, 20),
            text=f"{display_name}  [{state_str}]",
            manager=self._manager,
            container=self._panel,
        )
        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(self.PADDING, y_offset + 24, info_width, 20),
            text=route_str,
            manager=self._manager,
            container=self._panel,
        )

        btn_w = 70
        btn_gap = 6
        sell_x = self.PANEL_WIDTH - self.PADDING - btn_w
        action_x = sell_x - btn_gap - btn_w
        row = {"vehicle": vehicle}

        if vehicle._state == VehicleState.NORMAL:
            btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(action_x, y_offset, btn_w, 24),
                text="Stop",
                manager=self._manager,
                container=self._panel,
            )
            row["stop_btn"] = btn
        elif vehicle._state == VehicleState.IN_GARAGE and vehicle._route is not None:
            btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(action_x, y_offset, btn_w, 24),
                text="Resume",
                manager=self._manager,
                container=self._panel,
            )
            row["resume_btn"] = btn

        sell_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(sell_x, y_offset, btn_w, 24),
            text="Sell",
            manager=self._manager,
            container=self._panel,
        )
        row["sell_btn"] = sell_btn

        if vehicle._state == VehicleState.IN_GARAGE:
            route_choices: dict[str, object | None] = {
                self.UNASSIGN_OPTION_ID: None,
            }
            options = [("Unassign", self.UNASSIGN_OPTION_ID)]
            for route in routes:
                option_id = f"route:{route.id}"
                route_choices[option_id] = route
                options.append((self._describe_route(route), option_id))

            if vehicle._route is not None:
                selected_option = next(
                    (
                        option
                        for option in options
                        if option[1] == f"route:{vehicle._route.id}"
                    ),
                    options[0],
                )
            else:
                selected_option = options[0]

            if len(options) == 1 and vehicle._route is None:
                options = [("No routes available", self.NO_ROUTES_OPTION_ID)]
                selected_option = options[0]
                route_choices = {self.NO_ROUTES_OPTION_ID: None}

            dropdown = pygame_gui.elements.UIDropDownMenu(
                options_list=options,
                starting_option=selected_option,
                relative_rect=pygame.Rect(
                    controls_x,
                    y_offset + 26,
                    self.ROUTE_CONTROL_WIDTH,
                    24,
                ),
                manager=self._manager,
                container=self._panel,
            )
            if selected_option[1] == self.NO_ROUTES_OPTION_ID:
                dropdown.disable()
            row["route_dropdown"] = dropdown
            row["route_choices"] = route_choices

        return row

    def handle_button(self, ui_element) -> tuple[str, object] | None:
        """Check if a button press belongs to this panel.

        Returns (action, vehicle) or None.
        Action is one of: 'stop', 'resume', 'sell'.
        """
        for row in self._vehicle_rows:
            vehicle = row["vehicle"]
            if row.get("stop_btn") == ui_element:
                return "stop", vehicle
            if row.get("resume_btn") == ui_element:
                return "resume", vehicle
            if row.get("sell_btn") == ui_element:
                return "sell", vehicle
        return None

    def handle_route_dropdown(self, ui_element, selected_option_id: str):
        """Return the selected route action for one of this panel's dropdowns."""
        if selected_option_id == self.NO_ROUTES_OPTION_ID:
            return None

        for row in self._vehicle_rows:
            if row.get("route_dropdown") != ui_element:
                continue
            if selected_option_id not in row.get("route_choices", {}):
                return None
            vehicle = row["vehicle"]
            route = row["route_choices"][selected_option_id]
            action = "unassign" if selected_option_id == self.UNASSIGN_OPTION_ID else "assign"
            return action, vehicle, route
        return None
