import math
import random
import numpy as np

from camera import Camera
from config import DebugConfig, TrackConfig
from road import RoadSegment


class Track:
    SEGMENT_HEIGHT = 10
    STRAIGHT_START_LENGTH = 150
    MAX_SLOPE = 1.75            # ~60 degrees max road angle (inside car's +/-65 deg limit)

    def __init__(self, start_x, start_y, track_config: TrackConfig = None):
        self.start_x = start_x
        self.start_y = start_y
        self.half_width = 0.0
        self.curve_amplitude = 0.0
        self.width_variation = 0.0
        self.seed = None
        self.waves = []
        self.width_wave = (0.0, 0.0)
        self.segments = []

        self.reset(track_config or TrackConfig())

    def reset(self, track_config: TrackConfig = None):
        """Snapshots track settings from TrackConfig and rebuilds the track."""
        if track_config is not None:
            self.half_width = track_config.half_width
            self.curve_amplitude = track_config.curve_amplitude
            self.width_variation = track_config.width_variation
            self.seed = (
                track_config.fixed_seed
                if track_config.use_fixed_seed
                else random.randint(0, 999999)
            )
        else:
            self.seed = random.randint(0, 999999)

        rng = random.Random(self.seed)

        # Layered cosine waves: (signed_amplitude, frequency)
        # Using (1 - cos(f * dist)) guarantees offset = 0 AND slope = 0 at dist = 0,
        # so the first turn always eases smoothly out of the starting straight with no overshoot.
        raw_waves = [
            (rng.choice([-1, 1]) * rng.uniform(220, 340), rng.uniform(0.0018, 0.0025)),
            (rng.choice([-1, 1]) * rng.uniform(110, 180), rng.uniform(0.0036, 0.0050)),
            (rng.choice([-1, 1]) * rng.uniform(45, 75),   rng.uniform(0.0065, 0.0085)),
        ]

        # Cap worst-case combined slope so curves stay tight and fun without exceeding car limits
        max_possible_slope = sum(abs(a) * f for a, f in raw_waves)
        scale = min(1.0, self.MAX_SLOPE / max_possible_slope) if max_possible_slope > 0 else 1.0
        self.waves = [(a * scale, f) for a, f in raw_waves]

        # Slow width wave: (frequency, phase)
        # Starts at sin(0) = 0 (normal width) and oscillates smoothly within +/- width_variation
        self.width_wave = (rng.uniform(0.0012, 0.0024), rng.choice([-1, 1]))

        self.segments = [self._create_segment(self.start_y, True)]

    def _create_segment(self, bottom_y, has_mid_line):
        top_y = bottom_y - self.SEGMENT_HEIGHT
        bottom_mid_x = self.get_center_x(bottom_y)
        top_mid_x = self.get_center_x(top_y)
        bottom_half_width = self.get_half_width_at(bottom_y)
        top_half_width = self.get_half_width_at(top_y)

        return RoadSegment(
            bottom_half_width,
            top_half_width,
            bottom_mid_x,
            top_mid_x,
            bottom_y,
            self.SEGMENT_HEIGHT,
            has_mid_line,
        )

    def update(self, camera: Camera, screen_height, keep_below_y=None):
        cull_y = keep_below_y if keep_below_y is not None else camera.get_world_y(screen_height)

        while camera.get_screen_y(self.segments[-1].bottom_y) > 0 - self.SEGMENT_HEIGHT * 5:
            next_bottom_y = self.segments[-1].bottom_y - self.SEGMENT_HEIGHT
            self.segments.append(
                self._create_segment(next_bottom_y, not self.segments[-1].has_mid_line)
            )

        while self.segments and self.segments[0].bottom_y - self.SEGMENT_HEIGHT > cull_y + self.SEGMENT_HEIGHT * 5:
            self.segments.pop(0)

    def get_center_x(self, world_y):
        """Returns the road center X at any world_y using smooth layered curves."""
        dist = (self.start_y - self.STRAIGHT_START_LENGTH) - world_y
        if dist <= 0:
            return self.start_x

        offset = 0.0
        for amplitude, frequency in self.waves:
            offset += amplitude * (1 - math.cos(frequency * dist))

        return self.start_x + self.curve_amplitude * offset

    def get_slope(self, world_y):
        """Returns the exact horizontal slope dx/dy of the road centerline at world_y."""
        dist = (self.start_y - self.STRAIGHT_START_LENGTH) - world_y
        if dist <= 0:
            return 0.0

        # d/d(dist) [A * (1 - cos(f * dist))] = A * f * sin(f * dist); dx/dy = -dx/d(dist)
        dx_ddist = 0.0
        for amplitude, frequency in self.waves:
            dx_ddist += amplitude * frequency * math.sin(frequency * dist)

        return -self.curve_amplitude * dx_ddist

    def get_perpendicular_half_width(self, world_y):
        """Returns the controlled true road half-width at world_y (fluctuates smoothly after the first turn)."""
        # Keep full width through the start and first turn, then smoothly ease into +/- width_variation
        dist_w = (self.start_y - self.STRAIGHT_START_LENGTH - 250) - world_y
        if dist_w <= 0:
            return self.half_width

        width_freq, sign = self.width_wave
        wave_val = math.sin(width_freq * dist_w) * sign
        return self.half_width * (1.0 + self.width_variation * wave_val)

    def get_half_width_at(self, world_y):
        """Compensates horizontal slice width by sqrt(1 + slope^2) so perpendicular road width stays controlled."""
        slope = self.get_slope(world_y)
        perp_half_width = self.get_perpendicular_half_width(world_y)
        return perp_half_width * math.sqrt(1 + slope * slope)

    def is_off_track(self, x, y):
        """Returns True if the world point (x, y) lies outside the road boundaries."""
        center_x = self.get_center_x(y)
        return abs(x - center_x) > self.get_half_width_at(y)

    def get_margins_array(self, xs, ys):
        """Vectorized signed road margin (half_width - |x - center_x|): >= 0 inside road, < 0 off-track."""
        dist = np.maximum(0.0, (self.start_y - self.STRAIGHT_START_LENGTH) - ys)

        offset = np.zeros_like(dist, dtype=np.float64)
        dx_ddist = np.zeros_like(dist, dtype=np.float64)
        for amplitude, frequency in self.waves:
            angle = frequency * dist
            offset += amplitude * (1.0 - np.cos(angle))
            dx_ddist += amplitude * frequency * np.sin(angle)

        center_x = self.start_x + self.curve_amplitude * offset
        slope = -self.curve_amplitude * dx_ddist

        dist_w = np.maximum(0.0, (self.start_y - self.STRAIGHT_START_LENGTH - 250) - ys)
        width_freq, sign = self.width_wave
        perp_half_width = self.half_width * (1.0 + self.width_variation * np.sin(width_freq * dist_w) * sign)
        half_width = perp_half_width * np.sqrt(1.0 + slope * slope)

        return half_width - np.abs(xs - center_x)

    def is_off_track_array(self, xs, ys):
        """Vectorized off-track check for NumPy arrays of world (xs, ys) coordinates."""
        return self.get_margins_array(xs, ys) < 0.0

    def draw(self, screen, camera:Camera, debug_config: DebugConfig = None):
        show_frame = debug_config.show_road_frames if debug_config is not None else False
        for road in self.segments:
            if not camera.get_screen_y(road.bottom_y) > screen.get_height() + self.SEGMENT_HEIGHT * 5 and not camera.get_screen_y(road.bottom_y) < 0:
                road.draw(screen, camera, show_frame=show_frame)
