from src.core.tile import TileContent as BaseTileContent
# from src.ui.Sprite import Sprite

class TileContent(BaseTileContent):
    def __init__(self,x,y,frame_height,frame_width,name,height=0,sprite_x=0,sprite_y=0):
        super().__init__(x=x, y=y, name=name, height=height)
        # self._sprite = Sprite(f"game/assets/images/{name}.png",frame_width,frame_height)
        self._sprite_x = sprite_x
        self._sprite_y = sprite_y
    
    # def draw(self,screen,tile_size):
    #     screen.blit(self._sprite.get(self._sprite_x,self._sprite_y), (self._x * tile_size, self._y * tile_size))


    def is_ready_to_build_on(self):
        return False
    
    def get_x(self):
        return self._x
    def get_y(self):
        return self._y