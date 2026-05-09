from enum import Enum


class ActionStopResult(Enum):
    """Outcome codes returned by stop placement and demolition actions."""
    SUCCESS = "success"
    TILE_OCCUPIED = "tile_occupied"
    INSUFFICIENT_FUNDS = "insufficient_funds"
    NOT_NEAR_CITY_OR_FACILITY = "not_near_city_or_facility"
    NO_ROAD = "not_on_road"
    NO_STOP = "not_a_stop"
    CANT_REMOVE_IN_ROUTE = "cant_remove_stop_in_route"
    NO_TILE = "not_on_tile"
