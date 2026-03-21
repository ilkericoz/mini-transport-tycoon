from src.core.TileContent import TileContent
class Plain(TileContent):
    def __init__(self,x,y,frame_height,frame_width):
        super().__init__(x,y,frame_height,frame_width,'plain')
    
    def is_ready_to_build_on(self):
        return True