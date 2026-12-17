from __future__ import annotations

import math

import numpy as np

from so101_brain.arm_kinematics import ArmKinematics

WRIST_ROLL_INDEX = 4
TILT_TOLERANCE_RAD = 0.6
PAD_OFFSET_M = 0.02
PAD_ITERATIONS = 3


class TargetRefused(ValueError):
    pass


def jaw_direction(kinematics: ArmKinematics, q: list[float]) -> np.ndarray:
    opening = -kinematics.forward(q)[:2, 0]
    return opening / np.linalg.norm(opening)


def solve_target(
    kinematics: ArmKinematics, target: list[float], seed: list[float], tolerance_m: float, upright: bool = False, roll: float | None = None
) -> list[float]:
    aim = list(target)
    q = list(seed)
    for _ in range(PAD_ITERATIONS if upright and roll is not None else 1):
        q = solve_once(kinematics, aim, seed if roll is None else with_wrist_roll(seed, roll), upright)
        if upright and roll is not None:
            aim[:2] = list(np.array(target[:2]) - PAD_OFFSET_M * jaw_direction(kinematics, q))
    error_m = kinematics.error(q, aim)
    if error_m >= tolerance_m:
        raise TargetRefused(f"target unreachable (IK error {error_m * 100.0:.2f} cm)")
    tilt_rad = kinematics.tilt(q)
    if upright and tilt_rad >= TILT_TOLERANCE_RAD:
        raise TargetRefused(f"target {[round(v, 3) for v in target]} needs a tilted gripper ({math.degrees(tilt_rad):.0f} deg)")
    return q


def solve_once(kinematics: ArmKinematics, aim: list[float], seed: list[float], upright: bool) -> list[float]:
    try:
        return kinematics.solve_upright(aim, seed) if upright else kinematics.solve(aim, seed)
    except ValueError as error:
        raise TargetRefused(f"IK failed: {error}") from error


def with_wrist_roll(q: list[float], roll: float) -> list[float]:
    turned = list(q)
    turned[WRIST_ROLL_INDEX] = roll
    return turned
