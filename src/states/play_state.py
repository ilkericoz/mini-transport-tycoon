import pygame
import pygame_gui
from src.core.place_road_result import PlaceRoadResult
from src.ui.map_renderer import MapRenderer
from src.ui.vehicle_panel import VehicleShopPanel, FleetPanel
from src.ui.route_panel import RoutePanel
from src.ui.inspect_panel import InspectPanel
from src.ui.finances_panel import FinancesPanel
from src.ui.floating_text import FloatingText
from src.ui.hover_tooltip import HoverTooltip
from src.states.state import State
from src.ui.game_mode import GameMode


class PlayState(State):
    """The main gameplay state: map display, building, routing, and vehicle management."""

    CAMERA_DRAG_BUTTONS = (2, 3)

    def __init__(self, game,screen_size:tuple[int,int]=(1024, 768)):
        """Set up all UI panels, overlay state, and register the resize callback."""
        super().__init__(game)
        self.screen_size=screen_size
        self._hover_tile:tuple[int, int] | None = None
        self._show_routes = True  # Toggle route overlay visibility
        self._floating_texts: list[FloatingText] = []

        # Drag-to-build state
        self._drag_start = None       # (tile_x, tile_y) where drag began
        self._drag_tiles = []         # list of (tile_x, tile_y) in the drag path
        self._is_dragging = False
        self._build_preview_cache: dict[bool, pygame.Surface] = {}

        # Secondary-button drag pans the camera without colliding with
        # left-button build and selection interactions.
        self._camera_drag_button: int | None = None
        self._camera_drag_origin: tuple[int, int] | None = None
        self._camera_drag_last_pos: tuple[int, int] | None = None
        self._camera_drag_moved = False

        self._ui_font = pygame.font.SysFont("consolas", 14)

        # Route building state
        self._route_selected_stops: list = []  # Stop objects selected for new route
        self._route_edit_target = None
        self._route_edit_previous_mode = None
        self._route_delete_dialog = None
        self._pending_route_delete = None
        self._route_panel_snapshot = None

        # Vehicle panels
        screen_w, screen_h = self.game._window._screen.get_size()
        ui_mgr = self.game._window._ui_manager
        self._vehicle_shop = VehicleShopPanel(ui_mgr, (screen_w, screen_h))
        self._fleet_panel = FleetPanel(ui_mgr, (screen_w, screen_h))
        self._fleet_dirty = True
        self._route_panel = RoutePanel(ui_mgr, (screen_w, screen_h))
        self._inspect_panel = InspectPanel(ui_mgr, self.game._game_state)
        self._finances_panel = FinancesPanel(ui_mgr, (screen_w, screen_h))
        self._finances_dirty = False
        self._finances_snapshot = None
        self._hover_tooltip = HoverTooltip(self.game._map, self.game._game_state)

        # Panel toggle buttons in the top-right — rebuilt on resize.
        self._ui_mgr = ui_mgr
        self._finances_btn = None
        self._routes_btn = None
        self._shop_btn = None
        self._fleet_btn = None
        self._build_top_right_buttons(screen_w, screen_h)
        self.game._window.add_resize_callback(self._on_window_resize)

        self._selected_tile = None

    def _build_top_right_buttons(self, screen_w: int, screen_h: int) -> None:
        """Create the Finances, Routes, Shop, and Fleet toggle buttons top-right."""
        btn_w, btn_h = 80, 30
        self._finances_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(screen_w - btn_w * 4 - 32, 8, btn_w, btn_h),
            text="Finances",
            manager=self._ui_mgr,
        )
        self._routes_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(screen_w - btn_w * 3 - 24, 8, btn_w, btn_h),
            text="Routes",
            manager=self._ui_mgr,
        )
        self._shop_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(screen_w - btn_w * 2 - 16, 8, btn_w, btn_h),
            text="Shop",
            manager=self._ui_mgr,
        )
        self._fleet_btn = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(screen_w - btn_w - 8, 8, btn_w, btn_h),
            text="Fleet",
            manager=self._ui_mgr,
        )

    def _on_window_resize(self, width: int, height: int) -> None:
        """Rebuild top-right buttons and resize panels after a window size change."""
        for btn in (self._finances_btn, self._routes_btn, self._shop_btn, self._fleet_btn):
            if btn is not None:
                btn.kill()
        self._build_top_right_buttons(width, height)
        # Modal panels rebuild themselves at the new center if currently
        # visible, otherwise they just update their cached screen size.
        self._vehicle_shop.on_resize(width, height)
        self._fleet_panel.on_resize(
            width,
            height,
            self.game._game_state.owned_vehicles,
            self.game._game_state.routes,
        )
        self._route_panel.on_resize(width, height, self.game._game_state)
        self._finances_panel.on_resize(width, height, self.game._game_state)
        self._route_panel_snapshot = None
        if self._finances_panel.visible:
            self._finances_snapshot = self._finances_panel_state()
        else:
            self._finances_snapshot = None

    def handle_event(self, event) -> None:
        """Dispatch incoming pygame events to the appropriate sub-handler."""
        if self._handle_dialog_event(event):
            return
        if event.type == pygame.KEYDOWN:
            if self._handle_keydown(event):
                return
        self.game._window.handle_event(event)
        if self._route_delete_dialog is not None:
            return
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if self._handle_toolbar_button_press(event):
                return
        if self._handle_mode_cleanup():
            return
        mode = self.game._window.mode
        if event.type == pygame.MOUSEMOTION:
            self._handle_mouse_motion(event, mode)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self._handle_mouse_button_down(event, mode)
        elif event.type == pygame.MOUSEBUTTONUP:
            self._handle_mouse_button_up(event, mode)

    def _handle_dialog_event(self, event) -> bool:
        """Handle route-delete confirmation dialog events; return True if consumed."""
        if (event.type == pygame_gui.UI_CONFIRMATION_DIALOG_CONFIRMED
                and event.ui_element == self._route_delete_dialog):
            self._confirm_route_delete()
            return True
        if (event.type == pygame_gui.UI_WINDOW_CLOSE
                and event.ui_element == self._route_delete_dialog):
            self._clear_route_delete_confirmation()
            return True
        return False

    def _handle_escape_key(self) -> bool:
        """Handle ESC: dismiss overlays in priority order, or open pause menu."""
        if self._fleet_panel.route_picker_open:
            self._fleet_panel._close_route_picker()
            return True
        if self._route_delete_dialog is not None:
            self._dismiss_route_delete_confirmation()
            return True
        if self._route_edit_target is not None:
            self._cancel_route_edit()
            return True
        if self._route_selected_stops:
            self._route_selected_stops.clear()
            self.game._window.show_feedback_label("Route cancelled")
            return True
        if self._inspect_panel.visible:
            self._inspect_panel.hide()
            return True
        from src.states.pause_state import PauseState
        self.game._game_state.pause()
        self.game.change_state(PauseState(self.game, self))
        return True

    def _handle_keydown(self, event) -> bool:
        """Handle keyboard shortcuts; return True if the event was consumed."""
        if event.key == pygame.K_ESCAPE:
            return self._handle_escape_key()
        if event.key == pygame.K_r:
            self._show_routes = not self._show_routes
            label = "Routes visible" if self._show_routes else "Routes hidden"
            self.game._window.show_feedback_label(label, 1.0)
            return True
        if event.key == pygame.K_RETURN:
            if self.game._window.mode == GameMode.ROUTE_BUILD and self._route_selected_stops:
                self._route_build_confirm()
                return True
        return False

    def _handle_toolbar_button_press(self, event) -> bool:
        """Handle toolbar toggle buttons (finances, routes, shop, fleet); return True if consumed."""
        if event.ui_element == self._finances_btn:
            self._finances_panel.toggle()
            self._finances_dirty = True
            self._finances_snapshot = None
            return True
        if event.ui_element == self._routes_btn:
            self._route_panel.toggle()
            self._route_panel_snapshot = None
            return True
        if event.ui_element == self._shop_btn:
            self._vehicle_shop.toggle()
            return True
        if event.ui_element == self._fleet_btn:
            self._fleet_panel.toggle()
            self._fleet_dirty = True
            return True
        return self._handle_panel_buttons(event.ui_element)

    def _handle_mode_cleanup(self) -> bool:
        """Cancel stale state when the active mode changes; return True if event loop should stop."""
        mode = self.game._window.mode
        if self._route_edit_target is not None and mode != GameMode.ROUTE_BUILD:
            self._cancel_route_edit()
            return True
        if self._route_edit_target is None and mode != GameMode.ROUTE_BUILD:
            self._route_selected_stops.clear()
        if mode != GameMode.SELECT and self._inspect_panel.visible:
            self._inspect_panel.hide()
        return False

    def _handle_mouse_motion(self, event, mode) -> None:
        """Update camera drag and hover tile on mouse movement."""
        if self._camera_drag_button is not None:
            self._update_camera_drag(event.pos)
        hover_modes = (
            GameMode.ROAD_BUILD, GameMode.TERRAFORM, GameMode.STOP_PLACE,
            GameMode.ROUTE_BUILD, GameMode.DEMOLISH, GameMode.SELECT,
        )
        if mode in hover_modes:
            self._hover_tile = self.game._window.screen_to_tile(event.pos)
            if self._is_dragging and self._drag_start:
                self._update_drag_path()
        else:
            self._hover_tile = None

    def _handle_terraform_click(self, button: int, tile_pos: tuple) -> None:
        """Raise or lower the clicked tile and show a feedback label."""
        tx, ty = tile_pos
        result = self.game._game_state.terraform_raise(tx, ty) if button == 1 else None
        if result and result != "success":
            self.game._window.show_feedback_label(result)
        elif result == "success":
            self.game._window.show_feedback_label("Terraformed!", 1.0)

    def _handle_mouse_button_down(self, event, mode) -> None:
        """Dispatch left/right click actions based on the current build mode."""
        if event.button in self.CAMERA_DRAG_BUTTONS:
            if self._can_start_camera_drag(event.pos):
                self._start_camera_drag(event.button, event.pos)
            return
        if self.game._window._ui_manager.get_hovering_any_element():
            return
        if event.button == 1 and self.game._window.handle_minimap_click(event.pos):
            self._hover_tile = None
            return
        tile_pos = self.game._window.screen_to_tile(event.pos)
        if mode == GameMode.TERRAFORM and tile_pos:
            self._handle_terraform_click(event.button, tile_pos)
            return
        if mode == GameMode.SELECT and tile_pos and event.button == 1:
            self._inspect_click(tile_pos, event.pos)
            return
        if mode == GameMode.DEMOLISH and tile_pos and event.button == 1:
            self._demolish_mode(tile_pos)
        if mode == GameMode.STOP_PLACE and tile_pos and event.button == 1:
            tx, ty = tile_pos
            result = self.game._game_state.place_stop(tx, ty)
            self.game._window.show_feedback_label(result.value.replace("_", " ").capitalize())
        if mode == GameMode.ROUTE_BUILD and tile_pos and event.button == 1:
            self._route_build_click(tile_pos)
            return
        if event.button == 1 and self._hover_tile and mode == GameMode.ROAD_BUILD:
            self._drag_start = self._hover_tile
            self._is_dragging = True
            self._drag_tiles = [self._hover_tile]

    def _handle_mouse_button_up(self, event, mode) -> None:
        """Finish camera drag or commit a road drag on mouse release."""
        if event.button == self._camera_drag_button:
            should_treat_as_click = (
                event.button == 3
                and self._camera_drag_origin == event.pos
                and not self._camera_drag_moved
            )
            self._stop_camera_drag()
            if should_treat_as_click:
                self._handle_secondary_click_release(event.pos, mode)
            return
        if event.button == 1 and self._is_dragging:
            if mode == GameMode.ROAD_BUILD:
                self._place_drag_roads()
            self._is_dragging = False
            self._drag_start = None
            self._drag_tiles = []

    def update(self, dt) -> None:
        """Tick simulation, update floating texts, rebuild panels, and check win/loss."""
        self.game._window.handle_input()
        self.game._game_state.tick(dt)
        self.game._window.update(dt)
        self._update_floating_texts(dt)
        self._update_panels()
        warning = self.game._game_state.check_low_funds_warning()
        if warning:
            self.game._window.show_feedback_label(warning, 3.0)
        if self.game._game_state.is_over:
            from src.states.game_over_state import GameOverState
            self.game.change_state(GameOverState(self.game))
        if self._inspect_panel.visible:
            self._inspect_panel.update(self._selected_tile)

    def _update_floating_texts(self, dt) -> None:
        """Spawn income floaters for new deliveries and prune expired ones."""
        for income, wx, wy in self.game._game_state.consume_recent_deliveries():
            self._floating_texts.append(FloatingText(f"+${income}", wx, wy))
            self._finances_dirty = True
        for ft in self._floating_texts:
            ft.update(dt)
        self._floating_texts = [ft for ft in self._floating_texts if ft.alive]

    def _update_panels(self) -> None:
        """Rebuild fleet, route, and finances panels when their data changes."""
        if self._fleet_panel.visible and self._fleet_dirty:
            self._fleet_panel.rebuild(
                self.game._game_state.owned_vehicles,
                self.game._game_state.routes,
            )
            self._fleet_dirty = False
        route_snapshot = self._route_panel_state()
        if self._route_panel.visible and route_snapshot != self._route_panel_snapshot:
            self._route_panel.rebuild(self.game._game_state)
            self._route_panel_snapshot = route_snapshot
        elif not self._route_panel.visible:
            self._route_panel_snapshot = None
        finances_snapshot = self._finances_panel_state()
        if self._finances_panel.visible and (
            self._finances_dirty or finances_snapshot != self._finances_snapshot
        ):
            self._finances_panel.rebuild(self.game._game_state)
            self._finances_dirty = False
            self._finances_snapshot = finances_snapshot
        elif not self._finances_panel.visible:
            self._finances_snapshot = None

    def _finances_panel_state(self) -> tuple:
        """Return a tuple snapshot of all financial figures used to detect panel changes."""
        game_state = self.game._game_state
        return (
            getattr(game_state, "player_capital", 0),
            getattr(game_state, "total_income", 0.0),
            getattr(game_state, "total_expenses", 0.0),
            tuple(sorted(getattr(game_state, "income_log", {}).items())),
            tuple(sorted(getattr(game_state, "expense_log", {}).items())),
            getattr(game_state, "recurring_vehicle_maintenance", 0.0),
            getattr(game_state, "vehicle_maintenance_interval", 0.0),
            len(getattr(game_state, "owned_vehicles", [])),
            len(getattr(game_state, "routes", [])),
            len(getattr(game_state, "stops", [])),
        )

    def render(self, screen) -> None:
        """Render the world, overlays, UI panels, and tooltip for one frame."""
        self.game._window.render_world()
        mode = self.game._window.mode
        if self._show_routes:
            self._render_route_paths(screen)
        self._render_floating_texts(screen)
        if mode == GameMode.ROUTE_BUILD and self._route_selected_stops:
            self._render_route_build_selection(screen)
        self.game._window.render_minimap_overlay()
        self._render_hover_highlight(screen, mode)
        if self._hover_tile:
            self._render_hover_cost_label(screen, mode)
        self.game._window.render_ui()
        self._hover_tooltip.render(screen, pygame.mouse.get_pos(), self.game._window._hover_tile)

    def _render_hover_highlight(self, screen, mode) -> None:
        """Draw a mode-specific highlight over the hovered tile."""
        if not self._hover_tile:
            return
        ts = MapRenderer.TILE_SIZE
        cam_x, cam_y = self.game._window._camera.get_offset()
        tile_x, tile_y = self._hover_tile
        sx = int(tile_x * ts - cam_x)
        sy = int(tile_y * ts - cam_y)
        if mode == GameMode.ROAD_BUILD:
            if self._is_dragging and self._drag_tiles:
                for tx, ty in self._drag_tiles:
                    self._draw_build_preview(screen, tx, ty, cam_x, cam_y, ts)
            else:
                self._draw_build_preview(screen, tile_x, tile_y, cam_x, cam_y, ts)
        elif mode == GameMode.STOP_PLACE:
            self._draw_build_preview(screen, tile_x, tile_y, cam_x, cam_y, ts)
        elif mode == GameMode.TERRAFORM:
            self._render_terraform_highlight(screen, tile_x, tile_y, sx, sy, ts)
        elif mode == GameMode.DEMOLISH:
            self._render_demolish_highlight(screen, tile_x, tile_y, sx, sy, ts)

    def _render_terraform_highlight(self, screen, tile_x, tile_y, sx, sy, ts) -> None:
        """Colour-code the hovered tile based on whether it can be raised or lowered."""
        tile = self.game._map.get_tile(tile_x, tile_y)
        if not tile:
            return
        can_raise = self.game._terrain.can_terraform_raise(tile)
        can_lower = self.game._terrain.can_terraform_lower(tile)
        if can_raise and can_lower:
            color = (255, 255, 0, 100)
        elif can_raise:
            color = (0, 255, 0, 100)
        elif can_lower:
            color = (0, 0, 180, 180)
        else:
            color = (255, 0, 0, 100)
        hover_surf = pygame.Surface((ts, ts), pygame.SRCALPHA)
        hover_surf.fill(color)
        screen.blit(hover_surf, (sx, sy))

    def _render_demolish_highlight(self, screen, tile_x, tile_y, sx, sy, ts) -> None:
        """Draw a red tint over a demolishable road or stop tile."""
        tile = self.game._map.get_tile(tile_x, tile_y)
        if tile and (tile.has_road or (tile.occupant and tile.occupant.name == "stop")):
            hover_surf = pygame.Surface((ts, ts), pygame.SRCALPHA)
            hover_surf.fill((255, 60, 60, 80))
            pygame.draw.rect(hover_surf, (255, 100, 100, 200), hover_surf.get_rect(), 2)
            screen.blit(hover_surf, (sx, sy))

    def _render_hover_cost_label(self, screen, mode) -> None:
        """Draw the build/terraform cost label above the hovered tile."""
        ts = MapRenderer.TILE_SIZE
        cam_x, cam_y = self.game._window._camera.get_offset()
        tx, ty = self._hover_tile
        sx = int(tx * ts - cam_x)
        sy = int(ty * ts - cam_y)
        text, color = self._get_hover_cost_text(mode)
        if not text:
            return
        label = self._ui_font.render(text, True, color)
        bg = pygame.Surface((label.get_width() + 6, label.get_height() + 4), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 160))
        screen.blit(bg, (sx, sy - label.get_height() - 6))
        screen.blit(label, (sx + 3, sy - label.get_height() - 4))

    def _get_hover_cost_text(self, mode) -> tuple[str | None, tuple]:
        """Return (label_text, colour) for the current mode's cost indicator, or (None, white)."""
        color = (255, 255, 255)
        gs = self.game._game_state
        if mode == GameMode.ROAD_BUILD:
            cost = gs.road_construction_cost
            if gs.player_capital < cost:
                color = (255, 80, 80)
            return f"${cost}", color
        if mode == GameMode.TERRAFORM:
            raise_cost, lower_cost = gs.terraform_raise_cost, gs.terraform_lower_cost
            if gs.player_capital < min(raise_cost, lower_cost):
                color = (255, 80, 80)
            return f"+ ${raise_cost} | - ${lower_cost}", color
        if mode == GameMode.STOP_PLACE:
            cost = gs.STOP_CONSTRUCTION_COST
            if gs.player_capital < cost:
                color = (255, 80, 80)
            return f"Stop ${cost}", color
        return None, color


    def _update_drag_path(self) -> None:
        """Build a straight line (horizontal or vertical) from drag start to hover tile."""
        if not self._drag_start or not self._hover_tile:
            return
        sx, sy = self._drag_start
        ex, ey = self._hover_tile
        dx = ex - sx
        dy = ey - sy

        tiles = []
        # L-shaped path: horizontal first, then vertical
        x_step = 1 if dx >= 0 else -1
        y_step = 1 if dy >= 0 else -1

        # Horizontal segment
        for x in range(sx, ex + x_step, x_step):
            tiles.append((x, sy))

        # Vertical segment (skip the corner tile, already added)
        for y in range(sy + y_step, ey + y_step, y_step):
            tiles.append((ex, y))

        self._drag_tiles = tiles

    def _can_start_camera_drag(self, pos: tuple[int, int]) -> bool:
        """Return True if pos is over an unoccupied area where drag-panning is allowed."""
        if self.game._window._ui_manager.get_hovering_any_element():
            return False

        mx, my = pos
        screen_size = self.game._window._screen.get_size()
        if self.game._window._minimap.contains_point(mx, my, screen_size):
            return False

        return not self._point_in_toolbar(pos)

    def _point_in_toolbar(self, pos: tuple[int, int]) -> bool:
        """Return True if pos is inside the bottom toolbar strip."""
        _, screen_h = self.game._window._screen.get_size()
        return pos[1] >= screen_h - self.game._window._bottom_panel_height

    def _start_camera_drag(self, button: int, pos: tuple[int, int]) -> None:
        """Record the mouse button and initial position to begin a camera drag."""
        self._camera_drag_button = button
        self._camera_drag_origin = pos
        self._camera_drag_last_pos = pos
        self._camera_drag_moved = False

    def _update_camera_drag(self, pos: tuple[int, int]) -> None:
        """Pan the camera by the delta from the last recorded drag position."""
        if self._camera_drag_last_pos is None:
            return

        last_x, last_y = self._camera_drag_last_pos
        dx = pos[0] - last_x
        dy = pos[1] - last_y
        self._camera_drag_last_pos = pos

        if dx == 0 and dy == 0:
            return

        self._camera_drag_moved = True
        self.game._window._camera.move(-dx, -dy)

    def _stop_camera_drag(self) -> None:
        """Clear all camera-drag state after the button is released."""
        self._camera_drag_button = None
        self._camera_drag_origin = None
        self._camera_drag_last_pos = None
        self._camera_drag_moved = False

    def _handle_secondary_click_release(
        self,
        pos: tuple[int, int],
        mode: GameMode,
    ) -> None:
        """Apply a context-sensitive action (lower, confirm route) on right-click release."""
        tile_pos = self.game._window.screen_to_tile(pos)
        if tile_pos is None:
            return

        if mode == GameMode.TERRAFORM:
            tx, ty = tile_pos
            result = self.game._game_state.terraform_lower(tx, ty)
            if result and result != "success":
                self.game._window.show_feedback_label(result)
            elif result == "success":
                self.game._window.show_feedback_label("Terraformed!", 1.0)
            return

        if mode == GameMode.ROUTE_BUILD:
            self._route_build_confirm()

    def _place_drag_roads(self) -> None:
        """Place roads along the entire drag path."""
        placed = 0
        last_error = None
        for tx, ty in self._drag_tiles:
            tile = self.game._map.get_tile(tx, ty)
            if not tile:
                continue
            if tile.has_road:
                continue
            result = self.game._game_state.place_road(tx, ty)
            if result == PlaceRoadResult.SUCCESS:
                placed += 1
            elif result == PlaceRoadResult.INSUFFICIENT_FUNDS:
                last_error = "Not enough money"
                break  # Stop placing if out of money
            else:
                last_error = result.value

        if placed > 0:
            self.game._window.show_feedback_label(f"Built {placed} road(s)")
        elif last_error:
            self.game._window.show_feedback_label(last_error)

    def _draw_build_preview(
        self,
        screen: pygame.Surface,
        tile_x: int,
        tile_y: int,
        cam_x: float,
        cam_y: float,
        tile_size: int,
    ) -> None:
        """Blit a green (valid) or red (invalid) placement preview over the tile."""
        sx = int(tile_x * tile_size - cam_x)
        sy = int(tile_y * tile_size - cam_y)
        tile = self.game._map.get_tile(tile_x, tile_y)
        mode = self.game._window.mode
        if mode==GameMode.ROAD_BUILD:
            is_valid = tile is not None and self.game._terrain.can_build(tile)
        elif mode == GameMode.STOP_PLACE:
            is_valid, _ = self.game._game_state._can_place_stop(tile_x, tile_y)
        screen.blit(self._get_build_preview_surface(tile_size, is_valid), (sx, sy))

    def _get_build_preview_surface(
        self,
        tile_size: int,
        is_valid: bool,
    ) -> pygame.Surface:
        """Return a cached preview surface for the given tile_size and validity."""
        if is_valid in self._build_preview_cache:
            return self._build_preview_cache[is_valid]

        preview = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
        if is_valid:
            preview.fill((84, 196, 102, 42))
            pygame.draw.rect(preview, (116, 228, 134, 188), preview.get_rect(), 3)
        else:
            preview.fill((196, 92, 92, 42))
            pygame.draw.rect(preview, (228, 124, 124, 188), preview.get_rect(), 3)

        self._build_preview_cache[is_valid] = preview
        return preview

    # ── Route building ──────────────────────────────────────────

    def _route_build_click(self, tile_pos: tuple[int, int]) -> None:
        """Add or remove a stop at tile_pos from the route being built."""
        from src.core.stop import Stop

        tx, ty = tile_pos
        tile = self.game._map.get_tile(tx, ty)
        if tile is None:
            return

        occ = tile.occupant
        if not isinstance(occ, Stop):
            self.game._window.show_feedback_label("Click on a stop")
            return

        # Toggle: if already selected, remove it
        if occ in self._route_selected_stops:
            self._route_selected_stops.remove(occ)
            self.game._window.show_feedback_label("Stop removed from route")
        else:
            self._route_selected_stops.append(occ)
            count = len(self._route_selected_stops)
            action_hint = "save" if self._route_edit_target is not None else "confirm"
            self.game._window.show_feedback_label(
                f"Stop {count} selected — right-click or Enter to {action_hint}"
            )

    def _route_build_confirm(self) -> None:
        """Create a route or confirm edits for the selected route."""
        if len(self._route_selected_stops) < 2:
            self.game._window.show_feedback_label("Need at least 2 stops")
            return

        if self._route_edit_target is not None:
            ok, msg = self.game._game_state.update_route(
                self._route_edit_target,
                self._route_selected_stops,
            )
            route_id = self._route_edit_target.id
            if ok:
                self._finish_route_edit()
                self._fleet_dirty = True
                self.game._window.show_feedback_label(f"Route #{route_id} updated!")
            else:
                self.game._window.show_feedback_label(msg)
            return

        route, msg = self.game._game_state.create_route(self._route_selected_stops)
        if route is None:
            self.game._window.show_feedback_label(msg)
        else:
            self.game._window.show_feedback_label(f"Route #{route.id} created!")
            self._fleet_dirty = True
            self._route_panel_snapshot = None
        self._route_selected_stops.clear()

    def _handle_panel_buttons(self, ui_element) -> bool:
        """Delegate button presses to route, shop, picker, and fleet sub-handlers."""
        return (
            self._handle_route_panel_button(ui_element)
            or self._handle_shop_button(ui_element)
            or self._handle_picker_button(ui_element)
            or self._handle_fleet_button(ui_element)
        )

    def _handle_route_panel_button(self, ui_element) -> bool:
        """Handle route list actions (modify / delete); return True if consumed."""
        result = self._route_panel.handle_button(ui_element)
        if result is None:
            return False
        action, route = result
        if action == "modify":
            self._begin_route_edit(route)
        elif action == "delete":
            self._show_route_delete_confirmation(route)
        return True

    def _handle_shop_button(self, ui_element) -> bool:
        """Handle vehicle shop purchase button; return True if consumed."""
        result = self._vehicle_shop.handle_button(ui_element)
        if result is None:
            return False
        vtype, category = result
        self._buy_vehicle(vtype, category)
        return True

    def _handle_picker_button(self, ui_element) -> bool:
        """Handle route-picker assign/unassign actions; return True if consumed."""
        picker_result = self._fleet_panel.handle_picker_button(ui_element)
        if picker_result is None:
            return False
        action, vehicle, route = picker_result
        if action == "assign":
            ok, msg = self.game._game_state.assign_vehicle_to_route(vehicle, route)
            if ok:
                self._route_panel_snapshot = None
        else:
            ok, msg = self.game._game_state.unassign_vehicle(vehicle)
            if ok:
                self._route_panel_snapshot = None
        self.game._window.show_feedback_label(msg)
        self._fleet_dirty = True
        return True

    def _handle_fleet_button(self, ui_element) -> bool:
        """Handle fleet panel stop/resume/sell/assign actions; return True if consumed."""
        result = self._fleet_panel.handle_button(ui_element)
        if result is None:
            return False
        action, vehicle = result
        if action == "assign":
            self._fleet_panel.open_route_picker(vehicle)
            return True
        action_map = {
            "stop": self.game._game_state.stop_vehicle,
            "resume": self.game._game_state.resume_vehicle,
            "sell": self.game._game_state.sell_vehicle,
        }
        if action not in action_map:
            return True
        _, msg = action_map[action](vehicle)
        self.game._window.show_feedback_label(msg)
        self._fleet_dirty = True
        return True

    def _buy_vehicle(self, vtype, category: str) -> None:
        """Purchase a vehicle of the given type."""
        from src.core.bus import Bus
        from src.core.heavy_goods import HeavyGoods

        if category == "Bus":
            vehicle = Bus(direction=0, current_position=(0, 0), vehicle_type=vtype)
        else:
            vehicle = HeavyGoods(direction=0, current_position=(0, 0), vehicle_type=vtype)

        ok, msg = self.game._game_state.purchase_vehicle(vehicle)
        self.game._window.show_feedback_label(msg)
        if ok:
            self._fleet_dirty = True

    def _route_panel_state(self) -> tuple[tuple[int, int, int], ...]:
        """Return a tuple snapshot of (id, stop_count, vehicle_count) for all routes."""
        return tuple(
            (
                route.id,
                len(route.stops),
                self.game._game_state.get_route_vehicle_count(route),
            )
            for route in self.game._game_state.routes
        )

    def _begin_route_edit(self, route) -> None:
        """Switch to ROUTE_BUILD mode pre-loaded with route's existing stops."""
        if self._route_delete_dialog is not None:
            return
        if self._route_edit_target is route:
            return
        if self._route_edit_target is not None and self._route_edit_target is not route:
            self.game._window.show_feedback_label("Finish the current route edit first")
            return

        self._route_edit_target = route
        self._route_selected_stops = list(route.stops)
        self._route_edit_previous_mode = self.game._window.mode
        self.game._window.set_mode(GameMode.ROUTE_BUILD)
        self._show_routes = True
        self.game._window.show_feedback_label(
            f"Editing Route #{route.id} — click stops, Enter to save, Escape to cancel",
            2.0,
        )

    def _finish_route_edit(self) -> None:
        """Clear route-edit state and restore the mode that was active before editing."""
        previous_mode = self._route_edit_previous_mode
        self._route_edit_target = None
        self._route_edit_previous_mode = None
        self._route_selected_stops.clear()
        self._route_panel_snapshot = None
        self.game._window.set_mode(
            previous_mode if previous_mode is not None else GameMode.NORMAL
        )

    def _cancel_route_edit(self) -> None:
        """Discard route-edit changes and show a cancellation feedback label."""
        route = self._route_edit_target
        self._finish_route_edit()
        if route is not None:
            self.game._window.show_feedback_label(f"Route #{route.id} edit cancelled")

    def _show_route_delete_confirmation(self, route) -> None:
        """Open a confirmation dialog before permanently deleting a route."""
        if self._route_edit_target is not None:
            self.game._window.show_feedback_label("Finish the current route edit first")
            return
        if self._route_delete_dialog is not None:
            return

        self._pending_route_delete = route
        self._route_delete_dialog = pygame_gui.windows.UIConfirmationDialog(
            rect=self._route_dialog_rect(),
            action_long_desc=(
                f"Delete Route #{route.id}? All assigned vehicles will become idle."
            ),
            manager=self._ui_mgr,
            window_title="Delete Route",
            action_short_name="Delete",
        )

    def _confirm_route_delete(self) -> None:
        """Delete the pending route and mark fleet/route panels as dirty."""
        route = self._pending_route_delete
        self._clear_route_delete_confirmation()
        if route is None:
            return

        self.game._game_state.delete_route(route)
        self._fleet_dirty = True
        self._route_panel_snapshot = None
        self.game._window.show_feedback_label(f"Route #{route.id} deleted")

    def _dismiss_route_delete_confirmation(self) -> None:
        """Kill the delete-route dialog without deleting anything."""
        if self._route_delete_dialog is None:
            return
        self._route_delete_dialog.kill()
        self._clear_route_delete_confirmation()

    def _clear_route_delete_confirmation(self) -> None:
        """Reset dialog and pending-delete references after the dialog closes."""
        self._route_delete_dialog = None
        self._pending_route_delete = None

    def _route_dialog_rect(self) -> pygame.Rect:
        """Return a centred Rect for the route-delete confirmation dialog."""
        width, height = self.game._window._screen.get_size()
        dialog_width = min(420, max(320, width - 80))
        dialog_height = 220
        return pygame.Rect(
            (width - dialog_width) // 2,
            (height - dialog_height) // 2,
            dialog_width,
            dialog_height,
        )

    ROUTE_COLORS = [
        (255, 200, 50),   # yellow
        (50, 200, 255),   # cyan
        (255, 100, 150),  # pink
        (100, 255, 100),  # green
        (200, 150, 255),  # purple
        (255, 160, 50),   # orange
        (150, 255, 200),  # mint
        (255, 100, 100),  # red
    ]

    ROUTE_LINE_ALPHA = 150
    ROUTE_LINE_WIDTH = 2

    def _render_route_paths(self, screen: pygame.Surface) -> None:
        """Draw route paths with distinct colors and numbered stop markers."""
        ts = MapRenderer.TILE_SIZE
        cam_x, cam_y = self.game._window._camera.get_offset()

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

        for idx, route in enumerate(self.game._game_state.routes):
            color = self.ROUTE_COLORS[idx % len(self.ROUTE_COLORS)]
            path = route.full_path
            if len(path) < 2:
                continue

            points = [
                (int((x + 0.5) * ts - cam_x), int((y + 0.5) * ts - cam_y))
                for x, y in path
            ]
            pygame.draw.lines(
                overlay,
                (*color, self.ROUTE_LINE_ALPHA),
                False,
                points,
                self.ROUTE_LINE_WIDTH,
            )

        screen.blit(overlay, (0, 0))

        for idx, route in enumerate(self.game._game_state.routes):
            color = self.ROUTE_COLORS[idx % len(self.ROUTE_COLORS)]

            # Draw stop markers with order numbers
            for si, stop in enumerate(route.stops):
                sx = int((stop.x + 0.5) * ts - cam_x)
                sy = int((stop.y + 0.5) * ts - cam_y)
                pygame.draw.circle(screen, color, (sx, sy), 8)
                pygame.draw.circle(screen, (30, 30, 40), (sx, sy), 8, 2)
                label = self._ui_font.render(str(si + 1), True, (30, 30, 40))
                screen.blit(label, (sx - label.get_width() // 2, sy - label.get_height() // 2))

            # Route ID label near first stop
            if route.stops:
                first = route.stops[0]
                rx = int((first.x + 0.5) * ts - cam_x)
                ry = int((first.y + 0.5) * ts - cam_y) - 16
                id_label = self._ui_font.render(f"R{route.id}", True, color)
                bg = pygame.Surface((id_label.get_width() + 4, id_label.get_height() + 2), pygame.SRCALPHA)
                bg.fill((30, 30, 40, 180))
                screen.blit(bg, (rx - 2, ry - 1))
                screen.blit(id_label, (rx, ry))

    def _render_route_build_selection(self, screen: pygame.Surface) -> None:
        """Highlight stops selected for the route being built."""
        ts = MapRenderer.TILE_SIZE
        cam_x, cam_y = self.game._window._camera.get_offset()

        for i, stop in enumerate(self._route_selected_stops):
            sx = int(stop.x * ts - cam_x)
            sy = int(stop.y * ts - cam_y)

            # Green highlight
            highlight = pygame.Surface((ts, ts), pygame.SRCALPHA)
            highlight.fill((50, 255, 100, 80))
            pygame.draw.rect(highlight, (100, 255, 150, 200), highlight.get_rect(), 2)
            screen.blit(highlight, (sx, sy))

            # Number label
            label = self._ui_font.render(str(i + 1), True, (255, 255, 255))
            screen.blit(label, (sx + 2, sy + 2))

        # Draw lines between selected stops
        if len(self._route_selected_stops) >= 2:
            points = [
                (int((s.x + 0.5) * ts - cam_x), int((s.y + 0.5) * ts - cam_y))
                for s in self._route_selected_stops
            ]
            pygame.draw.lines(screen, (100, 255, 150), False, points, 2)

    def _render_floating_texts(self, screen: pygame.Surface) -> None:
        """Blit all active floating income/event text effects onto the screen."""
        ts = MapRenderer.TILE_SIZE
        cam_x, cam_y = self.game._window._camera.get_offset()
        for ft in self._floating_texts:
            ft.render(screen, self._ui_font, cam_x, cam_y, ts)

    # ── Inspect mode ─────────────────────────────────────────────

    def _inspect_click(self, tile_pos: tuple[int, int], screen_pos: tuple[int, int]) -> None:
        """Show info panel for the entity at the clicked tile."""
        from src.core.stop import Stop

        tx, ty = tile_pos
        screen_size = self.game._window._screen.get_size()

        # Check for vehicle at this tile
        for vehicle in self.game._game_state.owned_vehicles:
            vx, vy = vehicle._current_position
            if int(vx) == tx and int(vy) == ty:
                self._selected_tile = vehicle
                self._inspect_panel.show_vehicle(vehicle, screen_pos, screen_size)
                return

        # Check tile occupant
        tile = self.game._map.get_tile(tx, ty)
        if tile is None:
            return

        if isinstance(tile.occupant, Stop):
            self._selected_tile = tile.occupant
            self._inspect_panel.show_stop(tile.occupant, screen_pos, screen_size)
            return

        # Check if tile belongs to a city
        for city in self.game._map.cities:
            if city.contains_tile(tx, ty):
                self._selected_tile = city
                self._inspect_panel.show_city(city, screen_pos, screen_size)
                return

        # Check if tile belongs to a facility
        for facility in self.game._map.facilities:
            if facility.contains_tile(tx, ty):
                self._selected_tile =  facility
                self._inspect_panel.show_facility(facility, screen_pos, screen_size)
                return

        # Default: show tile info
        self._selected_tile = tile
        self._inspect_panel.show_tile(tile, screen_pos, screen_size)

    def _demolish_mode(self,tile_pos):
        """Demolish the stop or road at tile_pos and show result feedback."""
        tx, ty = tile_pos
        tile = self.game._map.get_tile(tx, ty)
        if tile is None:
            return
        
        from src.core.stop import Stop

        if tile.occupant and isinstance(tile.occupant, Stop):
            can, result = self.game._game_state.can_demolish_stop(tx, ty)

            if can:
                result = self.game._game_state.demolish_stop(tx, ty)
            self.game._window.show_feedback_label(
                result.value.replace("_", " ").capitalize()
            )
            return
        result = self.game._game_state.demolish_road(tx, ty)
        if result != "success":
            self.game._window.show_feedback_label(result)
        else:
            self.game._window.show_feedback_label("Road demolished", 1.0)
        return
