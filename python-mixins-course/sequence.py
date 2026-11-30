from abc import ABC, abstractmethod


class Sequence(ABC):
    """Abstract base class requiring ``__getitem__`` and ``__len__``.

    Failure path:
        Instantiating ``Sequence()`` directly or a subclass missing either
        abstract method raises ``TypeError`` because ``ABC`` rejects
        incomplete implementations before ``__init__`` runs.
    """

    @abstractmethod
    def __getitem__(self, index):
        pass

    @abstractmethod
    def __len__(self):
        pass
