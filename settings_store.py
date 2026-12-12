from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from config import SimConfig
from controller import CarController

DEFAULT_SETTINGS_PATH = Path(__file__).resolve().parent / "settings.json"


class SettingsStore:
    """Handles optional JSON persistence for SimConfig and per-controller settings."""

    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path is not None else DEFAULT_SETTINGS_PATH

    def save(self, config: SimConfig, registry: dict[str, type[CarController]]) -> None:
        """Writes all simulation settings, selected controller, and per-controller params to JSON."""
        controller_settings: dict[str, dict[str, Any]] = {}
        for key, cls in registry.items():
            current = config.controller.get_settings(cls)
            controller_settings[key] = {
                param.key: param.coerce(current.get(param.key, param.default))
                for param in cls.PARAMS
            }

        payload = {
            "track": asdict(config.track),
            "swarm": asdict(config.swarm),
            "debug": asdict(config.debug),
            "controller": {
                "selected_key": config.controller.selected_key,
                "settings_by_key": controller_settings,
            },
        }

        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self, config: SimConfig, registry: dict[str, type[CarController]]) -> bool:
        """Loads saved settings into config with safe fallbacks for missing or invalid entries."""
        # Always initialize default entries for every registered controller
        for cls in registry.values():
            config.controller.get_settings(cls)

        if not self.path.exists():
            self._ensure_valid_selected_key(config, registry)
            return False

        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self._ensure_valid_selected_key(config, registry)
            return False

        if not isinstance(data, dict):
            self._ensure_valid_selected_key(config, registry)
            return False

        self._load_track(config, data.get("track"))
        self._load_swarm(config, data.get("swarm"))
        self._load_debug(config, data.get("debug"))
        self._load_controller(config, data.get("controller"), registry)
        self._ensure_valid_selected_key(config, registry)
        return True

    def _ensure_valid_selected_key(self, config: SimConfig, registry: dict[str, type[CarController]]) -> None:
        if registry and config.controller.selected_key not in registry:
            config.controller.selected_key = next(iter(registry))

    def _load_track(self, config: SimConfig, raw: Any) -> None:
        if not isinstance(raw, dict):
            return
        t = config.track
        if "half_width" in raw:
            try:
                t.half_width = max(55.0, min(150.0, float(raw["half_width"])))
            except (TypeError, ValueError):
                pass
        if "curve_amplitude" in raw:
            try:
                t.curve_amplitude = max(0.0, min(1.5, float(raw["curve_amplitude"])))
            except (TypeError, ValueError):
                pass
        if "width_variation" in raw:
            try:
                t.width_variation = max(0.0, min(0.40, float(raw["width_variation"])))
            except (TypeError, ValueError):
                pass
        if "use_fixed_seed" in raw:
            t.use_fixed_seed = bool(raw["use_fixed_seed"])
        if "fixed_seed" in raw:
            try:
                t.fixed_seed = int(raw["fixed_seed"])
            except (TypeError, ValueError):
                pass

    def _load_swarm(self, config: SimConfig, raw: Any) -> None:
        if not isinstance(raw, dict):
            return
        if "population_size" in raw:
            try:
                config.swarm.population_size = max(1, min(100, int(raw["population_size"])))
            except (TypeError, ValueError):
                pass
        if "player_plays" in raw:
            config.swarm.player_plays = bool(raw["player_plays"])

    def _load_debug(self, config: SimConfig, raw: Any) -> None:
        if not isinstance(raw, dict):
            return
        d = config.debug
        if "show_road_frames" in raw:
            d.show_road_frames = bool(raw["show_road_frames"])
        if "show_hitbox" in raw:
            d.show_hitbox = bool(raw["show_hitbox"])
        if "show_sensors" in raw:
            d.show_sensors = bool(raw["show_sensors"])

    def _load_controller(
        self,
        config: SimConfig,
        raw: Any,
        registry: dict[str, type[CarController]],
    ) -> None:
        if not isinstance(raw, dict):
            return

        selected = raw.get("selected_key")
        if isinstance(selected, str) and selected in registry:
            config.controller.selected_key = selected

        saved_by_key = raw.get("settings_by_key")
        if not isinstance(saved_by_key, dict):
            return

        for key, cls in registry.items():
            saved_params = saved_by_key.get(key)
            if not isinstance(saved_params, dict):
                continue
            target = config.controller.get_settings(cls)
            for param in cls.PARAMS:
                if param.key in saved_params:
                    try:
                        target[param.key] = param.coerce(saved_params[param.key])
                    except (TypeError, ValueError):
                        pass
