"""
Camera — viewport control for panning across the map.
"""

from __future__ import annotations

class Camera:
    """
    Tracks the viewport offset so the player can pan around the map.

    The camera position (x, y) represents the top-left corner of the
    visible area in pixel space.
    """

    DEFAULT_SPEED = 8  # pixels per frame when holding an arrow key

    def __init__(
        self,
        map_width_px: int,
        map_height_px: int,
        screen_width: int,
        screen_height: int,
    ) -> None:
        """Initialise with map and screen pixel dimensions."""
        self._x: float = 0.0
        self._y: float = 0.0
        self._speed = self.DEFAULT_SPEED
        self._map_width_px = map_width_px
        self._map_height_px = map_height_px
        self._screen_width = screen_width
        self._screen_height = screen_height

    # ── Properties ──────────────────────────────────────────────

    @property
    def x(self) -> float:
        """Current horizontal camera offset in pixels."""
        return self._x

    @property
    def y(self) -> float:
        """Current vertical camera offset in pixels."""
        return self._y

    @property
    def speed(self) -> int:
        """Pixels moved per frame when holding an arrow key."""
        return self._speed

    @speed.setter
    def speed(self, value: int) -> None:
        """Set pixels-per-frame movement speed (minimum 1)."""
        self._speed = max(1, value)

    # ── Public methods ──────────────────────────────────────────

    def move(self, dx: float, dy: float) -> None:
        """
        Pan the camera by (dx, dy) pixels, clamped to map bounds.
        """
        self._x += dx
        self._y += dy
        self._clamp()

    def update_screen_size(self, width: int, height: int) -> None:
        """Update the screen dimensions (e.g. after window resize)."""
        self._screen_width = width
        self._screen_height = height
        self._clamp()

    def get_offset(self) -> tuple[float, float]:
        """Return the current camera offset as (x, y) in pixels."""
        return (self._x, self._y)

    def get_visible_tile_range(self, tile_size: int) -> tuple[int, int, int, int]:
        """
        Return the range of tiles visible on screen as (x_start, y_start, x_end, y_end).
        Includes a 1-tile margin for partial visibility.
        """
        x_start = max(0, int(self._x // tile_size) - 1)
        y_start = max(0, int(self._y // tile_size) - 1)
        x_end = int((self._x + self._screen_width) // tile_size) + 2
        y_end = int((self._y + self._screen_height) // tile_size) + 2
        return (x_start, y_start, x_end, y_end)

    # ── Private ─────────────────────────────────────────────────

    def _clamp(self) -> None:
        """Keep the camera within the map boundaries."""
        bottom_offset = 50
        max_x = max(0, self._map_width_px - self._screen_width)
        max_y = max(0, self._map_height_px - self._screen_height + bottom_offset)
        self._x = max(0.0, min(self._x, float(max_x)))
        self._y = max(0.0, min(self._y, float(max_y)))
