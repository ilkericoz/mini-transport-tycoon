from src.core.TileContent import TileContent
# import abc

class MultiTile(TileContent):
    #direction of sprites in spritesheet in row
    directions = {'up':0, 'down':1, 'left':2, 'right':3}

    def __init__(self,x,y,frame_height,frame_width,name, rows_occupied,colums_occupied,demand):
        super().__init__(x,y,frame_height,frame_width,name)
        self._rows_occupied = rows_occupied
        self._columns_occupied = colums_occupied
        self._demand = demand
        self._direction = 'down'
        self._sprite_x = self.directions.get(self._direction, 1)
        self._sprite_y = 0

    def change_direction(self, direction):
        if direction in self.directions:
            self._direction = direction
            self._sprite_x = self.directions.get(self._direction, 1)


    def get_tiles(self):
        tiles = []
        for i in range(self._rows_occupied):
            for j in range(self._columns_occupied):
                tiles.append((j + self._x,i + self._y))
        
        return tiles