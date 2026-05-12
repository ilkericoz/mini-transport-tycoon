from enum import Enum


class PlaceRoadResult(Enum):
    """Outcome codes returned by road placement actions."""
    SUCCESS = "success"
    TILE_OCCUPIED = "tile_occupied"
    TERRAIN_TOO_STEEP = "terrain_too_steep"
    INSUFFICIENT_FUNDS = "insufficient_funds"
