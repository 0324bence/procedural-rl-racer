from dataclasses import dataclass, field


@dataclass
class TrackConfig:
    half_width: float = 90.0
    curve_amplitude: float = 1.0
    width_variation: float = 0.20
    use_fixed_seed: bool = False
    fixed_seed: int = 42


@dataclass
class SwarmConfig:
    population_size: int = 30


@dataclass
class DebugConfig:
    show_road_frames: bool = False
    show_hitbox: bool = False
    show_sensors: bool = False


@dataclass
class SimConfig:
    track: TrackConfig = field(default_factory=TrackConfig)
    swarm: SwarmConfig = field(default_factory=SwarmConfig)
    debug: DebugConfig = field(default_factory=DebugConfig)
