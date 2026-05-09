"""Lightweight hover tooltip for facilities, cities, and stops.

Renders a small info box near the cursor whenever the mouse is over a
tile that belongs to a known entity. Active in every GameMode so the
player can identify producers / consumers at a glance without clicking.
"""

from __future__ import annotations

import pygame

from src.core.game_state import GameState
from src.core.map import Map, CityData, FacilityData
from src.core.stop import Stop


class HoverTooltip:
    """Lightweight tooltip that shows entity info near the cursor on hover."""

    BG_COLOR = (20, 20, 28, 220)
    BORDER_COLOR = (200, 200, 210, 255)
    TEXT_COLOR = (240, 240, 240)
    HEADER_COLOR = (255, 220, 120)
    PADDING = 6
    LINE_SPACING = 2

    def __init__(self, game_map: Map, game_state: GameState | None = None) -> None:
        """Initialise fonts; game_state is optional for out-of-play contexts."""
        self._map = game_map
        self._game_state = game_state
        self._font = pygame.font.SysFont("consolas", 13)
        self._header_font = pygame.font.SysFont("consolas", 14, bold=True)

    def render(
        self,
        screen: pygame.Surface,
        mouse_pos: tuple[int, int],
        hover_tile: tuple[int, int] | None,
    ) -> None:
        """Draw a tooltip near mouse_pos if hover_tile contains a known entity."""
        if hover_tile is None:
            return

        tx, ty = hover_tile
        lines = self._build_lines(tx, ty)
        if not lines:
            return

        self._draw_box(screen, mouse_pos, lines)

    def _build_lines(self, tx: int, ty: int) -> list[tuple[str, bool]]:
        """Return list of (text, is_header) for the entity at (tx, ty)."""
        tile = self._map.get_tile(tx, ty)
        if tile is None:
            return []

        if isinstance(tile.occupant, Stop):
            return self._stop_lines(tile.occupant)

        for city in self._map.cities:
            if city.contains_tile(tx, ty):
                return self._city_lines(city)

        for facility in self._map.facilities:
            if facility.contains_tile(tx, ty):
                return self._facility_lines(facility)

        return []

    def _facility_lines(self, facility: FacilityData) -> list[tuple[str, bool]]:
        """Build tooltip lines for a facility (type, produces, consumes, status, storage)."""
        ftype = facility.facility_type.replace("_", " ").title()
        lines: list[tuple[str, bool]] = [(f"{ftype} — {facility.name}", True)]

        produces = facility.produces()
        if produces:
            pretty = ", ".join(k.replace("_", " ").title() for k in produces)
            lines.append((f"Produces: {pretty}", False))

        consumes = facility.consumes()
        if consumes:
            pretty = ", ".join(k.replace("_", " ").title() for k in consumes)
            lines.append((f"Needs:    {pretty}", False))

        lines.append((
            f"Status:   {'Active' if facility.can_produce() else 'Idle'}",
            False,
        ))
        lines.append((f"Output:   {self._facility_output_waiting(facility):.1f}", False))

        if facility.storage:
            nonzero = [(k, v) for k, v in facility.storage.items() if v > 0.05]
            if nonzero:
                lines.append(("Storage:", False))
                for cargo, amount in nonzero:
                    lines.append(
                        (f"  {cargo.replace('_', ' ').title()}: {amount:.1f}", False)
                    )

        return lines

    def _facility_output_waiting(self, facility: FacilityData) -> float:
        """Return output cargo waiting, using game_state when available."""
        if self._game_state is not None:
            return self._game_state.get_facility_output_waiting(facility)
        return facility.output_stockpile()

    def _city_lines(self, city: CityData) -> list[tuple[str, bool]]:
        """Build tooltip lines for a city (name, population, demand, passengers)."""
        lines: list[tuple[str, bool]] = [(f"City — {city.name}", True)]
        lines.append((f"Population: {int(city.population)}", False))
        lines.append(("Demands: Passengers, food, finished goods", False))
        if city.waiting_passengers >= 0.05:
            lines.append(
                (f"Waiting passengers: {city.waiting_passengers:.0f}", False)
            )
        return lines

    def _stop_lines(self, stop: Stop) -> list[tuple[str, bool]]:
        """Build tooltip lines for a stop (position, served entity, cargo inventory)."""
        lines: list[tuple[str, bool]] = [(f"Stop ({stop.x}, {stop.y})", True)]
        target = stop.get_neighbour_object()
        if target is not None:
            name = getattr(target, "name", None) or type(target).__name__
            lines.append((f"Serves: {name}", False))
        if stop.inventory:
            nonzero = [(c, a) for c, a in stop.inventory.items() if a > 0.05]
            if nonzero:
                lines.append(("Cargo waiting:", False))
                for cargo, amount in nonzero:
                    lines.append(
                        (f"  {cargo.replace('_', ' ').title()}: {amount:.1f}", False)
                    )
            else:
                lines.append(("Cargo: none", False))
        else:
            lines.append(("Cargo: none", False))
        return lines

    def _draw_box(
        self,
        screen: pygame.Surface,
        mouse_pos: tuple[int, int],
        lines: list[tuple[str, bool]],
    ) -> None:
        """Render the tooltip box, clipped to the screen boundary."""
        rendered = [
            (
                (self._header_font if is_header else self._font).render(
                    text,
                    True,
                    self.HEADER_COLOR if is_header else self.TEXT_COLOR,
                ),
                is_header,
            )
            for text, is_header in lines
        ]
        width = max(s.get_width() for s, _ in rendered) + self.PADDING * 2
        height = (
            sum(s.get_height() for s, _ in rendered)
            + self.LINE_SPACING * (len(rendered) - 1)
            + self.PADDING * 2
        )

        mx, my = mouse_pos
        sw, sh = screen.get_size()
        x = mx + 18
        y = my + 18
        if x + width > sw:
            x = mx - width - 12
        if y + height > sh:
            y = sh - height - 8
        x = max(4, x)
        y = max(4, y)

        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        surf.fill(self.BG_COLOR)
        pygame.draw.rect(surf, self.BORDER_COLOR, surf.get_rect(), 1)

        cy = self.PADDING
        for text_surf, _ in rendered:
            surf.blit(text_surf, (self.PADDING, cy))
            cy += text_surf.get_height() + self.LINE_SPACING

        screen.blit(surf, (x, y))
