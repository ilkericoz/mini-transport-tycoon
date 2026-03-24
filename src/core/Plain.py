from src.core.TileContent import TileContent
from src.core.tile import Plain as BasePlain

class Plain(TileContent, BasePlain):
    def __init__(self,x,y,frame_height,frame_width):
        super(TileContent, self).__init__(x, y) # initialize tile.Plain
        self._sprite_x = 0
        self._sprite_y = 0
        from src.ui.Sprite import Sprite
        self._sprite = Sprite(f"assets/images/plain.png",frame_width,frame_height)
    
    def is_ready_to_build_on(self):
        return True