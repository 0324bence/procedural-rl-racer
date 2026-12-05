import math

import pygame
from config import DebugConfig
from sensor import Sensor
from controller import CarController

class Car:
    MAX_SPEED = 10
    ACCELERATION = 0.2
    BRAKE_FORCE = 0.5
    PASSIVE_BRAKE_FORCE = 0.1
    TURN_SPEED = 5

    MAX_STALL_FRAMES = 120
    MIN_PROGRESS_PER_FRAME = 0.5

    LENGTH = 50
    WIDTH = 30

    WHEELBASE = LENGTH * 0.55
    MAX_STEER_ANGLE = 15

    BODY_WIDTH = WIDTH * 0.6
    WHEEL_WIDTH = (WIDTH - BODY_WIDTH) / 2
    WHEEL_LENGTH = LENGTH * 0.15

    WHEEL_OFFSET_X = BODY_WIDTH/2 + WHEEL_WIDTH/2

    BODY_COLOR = (220, 25, 25)         # bright racing red
    WING_COLOR = (30, 30, 35)          # dark carbon fiber (or (240, 240, 240) for white wings)
    SUSPENSION_COLOR = (45, 45, 50)    # dark charcoal instead of (50, 50, 0)
    WHEEL_COLOR = (18, 18, 20)         # tire rubber black
    COCKPIT_COLOR = (20, 20, 24)       # cockpit interior
    HELMET_COLOR = (255, 215, 0)       # bright yellow helmet

    CRASH_DARKEN_FACTOR = 0.4          # darkens car colors after crashing
    HITBOX_COLOR = (255, 255, 0)

    # Tapered F1 chassis + sidepods (traced clockwise around (0, 0))
    CHASSIS_POINTS = [
        (-WIDTH * 0.08, -LENGTH * 0.50),  # nose tip left
        ( WIDTH * 0.08, -LENGTH * 0.50),  # nose tip right
        ( WIDTH * 0.14, -LENGTH * 0.15),  # narrow nose right
        ( WIDTH * 0.34, -LENGTH * 0.05),  # sidepod front right
        ( WIDTH * 0.34,  LENGTH * 0.25),  # sidepod rear right
        ( WIDTH * 0.12,  LENGTH * 0.50),  # engine cover rear right
        (-WIDTH * 0.12,  LENGTH * 0.50),  # engine cover rear left
        (-WIDTH * 0.34,  LENGTH * 0.25),  # sidepod rear left
        (-WIDTH * 0.34, -LENGTH * 0.05),  # sidepod front left
        (-WIDTH * 0.14, -LENGTH * 0.15),  # narrow nose left
    ]

    def __init__(self, x, y, speed=0, angle=0, body_color=None, controller: CarController=None):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = speed
        self.steer_angle = 0
        self.alive = True
        self.sensors = Sensor()
        self.body_color = body_color if body_color is not None else self.BODY_COLOR
        self.start_y = y
        self.stall_frames = 0
        self.fitness = 0.0
        self.best_y = y
        self.controller = controller

    def reset(self, x, y, speed=0, angle=0):
        """Resets the car's position, motion, and alive state."""
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = speed
        self.steer_angle = 0
        self.alive = True
        self.stall_frames = 0
        self.fitness = 0.0
        self.start_y = y
        self.best_y = y
        self.sensors.reset()

    def update_fitness(self):
        if not self.alive:
            return

        if self.y < self.best_y - self.MIN_PROGRESS_PER_FRAME:
            self.best_y = self.y
            self.fitness = self.start_y  - self.best_y
            self.stall_frames = 0
        else:
            self.stall_frames += 1
            if self.stall_frames >= self.MAX_STALL_FRAMES:
                self.alive = False
                self.speed = 0

    def update_sensors(self, track):
        """Updates and returns the car's normalized raycast readings in [0.0, 1.0]."""
        if not self.alive:
            return self.sensors.readings
        return self.sensors.update(self, track)

    def _apply_color(self, color):
        """Returns the normal color while alive, or a darkened version after crashing."""
        if self.alive:
            return color
        return tuple(int(c * self.CRASH_DARKEN_FACTOR) for c in color)

    def get_corners(self):
        """Returns the 4 world-space corners of the car's collision bounding box."""
        hw = self.WIDTH / 2
        hl = self.LENGTH / 2
        local_corners = [
            (-hw, -hl),
            ( hw, -hl),
            ( hw,  hl),
            (-hw,  hl),
        ]

        sin_a = math.sin(math.radians(self.angle))
        cos_a = math.cos(math.radians(self.angle))
        corners = []
        for lx, ly in local_corners:
            rx = lx * cos_a - ly * sin_a
            ry = lx * sin_a + ly * cos_a
            corners.append((self.x + rx, self.y + ry))
        return corners

    def check_collision(self, track):
        """Checks if any corner of the car has left the track; locks the car on crash."""
        if not self.alive:
            return True

        for cx, cy in self.get_corners():
            if track.is_off_track(cx, cy):
                self.alive = False
                self.speed = 0
                return True
        return False

    def get_axles(self, x=None, y=None):
        if x == None:
            x = self.x
        if y == None:
            y = self.y

        sin_angle = math.sin(math.radians(self.angle))
        cos_angle = math.cos(math.radians(self.angle))

        front_axle = ((self.WHEELBASE/2) * sin_angle + x, (self.WHEELBASE/2)*cos_angle * -1 + y)
        rear_axle = ((self.WHEELBASE/2) * sin_angle * -1 + x, (self.WHEELBASE/2)*cos_angle + y)

        return front_axle, rear_axle

    def rotate_point(self, local_point, origin, angle):
        sin_angle = math.sin(math.radians(angle))
        cos_angle = math.cos(math.radians(angle))

        lx, ly = local_point
        rx = lx * cos_angle - ly * sin_angle
        ry = lx * sin_angle + ly * cos_angle

        return (origin[0] + rx, origin[1] + ry)

    def draw_local_polygon(self, screen, camera, local_points, origin, angle, color):
        sin_a = math.sin(math.radians(angle))
        cos_a = math.cos(math.radians(angle))
        ox, oy = origin
        screen_points = []
        for lx, ly in local_points:
            rx = lx * cos_a - ly * sin_a
            ry = lx * sin_a + ly * cos_a
            screen_points.append(camera.to_screen_coordinates((ox + rx, oy + ry)))
        pygame.draw.polygon(screen, color, screen_points)

    
    def draw_rotated_rect(self, screen, camera, center, width, length, angle, color, local_offset=(0, 0)):
        hw = width / 2
        hl = length / 2
        ox, oy = local_offset
        local_corners = [
            (ox - hw, oy - hl),
            (ox + hw, oy - hl),
            (ox + hw, oy + hl),
            (ox - hw, oy + hl),
        ]
        self.draw_local_polygon(screen, camera, local_corners, center, angle, color)

    def update(self, throttle, steering):
        """throttle: -1 (brake) to 1 (accelerate), steering: -1 (left) to 1 (right)"""
        if not self.alive:
            return

        if throttle > 0:
            self.speed += self.ACCELERATION * throttle
        elif throttle < 0:
            self.speed -= self.PASSIVE_BRAKE_FORCE + self.BRAKE_FORCE * throttle * -1
        elif throttle == 0:
            self.speed -= self.PASSIVE_BRAKE_FORCE

        self.speed = max(0, min(self.speed, self.MAX_SPEED))

        # if self.speed > 0:
        #     self.angle += self.TURN_SPEED * steering * (self.speed / self.MAX_SPEED)
        #     # self.angle += self.TURN_SPEED * steering

        # self.angle = max(-65, min(self.angle, 65))

        # dx = self.speed * math.sin(math.radians(self.angle))
        # dy = self.speed * math.cos(math.radians(self.angle)) * -1

        # self.x += dx
        # self.y += dy

        sin_angle = math.sin(math.radians(self.angle))
        cos_angle = math.cos(math.radians(self.angle))

        self.steer_angle = steering * self.MAX_STEER_ANGLE

        sin_steer_angle = math.sin(math.radians(self.steer_angle + self.angle))
        cos_steer_angle = math.cos(math.radians(self.steer_angle + self.angle))

        front_axle, rear_axle = self.get_axles()

        new_rear_axle = (rear_axle[0] + self.speed * sin_angle, rear_axle[1] + self.speed * cos_angle * -1)
        new_front_axle = (front_axle[0] + self.speed * sin_steer_angle, front_axle[1] + self.speed * cos_steer_angle * -1)

        new_x = (new_front_axle[0] + new_rear_axle[0]) / 2
        new_y = (new_front_axle[1] + new_rear_axle[1]) / 2

        new_angle = math.degrees(math.atan2(new_front_axle[0] - new_rear_axle[0],-1 * (new_front_axle[1] - new_rear_axle[1])))

        self.angle = new_angle
        self.angle = max(-65, min(self.angle, 65))


        self.x = new_x
        self.y = new_y

        self.update_fitness()

    def draw(self, screen, camera, debug_config: DebugConfig = None):
        show_sensors = debug_config.show_sensors if debug_config is not None else False
        show_hitbox = debug_config.show_hitbox if debug_config is not None else False

        # Draw sensor rays underneath the car body when enabled
        if show_sensors:
            self.sensors.draw(screen, camera, self)

        sin_angle = math.sin(math.radians(self.angle))
        cos_angle = math.cos(math.radians(self.angle))

        front_axle, rear_axle = self.get_axles()

        # left wheel center, (axle center), right wheel center
        front = [
            (front_axle[0] - self.WHEEL_OFFSET_X * cos_angle, front_axle[1] - self.WHEEL_OFFSET_X * sin_angle),
            # (front_axle[0], front_axle[1]),
            (front_axle[0] + self.WHEEL_OFFSET_X * cos_angle, front_axle[1] + self.WHEEL_OFFSET_X * sin_angle),
        ]

        # left wheel center, (axle center), right wheel center
        rear = [
            (rear_axle[0] - self.WHEEL_OFFSET_X * cos_angle, rear_axle[1] - self.WHEEL_OFFSET_X * sin_angle),
            # (rear_axle[0], rear_axle[1]),
            (rear_axle[0] + self.WHEEL_OFFSET_X * cos_angle, rear_axle[1] + self.WHEEL_OFFSET_X * sin_angle),
        ]

        #suspension lines
        suspension_color = self._apply_color(self.SUSPENSION_COLOR)
        wheel_color = self._apply_color(self.WHEEL_COLOR)
        wing_color = self._apply_color(self.WING_COLOR)
        body_color = self._apply_color(self.body_color)
        cockpit_color = self._apply_color(self.COCKPIT_COLOR)
        helmet_color = self._apply_color(self.HELMET_COLOR)

        pygame.draw.line(screen, suspension_color, camera.to_screen_coordinates(front[0]), camera.to_screen_coordinates(front[1]), 2)
        pygame.draw.line(screen, suspension_color, camera.to_screen_coordinates(rear[0]), camera.to_screen_coordinates(rear[1]), 2)

        #front wheels
        for coords in front:
            self.draw_rotated_rect(
                screen, camera, coords, self.WHEEL_WIDTH, self.WHEEL_LENGTH,
                self.steer_angle + self.angle, wheel_color
            )

        #rear wheels
        for coords in rear:
            self.draw_rotated_rect(
                screen, camera, coords, self.WHEEL_WIDTH, self.WHEEL_LENGTH,
                self.angle, wheel_color
            )

        #front wing
        self.draw_rotated_rect(
            screen, camera, (self.x, self.y), self.WIDTH,
            self.LENGTH*0.05, self.angle, wing_color,
            local_offset=(0, -(self.LENGTH/2))
        )

        #rear wing
        self.draw_rotated_rect(
                    screen, camera, (self.x, self.y), self.WIDTH,
                    self.LENGTH*0.05, self.angle, wing_color,
                    local_offset=(0, (self.LENGTH/2))
                )

        # body     
        self.draw_local_polygon(
            screen, camera, self.CHASSIS_POINTS,
            (self.x, self.y), self.angle, body_color
        )

        # Cockpit opening
        self.draw_rotated_rect(
            screen, camera, (self.x, self.y),
            self.WIDTH * 0.22, self.LENGTH * 0.20,
            self.angle, cockpit_color,
            local_offset=(0, self.LENGTH * 0.05)
        )
        # Driver helmet
        helmet_world = self.rotate_point((0, self.LENGTH * 0.04), (self.x, self.y), self.angle)
        pygame.draw.circle(screen, helmet_color, camera.to_screen_coordinates(helmet_world), 3)

        # Debug collision bounding box
        if show_hitbox:
            hitbox_screen = [camera.to_screen_coordinates(c) for c in self.get_corners()]
            pygame.draw.polygon(screen, self.HITBOX_COLOR, hitbox_screen, 1)