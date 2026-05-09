"""Finances panel — income and expenses breakdown."""

from __future__ import annotations

import pygame
import pygame_gui


class FinancesPanel:
    """Panel showing income/expense breakdown and net profit."""

    PANEL_WIDTH = 340
    PANEL_HEIGHT = 400
    PADDING = 8
    LINE_HEIGHT = 24

    def __init__(self, manager: pygame_gui.UIManager, screen_size: tuple[int, int]) -> None:
        """Store the UI manager and screen size; panel is hidden by default."""
        self._manager = manager
        self._visible = False
        self._panel = None
        self._elements: list = []
        self._screen_size = screen_size

    @property
    def visible(self) -> bool:
        """True when the finances panel is currently shown."""
        return self._visible

    def toggle(self) -> None:
        """Show if hidden; hide if visible."""
        if self._visible:
            self.hide()
        else:
            self.show()

    def show(self) -> None:
        """Mark the panel as visible (call rebuild to draw it)."""
        self._visible = True

    def hide(self) -> None:
        """Hide and destroy all panel widgets."""
        self._visible = False
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._elements.clear()

    def on_resize(self, width: int, height: int, game_state=None) -> None:
        """Update cached screen size and re-center the panel if visible."""
        self._screen_size = (width, height)
        if self._visible and game_state is not None:
            self.rebuild(game_state)

    def rebuild(self, game_state) -> None:
        """Rebuild the panel with current financial data."""
        if self._panel:
            self._panel.kill()
            self._panel = None
        self._elements.clear()

        if not self._visible:
            return

        lines = self._build_lines(game_state)
        panel_h = min(
            self.PADDING * 2 + len(lines) * self.LINE_HEIGHT + 8,
            self._screen_size[1] - 120,
        )

        sw, sh = self._screen_size
        x = sw // 2 - self.PANEL_WIDTH // 2
        y = sh // 2 - panel_h // 2

        self._panel = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(x, y, self.PANEL_WIDTH, panel_h),
            manager=self._manager,
        )

        y_off = self.PADDING
        for text, color in lines:
            lbl = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(
                    self.PADDING, y_off,
                    self.PANEL_WIDTH - self.PADDING * 2, self.LINE_HEIGHT,
                ),
                text=text,
                manager=self._manager,
                container=self._panel,
            )
            self._elements.append(lbl)
            y_off += self.LINE_HEIGHT

    def _build_lines(self, game_state) -> list[tuple[str, str]]:
        """Build display lines: (text, color_hint)."""
        lines = []

        # Header
        lines.append(("--- FINANCES ---", "header"))
        lines.append((f"Balance: ${game_state.player_capital:,.0f}", "normal"))
        lines.append(("", "spacer"))

        # Income
        lines.append(("INCOME", "header"))
        if game_state.income_log:
            for cat, amount in sorted(game_state.income_log.items()):
                label = cat.replace("_", " ").title()
                lines.append((f"  {label}: ${amount:,.0f}", "income"))
        else:
            lines.append(("  No income yet", "dim"))
        lines.append((f"  Total: ${game_state.total_income:,.0f}", "income"))
        lines.append(("", "spacer"))

        # Expenses
        lines.append(("EXPENSES", "header"))
        lines.append((
            "  Recurring Maintenance "
            f"(every {game_state.vehicle_maintenance_interval:g}s): "
            f"${game_state.recurring_vehicle_maintenance:,.0f}",
            "expense",
        ))
        if game_state.expense_log:
            for cat, amount in sorted(game_state.expense_log.items()):
                label = cat.replace("_", " ").title()
                lines.append((f"  {label}: ${amount:,.0f}", "expense"))
        else:
            lines.append(("  No expenses yet", "dim"))
        lines.append((f"  Total: ${game_state.total_expenses:,.0f}", "expense"))
        lines.append(("", "spacer"))

        # Net
        net = game_state.total_income - game_state.total_expenses
        sign = "+" if net >= 0 else ""
        lines.append((f"Net: {sign}${net:,.0f}", "net"))

        # Stats
        lines.append(("", "spacer"))
        lines.append((f"Vehicles: {len(game_state.owned_vehicles)}", "normal"))
        lines.append((f"Routes: {len(game_state.routes)}", "normal"))
        lines.append((f"Stops: {len(game_state.stops)}", "normal"))

        return lines
