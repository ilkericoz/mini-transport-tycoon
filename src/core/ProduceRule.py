import abc
from src.core.entities import Rice, IronOre, Steel


class ProduceRule(abc.ABC):
    @abc.abstractmethod
    def produce(self, storage: dict) -> None:
        """Run one production tick, mutating the facility's storage dict."""
        pass

class MineRule(ProduceRule):
    def produce(self, storage: dict):
        storage[IronOre] = storage.get(IronOre, 0) + 1

class FarmRule(ProduceRule):
    def produce(self, storage: dict) -> None:
        storage[Rice] = storage.get(Rice, 0) + 1

class SteelMillRule(ProduceRule):
    def produce(self, storage: dict):
        if storage.get(IronOre, 0) >= 2:
            storage[IronOre] -= 2
            storage[Steel] = storage.get(Steel, 0) + 1

