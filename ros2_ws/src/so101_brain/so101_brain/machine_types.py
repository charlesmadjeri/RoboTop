from __future__ import annotations

import math
from dataclasses import dataclass

from so101_brain.object_tracker import Sample

ON_TABLE_RADIUS_M = 0.02
VERIFY_TIMEOUT_S = 1.0


@dataclass(frozen=True)
class Move:
    xyz: tuple[float, float, float]
    roll: float


@dataclass(frozen=True)
class Gripper:
    open: bool


@dataclass(frozen=True)
class GoHome:
    pass


@dataclass(frozen=True)
class Observation:
    now_s: float
    cube: Sample | None
    ever_seen: bool
    arrived: bool
    gripper_settled: bool
    held: bool
    box: Sample | None = None
    box_seen: bool = False
    at_homing: bool = False


def still_there(cube: Sample, xy: tuple[float, float]) -> bool:
    return math.hypot(cube.xyz[0] - xy[0], cube.xyz[1] - xy[1]) < ON_TABLE_RADIUS_M
