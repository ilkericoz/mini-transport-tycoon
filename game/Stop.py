from TileContent import TileContent
class Stop(TileContent):
    def __init__(self,x,y,frame_height,frame_width):
        super().__init__(x,y,frame_height,frame_width,'stop')