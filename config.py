from dataclasses import dataclass, field
from typing import Any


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
    player_plays: bool = False


@dataclass
class ControllerConfig:
    selected_key: str = "test"
    settings_by_key: dict[str, dict[str, Any]] = field(default_factory=dict)

    def get_settings(self, controller_cls) -> dict[str, Any]:
        """Returns the mutable settings dict for controller_cls, filling missing defaults."""
        defaults = controller_cls.default_settings()
        stored = self.settings_by_key.setdefault(controller_cls.KEY, {})
        for key, value in defaults.items():
            stored.setdefault(key, value)
        return stored


@dataclass
class DebugConfig:
    show_road_frames: bool = False
    show_hitbox: bool = False
    show_sensors: bool = False


@dataclass
class SimConfig:
    track: TrackConfig = field(default_factory=TrackConfig)
    swarm: SwarmConfig = field(default_factory=SwarmConfig)
    controller: ControllerConfig = field(default_factory=ControllerConfig)
    debug: DebugConfig = field(default_factory=DebugConfig)

    def reset_to_defaults(self, registry: dict[str, type] | None = None):
        """Resets all sub-configs in place so existing references stay synchronized."""
        default_track = TrackConfig()
        self.track.half_width = default_track.half_width
        self.track.curve_amplitude = default_track.curve_amplitude
        self.track.width_variation = default_track.width_variation
        self.track.use_fixed_seed = default_track.use_fixed_seed
        self.track.fixed_seed = default_track.fixed_seed

        default_swarm = SwarmConfig()
        self.swarm.population_size = default_swarm.population_size
        self.swarm.player_plays = default_swarm.player_plays

        default_debug = DebugConfig()
        self.debug.show_road_frames = default_debug.show_road_frames
        self.debug.show_hitbox = default_debug.show_hitbox
        self.debug.show_sensors = default_debug.show_sensors

        default_ctrl = ControllerConfig()
        if registry and default_ctrl.selected_key not in registry:
            self.controller.selected_key = next(iter(registry))
        else:
            self.controller.selected_key = default_ctrl.selected_key

        self.controller.settings_by_key.clear()
        if registry:
            for key, cls in registry.items():
                self.controller.settings_by_key[key] = cls.default_settings()

