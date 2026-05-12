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
        """Initialise with UI manager and screen size; panel starts hidden."""
        self._manager = manager
        self._visible = False
        self._panel = None
        self._buttons: dict[str, tuple[pygame_gui.elements.UIButton, object, str]] = {}
        self._screen_size = screen_size

    @property
    def visible(self) -> bool:
        """True when the shop panel is currently shown."""
        return self._visible

    def toggle(self) -> None:
        """Show if hidden; hide if visible."""
        if self._visible:
            self.hide()
        else:
            self.show()

    def show(self) -> None:
        """Show and build the panel if not already visible."""
        if self._visible:
            return
        self._visible = True
        self._build()

    def hide(self) -> None:
        """Hide and destroy the panel and button registry."""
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
        """Create the shop panel and populate it with a button per vehicle type."""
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
        """Add a purchase button for one vehicle type at y_offset."""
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
    TITLE_HEIGHT = 32
    PICKER_WIDTH = 360
    PICKER_ROW_HEIGHT = 30
    PICKER_MAX_ROWS = 8

    def __init__(self, manager: pygame_gui.UIManager, screen_size: tuple[int, int]) -> None:
        """Initialise with UI manager and screen size; panel and picker start hidden."""
        self._manager = manager
        self._visible = False
        self._panel = None
        self._scroll_container = None
        self._vehicle_rows: list[dict] = []
        self._screen_size = screen_size
        self._picker_panel = None
        self._picker_vehicle = None
        self._picker_rows: list[dict] = []
        self._picker_cancel_btn = None
        self._picker_unassign_btn = None
        self._routes_snapshot: list = []

    @property
    def visible(self) -> bool:
        """True when the fleet panel is currently shown."""
        return self._visible

    def toggle(self) -> None:
        """Show if hidden; hide if visible."""
        if self._visible:
            self.hide()
        else:
            self.show()

    def show(self) -> None:
        """Mark the fleet panel as visible (call rebuild to populate it)."""
        self._visible = True

    def hide(self) -> None:
        """Hide and destroy all panel widgets including any open route picker."""
        self._visible = False
        self._close_route_picker()
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._scroll_container = None
        self._vehicle_rows.clear()

    def on_resize(self, width: int, height: int, vehicles=None, routes=None) -> None:
        """Update cached screen size and re-anchor the panel if visible."""
        self._screen_size = (width, height)
        if self._visible and vehicles is not None:
            self.rebuild(vehicles, routes)

    def rebuild(self, vehicles, routes=None) -> None:
        """Rebuild the panel with the current vehicle list."""
        self._close_route_picker()
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._scroll_container = None
        self._vehicle_rows.clear()

        if not self._visible:
            return

        routes = list(routes or [])
        self._routes_snapshot = routes
        sw, sh = self._screen_size
        panel_h = min(
            max(self.PANEL_HEIGHT, self.TITLE_HEIGHT + 40 + len(vehicles) * (self.ROW_HEIGHT + self.PADDING)),
            sh - 120,
        )
        x = sw - self.PANEL_WIDTH - 10
        y = 60

        self._panel = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(x, y, self.PANEL_WIDTH, panel_h),
            manager=self._manager,
        )

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(0, 4, self.PANEL_WIDTH, 28),
            text=f"Fleet ({len(vehicles)} vehicles)",
            manager=self._manager,
            container=self._panel,
        )

        scroll_rect = pygame.Rect(
            self.PADDING,
            self.TITLE_HEIGHT,
            self.PANEL_WIDTH - self.PADDING * 2,
            panel_h - self.TITLE_HEIGHT - self.PADDING * 2,
        )
        content_height = max(
            scroll_rect.height,
            len(vehicles) * (self.ROW_HEIGHT + self.PADDING),
        )
        self._scroll_container = pygame_gui.elements.UIScrollingContainer(
            relative_rect=scroll_rect,
            manager=self._manager,
            container=self._panel,
        )
        self._scroll_container.set_scrollable_area_dimensions(
            (scroll_rect.width - 20, content_height)
        )

        y_offset = 0
        for vehicle in vehicles:
            row = self._build_vehicle_row(vehicle, routes, y_offset)
            self._vehicle_rows.append(row)
            y_offset += self.ROW_HEIGHT + self.PADDING

    @classmethod
    def _describe_stop(cls, stop) -> str:
        """Return a short human-readable label for a stop (neighbour name or coordinates)."""
        target = stop.get_neighbour_object() if hasattr(stop, "get_neighbour_object") else None
        name = getattr(target, "name", None)
        if name:
            return str(name)
        return f"({stop.x},{stop.y})"

    @classmethod
    def _describe_route(cls, route, *, max_length: int = 48) -> str:
        """Return a short route description ('Route #N: stop -> stop -> …')."""
        stop_names = [cls._describe_stop(stop) for stop in getattr(route, "stops", [])]
        stop_summary = " -> ".join(stop_names)
        if len(stop_summary) > max_length:
            stop_summary = f"{stop_summary[:max_length - 3]}..."
        if stop_summary:
            return f"Route #{route.id}: {stop_summary}"
        return f"Route #{route.id}"

    def _build_vehicle_row(self, vehicle, routes, y_offset: int) -> dict:
        """Build labels and action buttons for one vehicle in the scrollable fleet list."""
        display_name = vehicle._name.replace("_", " ").title()
        state_str = vehicle._state.name.replace("_", " ").title()
        route_str = (
            self._describe_route(vehicle._route)
            if vehicle._route is not None
            else "Assigned route: none"
        )
        container = self._scroll_container
        row_width = self.PANEL_WIDTH - self.PADDING * 2 - 20
        btn_w = 70
        btn_gap = 6
        sell_x = row_width - btn_w
        action_x = sell_x - btn_gap - btn_w
        assign_x = action_x - btn_gap - btn_w
        info_width = assign_x - self.PADDING

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(0, y_offset, info_width, 20),
            text=f"{display_name}  [{state_str}]",
            manager=self._manager,
            container=container,
        )
        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(0, y_offset + 24, info_width, 20),
            text=route_str,
            manager=self._manager,
            container=container,
        )

        row = {"vehicle": vehicle}

        if vehicle._state == VehicleState.NORMAL:
            btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(action_x, y_offset, btn_w, 24),
                text="Stop",
                manager=self._manager,
                container=container,
            )
            row["stop_btn"] = btn
        elif vehicle._state == VehicleState.IN_GARAGE and vehicle._route is not None:
            btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(action_x, y_offset, btn_w, 24),
                text="Resume",
                manager=self._manager,
                container=container,
            )
            row["resume_btn"] = btn

        sell_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(sell_x, y_offset, btn_w, 24),
            text="Sell",
            manager=self._manager,
            container=container,
        )
        row["sell_btn"] = sell_btn

        if vehicle._state == VehicleState.IN_GARAGE:
            assign_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(assign_x, y_offset + 26, btn_w * 2 + btn_gap, 24),
                text="Assign Route…",
                manager=self._manager,
                container=container,
            )
            row["assign_btn"] = assign_btn

        return row

    def handle_button(self, ui_element) -> tuple[str, object] | None:
        """Check if a button press belongs to this panel.

        Returns (action, vehicle) or None.
        Action is one of: 'stop', 'resume', 'sell', 'assign'.
        """
        for row in self._vehicle_rows:
            vehicle = row["vehicle"]
            if row.get("stop_btn") == ui_element:
                return "stop", vehicle
            if row.get("resume_btn") == ui_element:
                return "resume", vehicle
            if row.get("sell_btn") == ui_element:
                return "sell", vehicle
            if row.get("assign_btn") == ui_element:
                return "assign", vehicle
        return None

    # ── Route picker ─────────────────────────────────────────────

    def open_route_picker(self, vehicle) -> None:
        """Open a modal picker listing routes the vehicle can be assigned to."""
        self._close_route_picker()
        if not self._visible:
            return

        cargo_type = getattr(vehicle, "_cargo_type", None)
        routes = list(self._routes_snapshot)

        visible_rows = min(
            max(1, len(routes) + (1 if vehicle._route is not None else 0)),
            self.PICKER_MAX_ROWS,
        )
        body_height = visible_rows * (self.PICKER_ROW_HEIGHT + self.PADDING) + self.PADDING
        picker_h = 40 + body_height + 36
        sw, sh = self._screen_size
        x = sw // 2 - self.PICKER_WIDTH // 2
        y = sh // 2 - picker_h // 2

        self._picker_panel = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(x, y, self.PICKER_WIDTH, picker_h),
            manager=self._manager,
        )
        self._picker_vehicle = vehicle

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(0, 4, self.PICKER_WIDTH, 28),
            text=f"Assign route to {vehicle._name.replace('_', ' ').title()}",
            manager=self._manager,
            container=self._picker_panel,
        )

        scroll_rect = pygame.Rect(
            self.PADDING,
            36,
            self.PICKER_WIDTH - self.PADDING * 2,
            body_height,
        )
        total_rows = len(routes) + (1 if vehicle._route is not None else 0)
        content_height = max(
            scroll_rect.height,
            total_rows * (self.PICKER_ROW_HEIGHT + self.PADDING),
        )
        scroll = pygame_gui.elements.UIScrollingContainer(
            relative_rect=scroll_rect,
            manager=self._manager,
            container=self._picker_panel,
        )
        scroll.set_scrollable_area_dimensions(
            (scroll_rect.width - 20, content_height)
        )

        row_y = 0
        self._picker_rows = []
        row_w = scroll_rect.width - 20

        if vehicle._route is not None:
            unassign_btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(0, row_y, row_w, self.PICKER_ROW_HEIGHT),
                text="Unassign (set idle)",
                manager=self._manager,
                container=scroll,
            )
            self._picker_unassign_btn = unassign_btn
            row_y += self.PICKER_ROW_HEIGHT + self.PADDING

        for route in routes:
            compatible = cargo_type is None or route.is_cargo_compatible(cargo_type)
            suffix = "" if compatible else "  (no matching cargo)"
            btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(0, row_y, row_w, self.PICKER_ROW_HEIGHT),
                text=f"{self._describe_route(route, max_length=38)}{suffix}",
                manager=self._manager,
                container=scroll,
            )
            if not compatible:
                btn.disable()
            self._picker_rows.append({"route": route, "button": btn})
            row_y += self.PICKER_ROW_HEIGHT + self.PADDING

        cancel_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(
                self.PICKER_WIDTH - self.PADDING - 90,
                picker_h - 32,
                90,
                24,
            ),
            text="Cancel",
            manager=self._manager,
            container=self._picker_panel,
        )
        self._picker_cancel_btn = cancel_btn

    def _close_route_picker(self) -> None:
        """Destroy the route-picker panel and reset all picker references."""
        if self._picker_panel is not None:
            self._picker_panel.kill()
        self._picker_panel = None
        self._picker_vehicle = None
        self._picker_rows = []
        self._picker_cancel_btn = None
        self._picker_unassign_btn = None

    @property
    def route_picker_open(self) -> bool:
        """True while the route-assignment picker modal is open."""
        return self._picker_panel is not None

    def handle_picker_button(self, ui_element) -> tuple[str, object, object] | None:
        """Return (action, vehicle, route) for picker button presses."""
        if self._picker_panel is None or self._picker_vehicle is None:
            return None
        vehicle = self._picker_vehicle

        if ui_element == self._picker_cancel_btn:
            self._close_route_picker()
            return "cancel", vehicle, None

        if ui_element == self._picker_unassign_btn:
            self._close_route_picker()
            return "unassign", vehicle, None

        for row in self._picker_rows:
            if row["button"] == ui_element:
                route = row["route"]
                self._close_route_picker()
                return "assign", vehicle, route

        return None
