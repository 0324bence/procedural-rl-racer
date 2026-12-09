from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ParamSpec:
    """Declarative description of a single controller parameter."""
    key: str
    label: str
    default: Any


@dataclass(frozen=True)
class SliderParam(ParamSpec):
    """Numeric range parameter rendered as a horizontal slider."""
    min_val: float = 0.0
    max_val: float = 1.0
    step: float = 0.01
    fmt: str = "{:.2f}"
    is_int: bool = False

    def coerce(self, value: Any) -> int | float:
        num = float(value)
        num = max(self.min_val, min(self.max_val, num))
        if self.step > 0:
            steps = round((num - self.min_val) / self.step)
            num = self.min_val + steps * self.step
            num = max(self.min_val, min(self.max_val, num))
        if self.is_int:
            return int(round(num))
        return round(num, 6)

    def format_value(self, value: Any) -> str:
        val = self.coerce(value)
        return self.fmt.format(val)


@dataclass(frozen=True)
class NumberParam(ParamSpec):
    """Numeric parameter rendered as a direct value input box."""
    min_val: float | None = None
    max_val: float | None = None
    value_type: type = float

    def coerce(self, value: Any) -> int | float:
        num = self.value_type(value)
        if self.min_val is not None:
            num = max(self.value_type(self.min_val), num)
        if self.max_val is not None:
            num = min(self.value_type(self.max_val), num)
        return num


@dataclass(frozen=True)
class BoolParam(ParamSpec):
    """Boolean parameter rendered as a checkbox."""
    default: bool = False

    def coerce(self, value: Any) -> bool:
        return bool(value)
