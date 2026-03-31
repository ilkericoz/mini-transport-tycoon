import abc

class Material(abc.ABC):
    @abc.abstractmethod
    def is_finished_material(self) -> bool:
        """Return True if the material is a finished product, False if raw."""
        pass