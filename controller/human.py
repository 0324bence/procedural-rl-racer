from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pygame

from .base import CarController

if TYPE_CHECKING:
    from car import Car


class HumanController(CarController):
    KEY = "human"
    NAME = "Human"
    DESCRIPTION = "Manual keyboard driving using the Arrow keys."
    SWARM_SELECTABLE = False
    PARAMS = ()

    def __init__(self, settings: dict[str, Any] | None = None):
        super().__init__(settings)

    def get_controls(self, car: Car) -> tuple[float, float]:
        keys = pygame.key.get_pressed()
        throttle = float(keys[pygame.K_UP]) - float(keys[pygame.K_DOWN])
        steering = float(keys[pygame.K_RIGHT]) - float(keys[pygame.K_LEFT])
        return (throttle, steering)
