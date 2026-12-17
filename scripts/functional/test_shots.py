import numpy as np
from shots import SETTLE_S, Shots


class Recorder:
    def __init__(self):
        self.paths = []

    def __call__(self, _display, path):
        self.paths.append(path.name)


def build(tmp_path):
    grab, now = Recorder(), [0.0]
    return Shots(":9", tmp_path, grab=grab, clock=lambda: now[0]), grab, now


def test_a_state_is_grabbed_once_after_it_has_lasted_long_enough(tmp_path):
    shots, grab, now = build(tmp_path)
    shots.at("DESCEND")
    assert grab.paths == []
    now[0] = SETTLE_S
    shots.at("DESCEND")
    shots.at("DESCEND")
    assert grab.paths == ["rviz_pick_descend.png"]


def test_a_state_that_is_not_wanted_is_never_grabbed(tmp_path):
    shots, grab, now = build(tmp_path)
    shots.at("CLOSE")
    now[0] = 100.0
    shots.at("CLOSE")
    shots.at("ERROR:move_timeout")
    assert grab.paths == []


def test_the_end_saves_rviz_and_the_camera_frame_then_nothing_more_is_grabbed(tmp_path):
    shots, grab, now = build(tmp_path)
    shots.finish(np.zeros((4, 4, 3), np.uint8))
    assert grab.paths == ["rviz_pick_end.png"]
    assert (tmp_path / "camera_pick_end.png").is_file()
    now[0] = 100.0
    shots.at("APPROACH")
    shots.at("APPROACH")
    shots.finish(np.zeros((4, 4, 3), np.uint8))
    assert grab.paths == ["rviz_pick_end.png"]
