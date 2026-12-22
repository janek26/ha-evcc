"""Site consumption including the load points that evcc subtracts from homePower."""

from dataclasses import dataclass
from math import isfinite


def _valid_power(value: object) -> bool:
    return type(value) in (int, float) and isfinite(value)


def total_home_power(data: dict) -> float | None:
    """Return watts from one evcc snapshot. Never count a missing reading as zero."""
    watts = data.get("homePower")
    loadpoints = data.get("loadpoints")
    if not _valid_power(watts) or not isinstance(loadpoints, list):
        return None

    for point in loadpoints:
        if not isinstance(point, dict):
            return None
        if point.get("disabled"):
            continue
        charge_power = point.get("chargePower")
        if not _valid_power(charge_power):
            return None
        watts += charge_power

    return max(0.0, watts)


@dataclass
class HomeEnergy:
    """Integrate the last known load between consecutive valid samples."""

    kwh: float = 0.0
    _watts: float | None = None
    _time: float | None = None

    def sample(self, watts: float | None, now: float, max_gap: float) -> None:
        if self._time is not None and self._watts is not None and watts is not None:
            seconds = now - self._time
            if 0 < seconds <= max_gap:
                self.kwh += self._watts * seconds / 3_600_000
        self._watts = watts
        self._time = now
