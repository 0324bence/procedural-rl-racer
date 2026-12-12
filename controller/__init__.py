import importlib
import pkgutil

from .base import CarController
from .human import HumanController
from .params import BoolParam, NumberParam, ParamSpec, SliderParam

_SKIP_MODULES = {"base", "params"}


def discover_controllers() -> dict[str, type[CarController]]:
    """Auto-imports all controller modules in this package and returns the registry."""
    for _, module_name, is_pkg in pkgutil.iter_modules(__path__):
        if is_pkg or module_name.startswith("_") or module_name in _SKIP_MODULES:
            continue
        importlib.import_module(f"{__name__}.{module_name}")
    return CarController.get_registered()


# Populate registry automatically on package import
discover_controllers()

__all__ = [
    "CarController",
    "HumanController",
    "ParamSpec",
    "SliderParam",
    "NumberParam",
    "BoolParam",
    "discover_controllers",
]
