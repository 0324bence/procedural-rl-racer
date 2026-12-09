from __future__ import annotations
from typing import TYPE_CHECKING
from .base import CarController
import random

if TYPE_CHECKING:
    from car import Car

class TestController(CarController):
    def __init__(self):
        self.steering = 0
        self.throttle = random.uniform(0.2, 0.4)

    def get_controls(self, car):
        sensors = car.sensors.readings
        # if sensors[3] < 0.9 or sensors[2] < 0.7 or sensors[4] < 0.7:
        #     if sensors[1] < 0.3 or sensors[2] < 0.6:
        #         self.steering += 0.1
        #     elif sensors[4] < 0.3 or sensors[5] < 0.6:
        #         self.steering -= 0.1
        #     else:
        #         self.steering = 0
        # else:
        #     self.steering = 0

        if sensors[3] < 0.8 or sensors[2] < 0.7 or sensors[4] < 0.7:
            if sensors[1] < 0.3 or sensors[2] < 0.6:
                self.steering += random.uniform(0.08, 0.1)
            elif sensors[4] < 0.3 or sensors[5] < 0.6:
                self.steering -= random.uniform(0.08, 0.1)
            else:
                self.steering = 0
        else:
            self.steering = 0

        self.steering = max(-1, min(1, self.steering))

        return (self.throttle, self.steering)