from __future__ import annotations

import random
from typing import TYPE_CHECKING, Any

from .base import CarController
from .params import BoolParam, SliderParam

if TYPE_CHECKING:
    from car import Car


class DummyController(CarController):
    KEY = "dummy"
    NAME = "Dummy (Random)"
    DESCRIPTION = (
        "Assigns each car a fixed random steering angle and throttle at spawn. "
        "Useful as a baseline for swarm, collision, and stall-kill testing."
    )
    PARAMS = (
        SliderParam("max_steering", "Max Steering", 0.35, min_val=0.0, max_val=1.0, step=0.05),
        SliderParam("min_throttle", "Min Throttle", 0.50, min_val=0.0, max_val=1.0, step=0.05),
        SliderParam("max_throttle", "Max Throttle", 1.00, min_val=0.0, max_val=1.0, step=0.05),
        BoolParam("allow_stalling", "Allow Stalling", True),
        SliderParam("stall_chance", "Stall Chance", 0.10, min_val=0.0, max_val=0.50, step=0.05, fmt="{:.0%}"),
    )

    def __init__(self, settings: dict[str, Any] | None = None):
        super().__init__(settings)
        max_steer = self.settings["max_steering"]
        min_throttle = self.settings["min_throttle"]
        max_throttle = max(min_throttle, self.settings["max_throttle"])
        allow_stalling = self.settings["allow_stalling"]
        stall_chance = self.settings["stall_chance"]

        self.steering = random.uniform(-max_steer, max_steer)
        if allow_stalling and random.random() < stall_chance:
            self.throttle = 0.0
        else:
            self.throttle = random.uniform(min_throttle, max_throttle)

    def get_controls(self, car: Car) -> tuple[float, float]:
        return (self.throttle, self.steering)
