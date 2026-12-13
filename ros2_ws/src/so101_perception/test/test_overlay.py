import numpy as np

from so101_perception.detector import Detection
from so101_perception.overlay import draw_overlay, status_line

BLANK = np.full((120, 160, 3), 60, np.uint8)
SQUARE = np.array([[50.0, 40.0], [90.0, 40.0], [90.0, 80.0], [50.0, 80.0]])


def test_the_input_image_is_left_untouched():
    before = BLANK.copy()
    draw_overlay(BLANK, Detection((100.0, 60.0), (20.0, 90.0)), {0: SQUARE}, "status")
    assert np.array_equal(BLANK, before)


def test_each_detected_target_and_tag_is_drawn():
    plain = draw_overlay(BLANK, Detection(None, None), {}, "")
    drawn = draw_overlay(BLANK, Detection((100.0, 60.0), (20.0, 90.0)), {0: SQUARE}, "")
    changed = np.any(drawn != plain, axis=2)
    assert changed[50, 110] and changed[90, 30] and changed[40, 70]


def test_a_missing_target_is_not_drawn():
    plain = draw_overlay(BLANK, Detection(None, None), {}, "")
    assert np.array_equal(draw_overlay(BLANK, Detection(None, None), {}, ""), plain)


def test_the_status_line_says_what_the_camera_pose_comes_from():
    assert "not seen" in status_line(False, None)
    assert "no table tag" in status_line(True, None)
    assert "2.5 mm" in status_line(True, 0.0025)
