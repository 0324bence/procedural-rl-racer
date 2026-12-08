import math
import numpy as np
import pygame


class Sensor:
    DEFAULT_ANGLES = (-75, -45, -20, 0, 20, 45, 75)
    MAX_DISTANCE = 300
    STEP_SIZE = 5
    ORIGIN_OFFSET_RATIO = 0.25  # 1/4 of car length forward from center toward the nose

    HIT_DOT_RADIUS = 3

    def __init__(self, angles=None, max_distance=None, step_size=None):
        self.angles = angles if angles is not None else self.DEFAULT_ANGLES
        self.max_distance = max_distance if max_distance is not None else self.MAX_DISTANCE
        self.step_size = step_size if step_size is not None else self.STEP_SIZE

        # Precompute fixed NumPy ray angles and sample distances starting at 0.0 (the ray origin)
        self._angles_rad = np.radians(self.angles)
        self._sample_dists = np.arange(0.0, self.max_distance + 1e-9, self.step_size, dtype=np.float64)
        self._num_rays = len(self.angles)

        self.origin = (0, 0)
        self.readings = [1.0] * self._num_rays
        self.hit_points = []

    def reset(self):
        """Clears cached sensor readings and hit points."""
        self.readings = [1.0] * self._num_rays
        self.hit_points = []

    def get_origin(self, car):
        """Returns the world-space ray origin positioned 1/4 of the car's length ahead of center."""
        return car.rotate_point((0, -car.LENGTH * self.ORIGIN_OFFSET_RATIO), (car.x, car.y), car.angle)

    def update(self, car, track):
        """Casts all rays in a single vectorized NumPy pass and interpolates exact wall hits."""
        ox, oy = self.get_origin(car)
        self.origin = (ox, oy)

        # Unit direction vectors for all rays: shape (num_rays,)
        world_rads = math.radians(car.angle) + self._angles_rad
        dx = np.sin(world_rads)
        dy = -np.cos(world_rads)

        # Sample every step along every ray in one broadcast: shape (num_rays, num_steps)
        xs = ox + dx[:, None] * self._sample_dists[None, :]
        ys = oy + dy[:, None] * self._sample_dists[None, :]

        # Signed margin: >= 0 inside road, < 0 off-track
        margins = track.get_margins_array(xs, ys)
        off_track = margins < 0.0

        has_hit = off_track.any(axis=1)
        first_idx = off_track.argmax(axis=1)

        hit_dists = np.full(self._num_rays, self.max_distance, dtype=np.float64)

        # Interpolate the exact zero-crossing between the last clear step and first hit step
        hit_rays = np.nonzero(has_hit)[0]
        if hit_rays.size > 0:
            idxs = first_idx[hit_rays]
            valid = idxs > 0
            # Rays whose origin (idx == 0) is already off-track get distance 0.0
            hit_dists[hit_rays[~valid]] = 0.0

            if valid.any():
                v_rays = hit_rays[valid]
                v_idxs = idxs[valid]
                m_prev = margins[v_rays, v_idxs - 1]
                m_hit = margins[v_rays, v_idxs]
                denom = m_prev - m_hit
                frac = np.where(denom > 0.0, m_prev / denom, 0.0)
                hit_dists[v_rays] = self._sample_dists[v_idxs - 1] + frac * self.step_size

        end_xs = ox + dx * hit_dists
        end_ys = oy + dy * hit_dists

        self.readings = (hit_dists / self.max_distance).tolist()
        self.hit_points = list(zip(end_xs.tolist(), end_ys.tolist()))
        return self.readings

    def _reading_to_color(self, reading):
        """Maps reading in [0.0, 1.0] from red (close wall) to green (clear road)."""
        r = int(255 * (1.0 - reading) + 60 * reading)
        g = int(60 * (1.0 - reading) + 220 * reading)
        b = int(60 * (1.0 - reading) + 100 * reading)
        return (r, g, b)

    def draw(self, screen, camera, car):
        if not car.alive or not self.hit_points:
            return

        screen_origin = camera.to_screen_coordinates(self.origin)
        for reading, hit_point in zip(self.readings, self.hit_points):
            screen_end = camera.to_screen_coordinates(hit_point)
            color = self._reading_to_color(reading)
            pygame.draw.line(screen, color, screen_origin, screen_end, 1)

            if reading < 1.0:
                pygame.draw.circle(screen, color, screen_end, self.HIT_DOT_RADIUS)
