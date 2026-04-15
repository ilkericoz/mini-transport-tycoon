"""Cargo and passenger entity types carried by vehicles."""

from __future__ import annotations


class Entity:
    def __init__(self, amount: float):
        self.amount = amount

class IronOre(Entity):
    pass


class Rice(Entity):
    pass


class Steel(Entity):
    pass


class Passenger(Entity):
    pass
