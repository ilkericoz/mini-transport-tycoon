"""Cargo and passenger entity types carried by vehicles."""

from __future__ import annotations


class Entity:
    """Base class for all cargo and passenger types."""

    def __init__(self, amount: float):
        """Store the cargo quantity in units."""
        self.amount = amount

class IronOre(Entity):
    """Iron ore cargo entity."""


class Rice(Entity):
    """Rice cargo entity."""


class Steel(Entity):
    """Steel cargo entity."""


class Passenger(Entity):
    """Passenger entity carried by buses."""
