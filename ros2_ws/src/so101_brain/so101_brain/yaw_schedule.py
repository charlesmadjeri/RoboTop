from __future__ import annotations

import math

NEUTRAL_ROLL_RAD = 0.0
ROLL_PERIOD_DEG = 90.0


def wrist_roll_for_attempt(attempt: int, step_deg: float, low: float, high: float) -> float:
    if attempt == 0:
        return NEUTRAL_ROLL_RAD
    roll = math.radians((attempt * step_deg) % ROLL_PERIOD_DEG)
    return min(max(roll, low), high)
