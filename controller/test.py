from __future__ import annotations

import random
from typing import TYPE_CHECKING, Any

from .base import CarController
from .params import BoolParam, NumberParam, SliderParam

if TYPE_CHECKING:
    from car import Car


class TestController(CarController):
    KEY = "test"
    NAME = "Heuristic Test"
    DESCRIPTION = (
        "Simple rule-based driver that checks front and side sensor rays "
        "and nudges steering away from close track edges."
    )
    PARAMS = (
        SliderParam("min_throttle", "Min Throttle", 0.20, min_val=0.0, max_val=1.0, step=0.05),
        SliderParam("max_throttle", "Max Throttle", 0.40, min_val=0.0, max_val=1.0, step=0.05),
        SliderParam("steer_step", "Steer Step", 0.09, min_val=0.01, max_val=0.30, step=0.01),
        NumberParam("front_threshold", "Front Trigger (0-1)", 0.80, min_val=0.0, max_val=1.0, value_type=float),
        NumberParam("side_threshold", "Side Trigger (0-1)", 0.60, min_val=0.0, max_val=1.0, value_type=float),
        BoolParam("clamp_steering", "Clamp Steering [-1, 1]", True),
    )

    def __init__(self, settings: dict[str, Any] | None = None):
        super().__init__(settings)
        min_throttle = self.settings["min_throttle"]
        max_throttle = max(min_throttle, self.settings["max_throttle"])
        self.steering = 0.0
        self.throttle = random.uniform(min_throttle, max_throttle)

    def get_controls(self, car: Car) -> tuple[float, float]:
        sensors = car.sensors.readings
        front_thresh = self.settings["front_threshold"]
        side_thresh = self.settings["side_threshold"]
        outer_thresh = side_thresh * 0.5
        step = self.settings["steer_step"]

        if sensors[3] < front_thresh or sensors[2] < side_thresh + 0.1 or sensors[4] < side_thresh + 0.1:
            if sensors[1] < outer_thresh or sensors[2] < side_thresh:
                self.steering += random.uniform(step * 0.85, step * 1.15)
            elif sensors[4] < side_thresh or sensors[5] < outer_thresh:
                self.steering -= random.uniform(step * 0.85, step * 1.15)
            else:
                self.steering = 0.0
        else:
            self.steering = 0.0

        if self.settings["clamp_steering"]:
            self.steering = max(-1.0, min(1.0, self.steering))

        return (self.throttle, self.steering)
