import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from so101_perception.detection import find_cube, find_drop_box, find_markers
from so101_perception.markers import BOX_ID, CUBE_ID, marker_image

DATA = Path(__file__).parent / "data"
EXPECTED = json.loads((DATA / "expected.json").read_text())
TOLERANCE_PX = 3.0
WIDTH, HEIGHT = 640, 480


def load(name):
    return cv2.cvtColor(cv2.imread(str(DATA / f"{name}.png")), cv2.COLOR_BGR2RGB)


def distance(found, expected):
    return float(np.hypot(found[0] - expected[0], found[1] - expected[1]))


def with_plate(marker_id, size, center, background=None):
    canvas = np.full((HEIGHT, WIDTH, 3), 128, np.uint8) if background is None else background.copy()
    plate = cv2.resize(marker_image(marker_id), (size, size), interpolation=cv2.INTER_NEAREST)
    x, y = (int(round(c)) - size // 2 for c in center)
    canvas[y : y + size, x : x + size] = plate[..., None]
    return canvas


@pytest.mark.parametrize("scene", ["both", "both_other_pose", "cube_only", "dim_light"])
def test_cube_marker_is_found_at_its_projected_pixel(scene):
    found = find_cube(load(scene))
    assert found is not None
    assert distance(found, EXPECTED[scene]["cube"]) < TOLERANCE_PX


@pytest.mark.parametrize("scene", ["both", "both_other_pose", "box_only", "dim_light"])
def test_drop_box_marker_is_found_at_its_projected_pixel(scene):
    found = find_drop_box(load(scene))
    assert found is not None
    assert distance(found, EXPECTED[scene]["box"]) < TOLERANCE_PX


def test_empty_scene_has_no_marker():
    image = load("empty")
    assert find_markers(image) == {}
    assert find_cube(image) is None and find_drop_box(image) is None


def test_missing_drop_box_does_not_hide_the_cube():
    image = load("cube_only")
    assert find_cube(image) is not None
    assert find_drop_box(image) is None


def test_missing_cube_does_not_hide_the_drop_box():
    image = load("box_only")
    assert find_drop_box(image) is not None
    assert find_cube(image) is None


def test_each_marker_is_returned_under_its_own_id():
    found = find_markers(load("both"))
    assert set(found) == {CUBE_ID, BOX_ID}


def test_a_marker_that_is_not_ours_is_ignored():
    image = with_plate(20, 120, (300, 200))
    assert find_cube(image) is None and find_drop_box(image) is None


def test_red_decoys_and_brown_objects_are_not_targets():
    image = np.full((HEIGHT, WIDTH, 3), 128, np.uint8)
    image[100:160, 100:160] = (220, 15, 60)
    image[300:380, 400:480] = (90, 50, 30)
    assert find_markers(image) == {}


def test_marker_center_follows_the_plate_in_the_frame():
    image = with_plate(CUBE_ID, 120, (333, 222))
    assert distance(find_cube(image), (333, 222)) < 1.0


def test_marker_is_found_through_a_color_cast():
    tinted = np.clip(load("both") * np.array([0.8, 0.9, 1.15]), 0, 255).astype(np.uint8)
    assert distance(find_cube(tinted), EXPECTED["both"]["cube"]) < TOLERANCE_PX


def test_marker_covered_by_a_gray_patch_is_lost():
    image = load("cube_only").copy()
    u, v = (int(c) for c in EXPECTED["cube_only"]["cube"])
    image[v - 20 : v + 20, u - 20 : u + 20] = 100
    assert find_cube(image) is None
