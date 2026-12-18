from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from so101_brain.machine_types import GoHome, Gripper, Move, Observation, still_there


class PlaceState(str, Enum):
    IDLE = "IDLE"
    TRANSPORT = "TRANSPORT"
    VERIFY_CARRY = "VERIFY_CARRY"
    DESCEND_BOX = "DESCEND_BOX"
    RELEASE = "RELEASE"
    ASCEND = "ASCEND"
    HOMING = "HOMING"
    DONE = "DONE"
    ERROR = "ERROR"


LEFT_BEHIND = "cube_left_behind"
CARRY_TIMEOUT_S = 3.0
MOVING_STATES = (PlaceState.TRANSPORT, PlaceState.DESCEND_BOX, PlaceState.ASCEND, PlaceState.HOMING)
FINISHED_STATES = (PlaceState.IDLE, PlaceState.DONE, PlaceState.ERROR)


@dataclass(frozen=True)
class PlaceConfig:
    hover_height_m: float
    drop_descent_m: float
    move_timeout_s: float


class PlaceMachine:
    def __init__(self, config: PlaceConfig):
        self._config = config
        self.state = PlaceState.IDLE
        self.reason = ""
        self._box: tuple[float, float] = (0.0, 0.0)
        self._roll = 0.0
        self._picked: tuple[float, float] = (0.0, 0.0)
        self._since_s = 0.0

    @property
    def running(self) -> bool:
        return self.state not in FINISHED_STATES

    def reset(self) -> None:
        self.state = PlaceState.IDLE
        self.reason = ""

    def start(self, obs: Observation, roll: float, picked: tuple[float, float]) -> list[Move | Gripper | GoHome]:
        self.reason = ""
        self._picked = picked
        if obs.box is None:
            return self._fail("box_stale" if obs.box_seen else "box_missing")
        self._box = (obs.box.xyz[0], obs.box.xyz[1])
        self._roll = roll
        self._enter(PlaceState.TRANSPORT, obs)
        return [self._move(self._config.hover_height_m)]

    def move_refused(self) -> None:
        self._fail("ik_unreachable")

    def home_refused(self) -> None:
        self._fail("homing_refused")

    def step(self, obs: Observation) -> list[Move | Gripper | GoHome]:
        if not self.running:
            return []
        if self.state in MOVING_STATES and obs.now_s - self._since_s > self._config.move_timeout_s:
            return self._fail("move_timeout")
        return getattr(self, f"_on_{self.state.value.lower()}")(obs)

    def _fail(self, reason: str) -> list[Move | Gripper | GoHome]:
        self.state = PlaceState.ERROR
        self.reason = reason
        return []

    def _enter(self, state: PlaceState, obs: Observation) -> None:
        self.state = state
        self._since_s = obs.now_s

    def _move(self, height_m: float) -> Move:
        return Move((self._box[0], self._box[1], height_m), self._roll)

    def _on_transport(self, obs: Observation) -> list[Move | Gripper | GoHome]:
        if not obs.arrived:
            return []
        self._enter(PlaceState.VERIFY_CARRY, obs)
        return []

    def _on_verify_carry(self, obs: Observation) -> list[Move | Gripper | GoHome]:
        fresh = obs.cube is not None and obs.cube.stamp_s > self._since_s
        if not fresh and obs.now_s - self._since_s < CARRY_TIMEOUT_S:
            return []
        if fresh and still_there(obs.cube, self._picked):
            return self._fail(LEFT_BEHIND)
        self._enter(PlaceState.DESCEND_BOX, obs)
        return [self._move(self._config.hover_height_m - self._config.drop_descent_m)]

    def _on_descend_box(self, obs: Observation) -> list[Move | Gripper | GoHome]:
        if not obs.arrived:
            return []
        self._enter(PlaceState.RELEASE, obs)
        return [Gripper(open=True)]

    def _on_release(self, obs: Observation) -> list[Move | Gripper | GoHome]:
        if not obs.gripper_settled:
            return []
        self._enter(PlaceState.ASCEND, obs)
        return [self._move(self._config.hover_height_m)]

    def _on_ascend(self, obs: Observation) -> list[Move | Gripper | GoHome]:
        if not obs.arrived:
            return []
        self._enter(PlaceState.HOMING, obs)
        return [GoHome()]

    def _on_homing(self, obs: Observation) -> list[Move | Gripper | GoHome]:
        if obs.at_homing:
            self.state = PlaceState.DONE
        return []
