from __future__ import annotations

from so101_brain.pick_machine import GoHome, Gripper


class Recovery:
    def __init__(self, timeout_s: float):
        self._timeout_s = timeout_s
        self._since_s = 0.0
        self.running = False
        self.reason = ""
        self.timed_out = False

    def begin(self, reason: str, now_s: float) -> list[GoHome | Gripper]:
        self.running = True
        self.timed_out = False
        self.reason = reason
        self._since_s = now_s
        return [GoHome(), Gripper(open=True)]

    def step(self, at_homing: bool, now_s: float) -> None:
        if not self.running:
            return
        self.timed_out = not at_homing and now_s - self._since_s > self._timeout_s
        if at_homing or self.timed_out:
            self.running = False

    def home_refused(self) -> None:
        self.running = False

    def move_refused(self) -> None:
        self.running = False

    def reset(self) -> None:
        self.running = False
        self.reason = ""
