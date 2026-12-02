import math
import pygame


class Sensor:
    DEFAULT_ANGLES = (-75, -45, -20, 0, 20, 45, 75)
    MAX_DISTANCE = 300
    STEP_SIZE = 5
    REFINEMENT_STEPS = 4
    ORIGIN_OFFSET_RATIO = 0.25  # 1/4 of car length forward from center toward the nose

    DEBUG_DRAW = False
    HIT_DOT_RADIUS = 3

    def __init__(self, angles=None, max_distance=None, step_size=None):
        self.angles = angles if angles is not None else self.DEFAULT_ANGLES
        self.max_distance = max_distance if max_distance is not None else self.MAX_DISTANCE
        self.step_size = step_size if step_size is not None else self.STEP_SIZE

        self.origin = (0, 0)
        self.readings = [1.0] * len(self.angles)
        self.hit_points = []

    def reset(self):
        """Clears cached sensor readings and hit points."""
        self.readings = [1.0] * len(self.angles)
        self.hit_points = []

    def get_origin(self, car):
        """Returns the world-space ray origin positioned 1/4 of the car's length ahead of center."""
        return car.rotate_point((0, -car.LENGTH * self.ORIGIN_OFFSET_RATIO), (car.x, car.y), car.angle)

    def _cast_ray(self, origin, world_angle, track):
        ox, oy = origin
        if track.is_off_track(ox, oy):
            return 0.0, origin

        rad = math.radians(world_angle)
        dx = math.sin(rad)
        dy = -math.cos(rad)

        dist = self.step_size
        while dist <= self.max_distance:
            px = ox + dx * dist
            py = oy + dy * dist
            if track.is_off_track(px, py):
                # Binary-search refinement between last clear step and hit step
                low = dist - self.step_size
                high = dist
                for _ in range(self.REFINEMENT_STEPS):
                    mid = (low + high) / 2
                    if track.is_off_track(ox + dx * mid, oy + dy * mid):
                        high = mid
                    else:
                        low = mid
                hit_dist = (low + high) / 2
                return hit_dist / self.max_distance, (ox + dx * hit_dist, oy + dy * hit_dist)
            dist += self.step_size

        return 1.0, (ox + dx * self.max_distance, oy + dy * self.max_distance)

    def update(self, car, track):
        """Casts all rays against the track and returns normalized readings in [0.0, 1.0]."""
        self.origin = self.get_origin(car)
        readings = []
        hit_points = []

        for rel_angle in self.angles:
            reading, hit_point = self._cast_ray(self.origin, car.angle + rel_angle, track)
            readings.append(reading)
            hit_points.append(hit_point)

        self.readings = readings
        self.hit_points = hit_points
        return self.readings

    def _reading_to_color(self, reading):
        """Maps reading in [0.0, 1.0] from red (close wall) to green (clear road)."""
        r = int(255 * (1.0 - reading) + 60 * reading)
        g = int(60 * (1.0 - reading) + 220 * reading)
        b = int(60 * (1.0 - reading) + 100 * reading)
        return (r, g, b)

    def draw(self, screen, camera, car):
        if not self.DEBUG_DRAW or not car.alive or not self.hit_points:
            return

        screen_origin = camera.to_screen_coordinates(self.origin)
        for reading, hit_point in zip(self.readings, self.hit_points):
            screen_end = camera.to_screen_coordinates(hit_point)
            color = self._reading_to_color(reading)
            pygame.draw.line(screen, color, screen_origin, screen_end, 1)

            if reading < 1.0:
                pygame.draw.circle(screen, color, screen_end, self.HIT_DOT_RADIUS)
