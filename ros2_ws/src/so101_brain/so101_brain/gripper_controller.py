from __future__ import annotations

GRIPPER_RANGE_RAD = (-0.174533, 1.74533)
GRIPPER_CLOSED_PCT = 0.0
GRIPPER_OPEN_PCT = 100.0


def gripper_rad_to_pct(rad: float) -> float:
    low, high = GRIPPER_RANGE_RAD
    pct = (float(rad) - low) / (high - low) * 100.0
    return max(GRIPPER_CLOSED_PCT, min(GRIPPER_OPEN_PCT, pct))


class GripperController:
    """Tracks gripper commands, non-blocking settle state, and calibrated grasp checks."""

    def __init__(
        self,
        open_pct: float = GRIPPER_OPEN_PCT,
        closed_pct: float = GRIPPER_CLOSED_PCT,
        grasp_min_rad: float = 0.05,
        grasp_max_rad: float = 0.85,
        settle_tol_rad: float = 0.005,
        settle_ticks: int = 5,
        timeout_ticks: int = 100,
    ):
        self.open_pct = float(open_pct)
        self.closed_pct = float(closed_pct)
        self._grasp_min_rad = float(grasp_min_rad)
        self._grasp_max_rad = float(grasp_max_rad)
        self._settle_tol_rad = float(settle_tol_rad)
        self._settle_ticks = int(settle_ticks)
        self._timeout_ticks = int(timeout_ticks)

        self.current_rad: float | None = None
        self._target_pct: float | None = None
        self._moving = False
        self._settled = True
        self._last_rad: float | None = None
        self._stable_ticks = 0
        self._elapsed_ticks = 0

    @property
    def settled(self) -> bool:
        return self._settled

    def start_command(self, pct: float) -> float:
        clamped = float(max(GRIPPER_CLOSED_PCT, min(GRIPPER_OPEN_PCT, pct)))
        self._target_pct = clamped
        self._moving = True
        self._settled = False
        self._last_rad = self.current_rad
        self._stable_ticks = 0
        self._elapsed_ticks = 0
        return clamped

    def update_settle(self) -> None:
        if not self._moving or self.current_rad is None:
            return
        self._elapsed_ticks += 1
        if self._last_rad is not None and abs(self.current_rad - self._last_rad) <= self._settle_tol_rad:
            self._stable_ticks += 1
        else:
            self._stable_ticks = 0
        self._last_rad = self.current_rad
        if self._stable_ticks >= self._settle_ticks or self._elapsed_ticks >= self._timeout_ticks:
            self._moving = False
            self._settled = True

    def is_object_held(self) -> bool:
        if self.current_rad is None or not self._settled:
            return False
        if self._target_pct is None or self._target_pct > self.closed_pct:
            return False
        return self._grasp_min_rad <= self.current_rad <= self._grasp_max_rad