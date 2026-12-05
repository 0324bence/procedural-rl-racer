from __future__ import annotations
from typing import TYPE_CHECKING
from .base import CarController
import random

if TYPE_CHECKING:
    from car import Car

class DummyController(CarController):
    def __init__(self):
        self.steering = random.uniform(-0.35, 0.35)
        if random.random() >= 0.1:
            self.throttle = random.uniform(0.5, 1.0)
        else:
            self.throttle = 0.0

    def get_controls(self, car):
        return (self.throttle, self.steering)