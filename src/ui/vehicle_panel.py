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
    """Panel showing owned vehicles with stop/resume/sell controls."""

    PANEL_WIDTH = 380
    PANEL_HEIGHT = 420
    ROW_HEIGHT = 44
    PADDING = 8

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

    def on_resize(self, width: int, height: int, vehicles=None) -> None:
        """Update cached screen size and re-anchor the panel if visible."""
        self._screen_size = (width, height)
        if self._visible and vehicles is not None:
            self.rebuild(vehicles)

    def rebuild(self, vehicles) -> None:
        """Rebuild the panel with the current vehicle list."""
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._vehicle_rows.clear()

        if not self._visible:
            return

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
            row = self._build_vehicle_row(vehicle, y_offset)
            self._vehicle_rows.append(row)
            y_offset += self.ROW_HEIGHT + self.PADDING

    def _build_vehicle_row(self, vehicle, y_offset: int) -> dict:
        display_name = vehicle._name.replace("_", " ").title()
        state_str = vehicle._state.name.replace("_", " ").title()
        route_str = f"Route #{vehicle._route.id}" if vehicle._route else "No route"
        label_text = f"{display_name}  [{state_str}]  {route_str}"

        pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(self.PADDING, y_offset, self.PANEL_WIDTH - 200, 20),
            text=label_text,
            manager=self._manager,
            container=self._panel,
        )

        btn_w = 55
        btn_x = self.PANEL_WIDTH - 3 * (btn_w + 4) - self.PADDING
        row = {"vehicle": vehicle}

        if vehicle._state == VehicleState.NORMAL:
            btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(btn_x, y_offset, btn_w, 24),
                text="Stop",
                manager=self._manager,
                container=self._panel,
            )
            row["stop_btn"] = btn
        elif vehicle._state == VehicleState.IN_GARAGE and vehicle._route is not None:
            btn = pygame_gui.elements.UIButton(
                relative_rect=pygame.Rect(btn_x, y_offset, btn_w, 24),
                text="Resume",
                manager=self._manager,
                container=self._panel,
            )
            row["resume_btn"] = btn

        sell_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(btn_x + btn_w + 4, y_offset, btn_w, 24),
            text="Sell",
            manager=self._manager,
            container=self._panel,
        )
        row["sell_btn"] = sell_btn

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
