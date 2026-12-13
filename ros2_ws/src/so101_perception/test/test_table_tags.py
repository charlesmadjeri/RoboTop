import numpy as np
import pytest
from cube_scene import pose_error
from tag_frames import TagFrame

from so101_perception.markers import REFERENCE_ID, TABLE_IDS
from so101_perception.table_tags import camera_pose_from_reference, detect_tags, side_error
from so101_perception.tag_layout import REFERENCE_XY

SEEDS = range(5)
POSE_TOLERANCE_M = 0.015
ANGLE_TOLERANCE_DEG = 1.5
SIDE_TOLERANCE_M = 0.004
FRAMES = {seed: TagFrame(seed) for seed in SEEDS}


@pytest.mark.parametrize("seed", SEEDS)
def test_reference_tag_gives_the_camera_pose_in_the_robot_frame(seed):
    frame = FRAMES[seed]
    pose = camera_pose_from_reference(detect_tags(frame.rgb)[REFERENCE_ID], frame.K)
    translation, angle = pose_error(pose, frame.robot_from_camera)
    assert translation < POSE_TOLERANCE_M and angle < ANGLE_TOLERANCE_DEG


@pytest.mark.parametrize("seed", SEEDS)
def test_table_tags_measure_their_known_size_once_the_camera_pose_is_known(seed):
    frame = FRAMES[seed]
    error = side_error(detect_tags(frame.rgb), frame.K, frame.robot_from_camera)
    assert error is not None and error < SIDE_TOLERANCE_M


def test_a_wrong_camera_pose_shows_in_the_side_error():
    frame = FRAMES[0]
    shifted = frame.robot_from_camera.copy()
    shifted[2, 3] += 0.2
    assert side_error(detect_tags(frame.rgb), frame.K, shifted) > 5 * SIDE_TOLERANCE_M


def test_the_reference_tag_alone_has_no_side_error():
    frame = FRAMES[0]
    only_reference = {REFERENCE_ID: detect_tags(frame.rgb)[REFERENCE_ID]}
    assert side_error(only_reference, frame.K, frame.robot_from_camera) is None


def test_an_image_without_tags_gives_none():
    assert detect_tags(np.full((480, 640, 3), 128, np.uint8)) == {}


def test_the_sim_places_the_reference_tag_where_the_layout_says():
    assert FRAMES[0].places["tag_0"] == pytest.approx(REFERENCE_XY)


def test_each_launch_spreads_the_three_table_tags_differently():
    layouts = [tuple(np.round(FRAMES[seed].places[f"tag_{i}"], 3)) for seed in SEEDS for i in TABLE_IDS]
    assert len(set(layouts)) == len(layouts)


@pytest.mark.parametrize("seed", SEEDS)
def test_table_tags_never_sit_on_the_cube_the_box_or_each_other(seed):
    places = FRAMES[seed].places
    tags = [places[f"tag_{i}"] for i in range(4)]
    for index, tag in enumerate(tags):
        assert np.linalg.norm(tag - places["pickup_object"]) > 0.09
        assert np.linalg.norm(tag - places["drop_box"]) > 0.09
        assert all(np.linalg.norm(tag - other) > 0.12 for other in tags[index + 1 :])


def test_most_table_tags_are_seen_over_many_launches():
    seen = sum(len(set(detect_tags(FRAMES[seed].rgb)) - {REFERENCE_ID}) for seed in SEEDS)
    assert seen >= 0.7 * 3 * len(SEEDS)
