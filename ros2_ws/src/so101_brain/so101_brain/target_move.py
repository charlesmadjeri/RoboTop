from __future__ import annotations

from so101_brain.arm_kinematics import ArmKinematics

WRIST_ROLL_INDEX = 4


class TargetRefused(ValueError):
    pass


def solve_target(kinematics: ArmKinematics, target: list[float], seed: list[float], tolerance_m: float) -> list[float]:
    try:
        q = kinematics.solve(target, seed)
    except ValueError as error:
        raise TargetRefused(f"IK failed: {error}") from error
    error_m = kinematics.error(q, target)
    if error_m >= tolerance_m:
        raise TargetRefused(f"target unreachable (IK error {error_m * 100.0:.2f} cm)")
    return q


def with_wrist_roll(q: list[float], roll: float) -> list[float]:
    turned = list(q)
    turned[WRIST_ROLL_INDEX] = roll
    return turned
