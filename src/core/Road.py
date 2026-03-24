from src.core.TileContent import TileContent
class Road(TileContent):
    def __init__(self,x,y,frame_height,frame_width):
        super().__init__(x,y,frame_height,frame_width,'roads')
    @property
    def position(self):
        return (self.x,self.y)
    