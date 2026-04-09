"""Tests for ProduceRule classes."""

from src.core.ProduceRule import FarmRule, MineRule, SteelMillRule
from src.core.entities import Rice, IronOre, Steel


class TestFarmRule:
    def test_produces_rice(self):
        storage = {}
        rule = FarmRule()
        rule.produce(storage)
        assert storage[Rice] == 1

    def test_accumulates(self):
        storage = {}
        rule = FarmRule()
        rule.produce(storage)
        rule.produce(storage)
        assert storage[Rice] == 2


class TestMineRule:
    def test_produces_iron(self):
        storage = {}
        rule = MineRule()
        rule.produce(storage)
        assert storage[IronOre] == 1


class TestSteelMillRule:
    def test_produces_steel_from_iron(self):
        storage = {IronOre: 4}
        rule = SteelMillRule()
        rule.produce(storage)
        assert storage[Steel] == 1
        assert storage[IronOre] == 2

    def test_no_iron_no_steel(self):
        storage = {IronOre: 1}
        rule = SteelMillRule()
        rule.produce(storage)
        assert Steel not in storage
        assert storage[IronOre] == 1  # unchanged
