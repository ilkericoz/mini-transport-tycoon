from src.core.TileContent import TileContent
class Stop(TileContent):
    def __init__(self,x,y,frame_height,frame_width):
        super().__init__(x,y,frame_height,frame_width,'stop')
        self._neighbour_object = None
        self._routes = set()

    @property
    def position(self)-> tuple[int,int]:
        return (self._x,self._y)
    
    def set_neighbour_object(self, target):
        self._neighbour_object = target
    
    def get_neighbour_object(self):
        return self._neighbour_object
    
    def add_route(self, route):
        self._routes.add(route)
    
    def remove_route(self, route):
        self._routes.discard(route)
    def is_part_of_route(self):
        return len(self._routes)>0