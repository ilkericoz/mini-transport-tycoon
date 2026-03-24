from src.core.Material import Material
import abc
class ProduceRule(abc.ABC):
    @abc.abstractmethod
    def produce(self, material=None) -> Material:
        """
        Produce a material.
        If material is None, produce a default material.
        """
        pass