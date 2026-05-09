"""Route management panel."""

from __future__ import annotations

import pygame
import pygame_gui


class RoutePanel:
    """Panel showing managed routes with modify/delete controls."""

    PANEL_WIDTH = 430
    PANEL_HEIGHT = 360
    ROW_HEIGHT = 42
    PADDING = 8

    def __init__(self, manager: pygame_gui.UIManager, screen_size: tuple[int, int]) -> None:
        """Store the UI manager and screen size; panel starts hidden."""
        self._manager = manager
        self._visible = False
        self._panel = None
        self._route_rows: list[dict] = []
        self._elements: list = []
        self._screen_size = screen_size

    @property
    def visible(self) -> bool:
        """True when the route panel is currently shown."""
        return self._visible

    def toggle(self) -> None:
        """Show if hidden; hide if visible."""
        if self._visible:
            self.hide()
        else:
            self.show()

    def show(self) -> None:
        """Mark panel as visible (call rebuild to populate it)."""
        self._visible = True

    def hide(self) -> None:
        """Hide and destroy all panel widgets and row data."""
        self._visible = False
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._route_rows.clear()
        self._elements.clear()

    def on_resize(self, width: int, height: int, game_state=None) -> None:
        """Update cached screen size and rebuild the panel if visible."""
        self._screen_size = (width, height)
        if self._visible and game_state is not None:
            self.rebuild(game_state)

    def rebuild(self, game_state) -> None:
        """Rebuild the panel with the current route list."""
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._route_rows.clear()
        self._elements.clear()

        if not self._visible:
            return

        routes = list(game_state.routes)
        row_count = max(1, len(routes))
        needed_height = max(
            self.PANEL_HEIGHT,
            40 + row_count * (self.ROW_HEIGHT + self.PADDING),
        )
        sw, sh = self._screen_size
        panel_h = min(needed_height, sh - 120)
        x = sw - self.PANEL_WIDTH - 10
        y = 60

        self._panel = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(x, y, self.PANEL_WIDTH, panel_h),
            manager=self._manager,
        )

        title = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(0, 4, self.PANEL_WIDTH, 28),
            text=f"Routes ({len(routes)})",
            manager=self._manager,
            container=self._panel,
        )
        self._elements.append(title)

        if not routes:
            empty = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    self.PADDING,
                    44,
                    self.PANEL_WIDTH - self.PADDING * 2,
                    24,
                ),
                text="No routes built yet",
                manager=self._manager,
                container=self._panel,
            )
            self._elements.append(empty)
            return

        y_offset = 36
        for route in routes:
            row = self._build_route_row(game_state, route, y_offset)
            self._route_rows.append(row)
            y_offset += self.ROW_HEIGHT + self.PADDING

    def _build_route_row(self, game_state, route, y_offset: int) -> dict:
        """Build the label, modify, and delete button widgets for one route row."""
        vehicle_count = game_state.get_route_vehicle_count(route)
        label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(self.PADDING, y_offset, 232, 24),
            text=f"Route #{route.id}  {len(route.stops)} stops  {vehicle_count} vehicles",
            manager=self._manager,
            container=self._panel,
        )
        self._elements.append(label)

        btn_w = 80
        btn_gap = 6
        delete_x = self.PANEL_WIDTH - self.PADDING - btn_w
        modify_x = delete_x - btn_gap - btn_w

        modify_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(modify_x, y_offset, btn_w, 24),
            text="Modify",
            manager=self._manager,
            container=self._panel,
        )
        delete_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(delete_x, y_offset, btn_w, 24),
            text="Delete",
            manager=self._manager,
            container=self._panel,
        )

        return {
            "route": route,
            "modify_btn": modify_btn,
            "delete_btn": delete_btn,
        }

    def handle_button(self, ui_element) -> tuple[str, object] | None:
        """Return ('modify'|'delete', route) if ui_element belongs to this panel, else None."""
        for row in self._route_rows:
            route = row["route"]
            if row.get("modify_btn") == ui_element:
                return "modify", route
            if row.get("delete_btn") == ui_element:
                return "delete", route
        return None
