import time

from test_detection import EXPECTED, TOLERANCE_PX, distance, load

from so101_perception.detector import detect, detect_cube

TIME_BUDGET_S = 0.1


def test_both_markers_give_the_cube_and_the_box_pixels():
    found = detect(load("both"))
    assert distance(found.cube, EXPECTED["both"]["cube"]) < TOLERANCE_PX
    assert distance(found.box, EXPECTED["both"]["box"]) < TOLERANCE_PX


def test_an_empty_scene_has_neither_cube_nor_box():
    found = detect(load("empty"))
    assert found.cube is None and found.box is None


def test_a_target_out_of_view_is_none_and_the_other_is_kept():
    only_cube = detect(load("cube_only"))
    assert only_cube.cube is not None and only_cube.box is None
    only_box = detect(load("box_only"))
    assert only_box.box is not None and only_box.cube is None


def test_the_cube_alone_is_the_cube_of_the_full_detection():
    image = load("both_other_pose")
    assert detect_cube(image) == detect(image).cube


def test_a_frame_is_detected_within_the_time_budget():
    image = load("both")
    detect(image)
    durations = []
    for _ in range(3):
        start = time.perf_counter()
        detect(image)
        durations.append(time.perf_counter() - start)
    assert min(durations) < TIME_BUDGET_S
