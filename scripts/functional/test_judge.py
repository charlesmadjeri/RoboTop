import judge


BOX = (0.5, -0.2, 0.0)
HALF_WIDTH = 0.1
MAX_HEIGHT = 0.05
HOME = {"shoulder": 0.0, "elbow": 1.2}


def test_cube_inside_footprint_and_low_is_in_box():
    assert judge.cube_in_box((0.52, -0.21, 0.01), BOX, HALF_WIDTH, MAX_HEIGHT)


def test_cube_beside_box_on_x_side_is_not_in_box():
    assert not judge.cube_in_box((0.7, -0.2, 0.01), BOX, HALF_WIDTH, MAX_HEIGHT)


def test_cube_beside_box_on_y_side_is_not_in_box():
    assert not judge.cube_in_box((0.5, 0.1, 0.01), BOX, HALF_WIDTH, MAX_HEIGHT)


def test_cube_held_above_max_height_over_box_is_not_in_box():
    assert not judge.cube_in_box((0.5, -0.2, 0.2), BOX, HALF_WIDTH, MAX_HEIGHT)


def test_cube_exactly_on_limits_is_in_box():
    assert judge.cube_in_box((0.25, -0.25, 0.5), (0.0, 0.0, 0.0), 0.25, 0.5)


def test_box_away_from_origin_still_detects_cube():
    far_box = (-1.3, 2.4, 0.0)
    assert judge.cube_in_box((-1.25, 2.35, 0.0), far_box, HALF_WIDTH, MAX_HEIGHT)
    assert not judge.cube_in_box((0.0, 0.0, 0.0), far_box, HALF_WIDTH, MAX_HEIGHT)


def test_arm_within_tolerance_of_home_is_home():
    joints = {"shoulder": 0.01, "elbow": 1.19}
    assert judge.arm_home(joints, HOME, 0.02)


def test_one_joint_outside_tolerance_is_not_home():
    joints = {"shoulder": 0.01, "elbow": 1.5}
    assert not judge.arm_home(joints, HOME, 0.02)


def test_missing_joint_is_not_home():
    joints = {"shoulder": 0.0}
    assert not judge.arm_home(joints, HOME, 0.02)


def test_extra_joint_is_ignored_when_checking_home():
    joints = {"shoulder": 0.0, "elbow": 1.2, "wrist": 3.0}
    assert judge.arm_home(joints, HOME, 0.02)
