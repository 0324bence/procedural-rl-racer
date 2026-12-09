from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, ClassVar

from .params import ParamSpec

if TYPE_CHECKING:
    from car import Car


class CarController(ABC):
    KEY: ClassVar[str] = ""
    NAME: ClassVar[str] = ""
    DESCRIPTION: ClassVar[str] = ""
    SWARM_SELECTABLE: ClassVar[bool] = True
    PARAMS: ClassVar[tuple[ParamSpec, ...]] = ()

    _registry: ClassVar[dict[str, type[CarController]]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if not cls.KEY or not cls.SWARM_SELECTABLE:
            return
        existing = CarController._registry.get(cls.KEY)
        if existing is not None and existing is not cls:
            raise ValueError(f"Duplicate controller key {cls.KEY!r}: {existing.__name__} and {cls.__name__}")
        CarController._registry[cls.KEY] = cls

    def __init__(self, settings: dict[str, Any] | None = None):
        merged = self.default_settings()
        if settings:
            for param in self.PARAMS:
                if param.key in settings:
                    try:
                        merged[param.key] = param.coerce(settings[param.key])
                    except (TypeError, ValueError):
                        pass
        self.settings: dict[str, Any] = merged

    @classmethod
    def get_registered(cls) -> dict[str, type[CarController]]:
        """Returns all auto-discovered swarm-selectable controllers keyed by KEY."""
        return dict(cls._registry)

    @classmethod
    def default_settings(cls) -> dict[str, Any]:
        """Returns a fresh dict mapping each declared parameter key to its default value."""
        return {param.key: param.default for param in cls.PARAMS}

    @abstractmethod
    def get_controls(self, car: Car) -> tuple[float, float]:
        pass

    def reset(self):
        pass
