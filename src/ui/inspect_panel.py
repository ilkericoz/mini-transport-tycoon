"""Inspect panel — shows details about a clicked map entity."""

from __future__ import annotations

import pygame
import pygame_gui

from src.core.game_state import GameState


class InspectPanel:
    """Floating info panel displayed when clicking entities in SELECT mode."""

    PANEL_WIDTH = 280
    PADDING = 8
    LINE_HEIGHT = 22

    def __init__(
        self,
        manager: pygame_gui.UIManager,
        game_state: GameState | None = None,
    ) -> None:
        """Store manager and optional game_state reference; panel starts hidden."""
        self._manager = manager
        self._game_state = game_state
        self._panel = None
        self._elements: list = []
        self._last_position = []

    @property
    def visible(self) -> bool:
        """True while an inspect panel widget is displayed."""
        return self._panel is not None

    def hide(self) -> None:
        """Destroy the panel and all child label elements."""
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._elements.clear()

    def show_city(self, city, screen_pos: tuple[int, int], screen_size: tuple[int, int]) -> None:
        """Display a panel with city stats (population, demand, passengers, tiles)."""
        self._last_position = [screen_pos,screen_size]
        lines = [
            f"City: {city.name}",
            f"Height: {self._game_state.terrain.get_height(city.x,city.y):.0f}",
            f"Population: {int(city.population)}",
            f"Demand: {city.demand}",
            f"Waiting passengers: {city.waiting_passengers:.0f}",
            f"Tiles: {len(city.get_tiles())}",
        ]
        self._build(lines, screen_pos, screen_size)

    def show_facility(self, facility, screen_pos: tuple[int, int], screen_size: tuple[int, int]) -> None:
        """Display a panel with facility stats (type, status, output, storage)."""
        self._last_position = [screen_pos,screen_size]
        ftype = facility.facility_type.replace("_", " ").title()
        lines = [
            f"Facility: {ftype}",
            f"Height: {self._game_state.terrain.get_height(facility.x,facility.y):.0f}",
            f"Name: {facility.name}",
            f"Status: {'Active' if facility.can_produce() else 'Idle'}",
            f"Output waiting: {self._facility_output_waiting(facility):.1f}",
        ]

        # Production info
        prod = facility.produces()
        if prod:
            prod_str = ", ".join(f"{k.replace('_',' ').title()}" for k in prod)
            lines.append(f"Produces: {prod_str}")

        consumes = facility.consumes()
        if consumes:
            cons_str = ", ".join(f"{k.replace('_',' ').title()}" for k in consumes)
            lines.append(f"Consumes: {cons_str}")

        # Storage
        if facility.storage:
            for cargo, amount in facility.storage.items():
                lines.append(f"  {cargo.replace('_',' ').title()}: {amount:.1f}")
        else:
            lines.append("Storage: empty")

        self._build(lines, screen_pos, screen_size)

    def _facility_output_waiting(self, facility) -> float:
        """Return output cargo waiting, preferring game_state over direct facility access."""
        if self._game_state is not None:
            return self._game_state.get_facility_output_waiting(facility)
        return facility.output_stockpile()

    def show_stop(self, stop, screen_pos: tuple[int, int], screen_size: tuple[int, int]) -> None:
        """Display a panel with stop info (position, route membership, cargo)."""
        self._last_position = [screen_pos,screen_size]
        lines = [
            f"Stop at ({stop.x}, {stop.y})",
            f"Height: {self._game_state.terrain.get_height(stop.x,stop.y):.0f}",
            f"In route: {'Yes' if stop.is_part_of_route() else 'No'}",
        ]

        neighbour = stop.get_neighbour_object()
        if neighbour:
            name = getattr(neighbour, 'name', 'Unknown')
            lines.append(f"Serves: {name}")

        if stop.inventory:
            lines.append("Cargo waiting:")
            for cargo, amount in stop.inventory.items():
                lines.append(f"  {cargo.replace('_',' ').title()}: {amount:.1f}")
        else:
            lines.append("Cargo: none")

        self._build(lines, screen_pos, screen_size)

    def show_vehicle(self, vehicle, screen_pos: tuple[int, int], screen_size: tuple[int, int]) -> None:
        """Display a panel with vehicle stats (name, state, speed, cargo, route)."""
        self._last_position = [screen_pos,screen_size]
        display_name = vehicle._name.replace("_", " ").title()
        state_str = vehicle._state.name.replace("_", " ").title()
        lines = [
            f"Vehicle: {display_name}",
            f"Status: {state_str}",
            f"Speed: {vehicle._speed}",
            f"Capacity: {vehicle._capacity}",
            f"Fuel: {vehicle._gasoline_liters:.0f}/{vehicle._gasoline_capacity:.0f}",
        ]

        if vehicle._route:
            lines.append(f"Route: #{vehicle._route.id}")
        else:
            lines.append("Route: none")

        if vehicle._cargo:
            cargo_name = type(vehicle._cargo).__name__
            lines.append(f"Cargo: {cargo_name} ({vehicle._cargo.amount:.0f})")
        else:
            lines.append("Cargo: empty")

        pos = vehicle._current_position
        lines.append(f"Position: ({pos[0]:.1f}, {pos[1]:.1f})")

        self._build(lines, screen_pos, screen_size)

    def show_tile(self, tile, screen_pos: tuple[int, int], screen_size: tuple[int, int]) -> None:
        """Display a panel with raw tile info (coordinates, height, road status)."""
        self._last_position = [screen_pos,screen_size]
        lines = [
            f"Tile ({tile.x}, {tile.y})",
            f"Height: {tile.height:.0f}",
            f"Road: {'Yes' if tile.has_road else 'No'}",
        ]
        if tile.has_road and self._game_state.is_road_used_in_route(tile.x,tile.y):
            lines.append(f"In Route: {self._game_state.is_road_used_in_route(tile.x,tile.y)[1].id}")
        self._build(lines, screen_pos, screen_size)
    
    def update(self, entity):
        """Updates the information in the inspect panel."""
        from src.core.tile import Tile
        from src.core.stop import Stop
        from src.core.map import CityData, FacilityData
        from src.core.vehicle import Vehicle
        if isinstance(entity, CityData):
            self.show_city(entity, self._last_position[0], self._last_position[0])
        elif isinstance(entity, FacilityData):
            self.show_facility(entity, self._last_position[0], self._last_position[0])
        elif isinstance(entity, Vehicle):
            self.show_vehicle(entity, self._last_position[0], self._last_position[0])
        elif isinstance(entity, Stop):
            self.show_stop(entity, self._last_position[0], self._last_position[0])
        elif isinstance(entity, Tile):
            self.show_tile(entity, self._last_position[0], self._last_position[0])

    def _build(self, lines: list[str], screen_pos: tuple[int, int], screen_size: tuple[int, int]) -> None:
        """Create a panel near screen_pos containing the given text lines."""
        self.hide()

        panel_h = self.PADDING * 2 + len(lines) * self.LINE_HEIGHT + 4

        # Position near click but keep on screen
        px = min(screen_pos[0] + 16, screen_size[0] - self.PANEL_WIDTH - 8)
        py = min(screen_pos[1] - panel_h // 2, screen_size[1] - panel_h - 8)
        px = max(8, px)
        py = max(8, py)

        self._panel = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(px, py, self.PANEL_WIDTH, panel_h),
            manager=self._manager,
        )

        y = self.PADDING
        for i, line in enumerate(lines):
            lbl = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(self.PADDING, y, self.PANEL_WIDTH - self.PADDING * 2, self.LINE_HEIGHT),
                text=line,
                manager=self._manager,
                container=self._panel,
            )
            self._elements.append(lbl)
            y += self.LINE_HEIGHT
