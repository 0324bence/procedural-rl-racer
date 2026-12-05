from __future__ import annotations
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from car import Car


class CarController(ABC):
    @abstractmethod
    def get_controls(self, car: Car) -> tuple[float, float]:
        pass

    def reset(self):
        pass