from src.core.Material import Material
import abc
from src.core.entities import Rice, IronOre, Steel
class ProduceRule(abc.ABC):
    @abc.abstractmethod
    def produce(self, material=None) -> Material:
        """
        Produce a material.
        If material is None, produce a default material.
        """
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

