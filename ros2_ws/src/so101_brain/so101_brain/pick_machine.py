from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

from so101_brain.machine_types import VERIFY_TIMEOUT_S, GoHome, Gripper, Move, Observation, still_there
from so101_brain.object_tracker import Sample


class State(str, Enum):
    IDLE = "IDLE"
    APPROACH = "APPROACH"
    DESCEND = "DESCEND"
    CLOSE = "CLOSE"
    CHECK = "CHECK"
    LIFT = "LIFT"
    VERIFY = "VERIFY"
    OPEN = "OPEN"
    RISE = "RISE"
    WAIT_FRESH = "WAIT_FRESH"
    LIFTED = "LIFTED"
    ERROR = "ERROR"


MOVING_STATES = (State.APPROACH, State.DESCEND, State.LIFT, State.RISE)
FINISHED_STATES = (State.IDLE, State.LIFTED, State.ERROR)


@dataclass(frozen=True)
class PickConfig:
    approach_height_m: float
    grasp_height_m: float
    lift_height_m: float
    retreat_height_m: float
    max_attempts: int
    refresh_timeout_s: float
    move_timeout_s: float
    roll_for_attempt: Callable[[int], float]


class PickMachine:
    def __init__(self, config: PickConfig):
        self._config = config
        self.state = State.IDLE
        self.reason = ""
        self.attempt = 0
        self._cube: tuple[float, float] = (0.0, 0.0)
        self._roll = 0.0
        self._since_s = 0.0

    @property
    def running(self) -> bool:
        return self.state not in FINISHED_STATES

    @property
    def roll(self) -> float:
        return self._roll

    def start(self, obs: Observation) -> list[Move | Gripper]:
        self.attempt = 0
        self.reason = ""
        if obs.cube is None:
            return self._fail("object_stale" if obs.ever_seen else "object_missing")
        return self._approach(obs, obs.cube)

    @property
    def picked(self) -> tuple[float, float]:
        return self._cube

    def retry(self, obs: Observation) -> list[Move | Gripper]:
        if obs.cube is None:
            return self._fail("object_not_refreshed")
        if self.attempt + 1 >= self._config.max_attempts:
            return self._fail("grasp_retries_exhausted")
        self.attempt += 1
        return self._approach(obs, obs.cube)

    def reset(self) -> None:
        self.state = State.IDLE
        self.reason = ""

    def move_refused(self) -> None:
        self._fail("ik_unreachable")

    def step(self, obs: Observation) -> list[Move | Gripper]:
        if not self.running:
            return []
        if self.state in MOVING_STATES and obs.now_s - self._since_s > self._config.move_timeout_s:
            return self._fail("move_timeout")
        handler = getattr(self, f"_on_{self.state.value.lower()}")
        return handler(obs)

    def _fail(self, reason: str) -> list[Move | Gripper]:
        self.state = State.ERROR
        self.reason = reason
        return []

    def _enter(self, state: State, obs: Observation) -> None:
        self.state = state
        self._since_s = obs.now_s

    def _move(self, height_m: float) -> Move:
        return Move((self._cube[0], self._cube[1], height_m), self._roll)

    def _approach(self, obs: Observation, cube: Sample) -> list[Move | Gripper]:
        self._cube = (cube.xyz[0], cube.xyz[1])
        self._roll = self._config.roll_for_attempt(self.attempt)
        self._enter(State.APPROACH, obs)
        return [Gripper(open=True), self._move(self._config.approach_height_m)]

    def _on_approach(self, obs: Observation) -> list[Move | Gripper]:
        if not (obs.arrived and obs.gripper_settled):
            return []
        self._enter(State.DESCEND, obs)
        return [self._move(self._config.grasp_height_m)]

    def _on_descend(self, obs: Observation) -> list[Move | Gripper]:
        if not obs.arrived:
            return []
        self._enter(State.CLOSE, obs)
        return [Gripper(open=False)]

    def _on_close(self, obs: Observation) -> list[Move | Gripper]:
        if obs.gripper_settled:
            self._enter(State.CHECK, obs)
        return []

    def _on_check(self, obs: Observation) -> list[Move | Gripper]:
        if not obs.held:
            return self._miss(obs)
        self._enter(State.LIFT, obs)
        return [self._move(self._config.lift_height_m)]

    def _on_lift(self, obs: Observation) -> list[Move | Gripper]:
        if not obs.arrived:
            return []
        if not obs.held:
            return self._miss(obs)
        self._enter(State.VERIFY, obs)
        return []

    def _on_verify(self, obs: Observation) -> list[Move | Gripper]:
        fresh = obs.cube is not None and obs.cube.stamp_s > self._since_s
        if not fresh and obs.now_s - self._since_s < VERIFY_TIMEOUT_S:
            return []
        if fresh and still_there(obs.cube, self._cube):
            return self._miss(obs)
        self.state = State.LIFTED
        return []

    def _miss(self, obs: Observation) -> list[Move | Gripper]:
        if self.attempt + 1 >= self._config.max_attempts:
            return self._fail("grasp_retries_exhausted")
        self._enter(State.OPEN, obs)
        return [Gripper(open=True)]

    def _on_open(self, obs: Observation) -> list[Move | Gripper]:
        if not obs.gripper_settled:
            return []
        self._enter(State.RISE, obs)
        return [self._move(self._config.retreat_height_m)]

    def _on_rise(self, obs: Observation) -> list[Move | Gripper]:
        if obs.arrived:
            self._enter(State.WAIT_FRESH, obs)
        return []

    def _on_wait_fresh(self, obs: Observation) -> list[Move | Gripper]:
        if obs.cube is not None and obs.cube.stamp_s > self._since_s:
            self.attempt += 1
            return self._approach(obs, obs.cube)
        if obs.now_s - self._since_s > self._config.refresh_timeout_s:
            return self._fail("object_not_refreshed")
        return []
