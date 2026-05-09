from src.core.tile import TileContent as BaseTileContent
from src.ui.sprite import Sprite


class TileContent(BaseTileContent):
    """TileContent subclass that also holds sprite rendering metadata."""

    def __init__(self,x,y,frame_height,frame_width,name,height=0,sprite_x=0,sprite_y=0):
        """Load the sprite sheet and store frame dimensions and offset."""
        super().__init__(x=x, y=y, name=name, height=height)
        self._frame_height = int(frame_height)
        self._frame_width = int(frame_width)
        self._sprite = Sprite(
            f"game/assets/images/{name}.png",
            self._frame_width,
            self._frame_height,
        )
        self._sprite_x = sprite_x
        self._sprite_y = sprite_y

    @property
    def frame_height(self) -> int:
        """Sprite frame height in pixels."""
        return self._frame_height

    @property
    def frame_width(self) -> int:
        """Sprite frame width in pixels."""
        return self._frame_width

    def is_ready_to_build_on(self):
        """Return True if a road or stop can be placed on this content."""
        return False
