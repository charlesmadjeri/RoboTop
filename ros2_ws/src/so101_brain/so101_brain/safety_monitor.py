from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ErrorReason(str, Enum):
    CUBE_NOT_SEEN = "cube not seen or too old"
    DROP_BOX_NOT_SEEN = "drop box not seen or too old"
    IK_UNREACHABLE = "IK unreachable"
    FK_ERROR_TOO_HIGH = "FK error above 1 cm"
    MOTION_TIMEOUT = "motion timeout"
    GRASP_RETRIES_EXHAUSTED = "10 grasp retries limit used up"
    OVER_TEMPERATURE = "motor temperature above limit"
    TEMP_TOPIC_TIMEOUT = "temperature topic silent on real arm"


@dataclass(frozen=True)
class SafetyStatus:
    emergency_stop: bool
    reason: str = ""
    disable_torque: bool = False


class SafetyMonitor:
    """Watches motor temperatures and topic freshness, independent of the state machine."""

    def __init__(
        self,
        max_temp_c: float = 60.0,
        temp_timeout_s: float = 2.0,
        is_simulation: bool = True,
    ):
        self.max_temp_c = float(max_temp_c)
        self.temp_timeout_s = float(temp_timeout_s)
        self.is_simulation = bool(is_simulation)

        self._last_temp_time_s: float | None = None
        self._emergency_stop = False
        self._reason = ""

    @property
    def emergency_stop(self) -> bool:
        return self._emergency_stop

    @property
    def reason(self) -> str:
        return self._reason

    def _trigger_estop(self, reason: str) -> SafetyStatus:
        if not self._emergency_stop:
            self._emergency_stop = True
            self._reason = reason
            return SafetyStatus(emergency_stop=True, reason=reason, disable_torque=True)
        return SafetyStatus(emergency_stop=True, reason=self._reason, disable_torque=False)

    def update_temperatures(self, temps_c: dict[str, float] | list[float], now_s: float) -> SafetyStatus:
        """Call on every temperature message. Returns disable_torque=True on first fault."""
        self._last_temp_time_s = float(now_s)
        if self._emergency_stop:
            return SafetyStatus(emergency_stop=True, reason=self._reason, disable_torque=False)

        items = temps_c.items() if isinstance(temps_c, dict) else enumerate(temps_c)
        for motor, temp in items:
            if float(temp) > self.max_temp_c:
                msg = f"{ErrorReason.OVER_TEMPERATURE.value}: {motor}={float(temp):.1f}C > {self.max_temp_c:.1f}C"
                return self._trigger_estop(msg)

        return SafetyStatus(emergency_stop=False)

    def check_timeout(self, now_s: float, start_time_s: float = 0.0) -> SafetyStatus:
        """Call periodically (also while idle). Triggers e-stop only on real arm."""
        if self._emergency_stop:
            return SafetyStatus(emergency_stop=True, reason=self._reason, disable_torque=False)
        if self.is_simulation:
            return SafetyStatus(emergency_stop=False)

        ref_time = self._last_temp_time_s if self._last_temp_time_s is not None else float(start_time_s)
        if float(now_s) - ref_time > self.temp_timeout_s:
            msg = f"{ErrorReason.TEMP_TOPIC_TIMEOUT.value} ({float(now_s) - ref_time:.1f}s > {self.temp_timeout_s:.1f}s)"
            return self._trigger_estop(msg)

        return SafetyStatus(emergency_stop=False)