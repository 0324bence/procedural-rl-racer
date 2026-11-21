import math

import pygame

class Car:
    MAX_SPEED = 10
    ACCELERATION = 0.2
    BRAKE_FORCE = 0.5
    PASSIVE_BRAKE_FORCE = 0.1
    TURN_SPEED = 5

    LENGTH = 17
    WIDTH = 10

    def __init__(self, x, y, speed=0, angle=0):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = speed

    def update(self, throttle, steering):
        """throttle: -1 (brake) to 1 (accelerate), steering: -1 (left) to 1 (right)"""
        if throttle > 0:
            self.speed += self.ACCELERATION * throttle
        elif throttle < 0:
            self.speed -= self.PASSIVE_BRAKE_FORCE + self.BRAKE_FORCE * throttle * -1
        elif throttle == 0:
            self.speed -= self.PASSIVE_BRAKE_FORCE

        self.speed = max(0, min(self.speed, self.MAX_SPEED))

        if self.speed > 0:
            self.angle += self.TURN_SPEED * steering * (self.speed / self.MAX_SPEED)
            # self.angle += self.TURN_SPEED * steering

        self.angle = max(-65, min(self.angle, 65))

        dx = self.speed * math.sin(math.radians(self.angle))
        dy = self.speed * math.cos(math.radians(self.angle)) * -1

        self.x += dx
        self.y += dy

    def draw(self, screen, camera):
        screen_x = self.x
        screen_y = camera.get_screen_y(self.y)

        triangle_top = (0, 0 - self.LENGTH / 2)
        triangle_left = (0 - self.WIDTH / 2, self.LENGTH / 2)
        triangle_right = (self.WIDTH / 2, self.LENGTH / 2)

        sin_angle = math.sin(math.radians(self.angle))
        cos_angle = math.cos(math.radians(self.angle))

        local_points = [triangle_top, triangle_left, triangle_right]

        screen_points = []

        for i in local_points:
            lx, ly = i
            rx = lx * cos_angle - ly * sin_angle
            ry = lx * sin_angle + ly * cos_angle

            screen_points.append((screen_x + rx, screen_y + ry))

        pygame.draw.polygon(screen, (255, 0, 0), screen_points)