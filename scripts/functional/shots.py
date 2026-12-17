import time
from pathlib import Path

import images
import screens

WANTED = {"APPROACH": "approach", "DESCEND": "descend"}
SETTLE_S = 1.5


class Shots:
    def __init__(self, display, out, grab=screens.grab, clock=time.monotonic):
        self._display = display
        self._out = Path(out)
        self._grab = grab
        self._clock = clock
        self._first_seen = {}
        self._taken = set()
        self.active = True

    def _rviz(self, name):
        self._grab(self._display, self._out / f"rviz_pick_{name}.png")

    def at(self, label):
        name = WANTED.get(label.split(":")[0])
        if not self.active or name is None or name in self._taken:
            return
        first_seen = self._first_seen.setdefault(name, self._clock())
        if self._clock() - first_seen >= SETTLE_S:
            self._rviz(name)
            self._taken.add(name)

    def finish(self, camera_frame):
        if not self.active:
            return
        self.active = False
        self._rviz("end")
        images.save_rgb(camera_frame, self._out / "camera_pick_end.png")
