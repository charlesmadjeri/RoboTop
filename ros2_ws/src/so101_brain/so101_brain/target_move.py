from __future__ import annotations

import math

from so101_brain.arm_kinematics import ArmKinematics

WRIST_ROLL_INDEX = 4
TILT_TOLERANCE_RAD = 0.6


class TargetRefused(ValueError):
    pass


def solve_target(
    kinematics: ArmKinematics, target: list[float], seed: list[float], tolerance_m: float, upright: bool = False, roll: float | None = None
) -> list[float]:
    start = seed if roll is None else with_wrist_roll(seed, roll)
    try:
        q = kinematics.solve_upright(target, start) if upright else kinematics.solve(target, start)
    except ValueError as error:
        raise TargetRefused(f"IK failed: {error}") from error
    error_m = kinematics.error(q, target)
    if error_m >= tolerance_m:
        raise TargetRefused(f"target unreachable (IK error {error_m * 100.0:.2f} cm)")
    tilt_rad = kinematics.tilt(q)
    if upright and tilt_rad >= TILT_TOLERANCE_RAD:
        raise TargetRefused(f"target {[round(v, 3) for v in target]} needs a tilted gripper ({math.degrees(tilt_rad):.0f} deg)")
    return q


def with_wrist_roll(q: list[float], roll: float) -> list[float]:
    turned = list(q)
    turned[WRIST_ROLL_INDEX] = roll
    return turned
