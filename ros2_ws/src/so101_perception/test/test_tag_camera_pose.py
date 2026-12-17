import numpy as np
from cube_scene import pose_error
from tag_frames import TagFrame

from so101_perception.table_tags import detect_tags
from so101_perception.tag_camera_pose import TagCameraPose, blend

FRAME = TagFrame(0)
BLANK = np.full(FRAME.rgb.shape, 128, np.uint8)


def test_no_pose_before_the_reference_tag_is_seen():
    follower = TagCameraPose()
    follower.observe(BLANK, FRAME.K)
    assert follower() is None and follower.tags == {} and follower.side_error is None


def test_the_reference_tag_gives_the_pose_and_the_side_error_of_the_other_tags():
    follower = TagCameraPose()
    follower.observe(FRAME.rgb, FRAME.K)
    translation, angle = pose_error(follower(), FRAME.robot_from_camera)
    assert translation < 0.015 and angle < 1.5
    assert follower.side_error is not None and follower.side_error < 0.004


def test_the_last_pose_is_kept_while_the_reference_tag_is_hidden():
    follower = TagCameraPose()
    follower.observe(FRAME.rgb, FRAME.K)
    pose = follower().copy()
    follower.observe(BLANK, FRAME.K)
    assert np.array_equal(follower(), pose)


def test_a_new_reading_moves_the_pose_by_the_smoothing_weight():
    old, new = np.eye(4), np.eye(4)
    new[:3, 3] = [1.0, 0.0, 0.0]
    assert np.allclose(blend(old, new, 0.3)[:3, 3], [0.3, 0.0, 0.0])


def test_a_blended_rotation_stays_a_rotation():
    turned = np.eye(4)
    turned[:2, :2] = [[0.0, -1.0], [1.0, 0.0]]
    mixed = blend(np.eye(4), turned, 0.5)[:3, :3]
    assert np.allclose(mixed @ mixed.T, np.eye(3)) and np.isclose(np.linalg.det(mixed), 1.0)


def test_a_tag_that_drops_out_of_a_frame_stays_in_the_overlay_for_a_while():
    follower = TagCameraPose(hold_frames=2)
    follower.observe(FRAME.rgb, FRAME.K)
    seen = set(follower.tags)
    follower.observe(BLANK, FRAME.K)
    follower.observe(BLANK, FRAME.K)
    assert set(follower.tags) == seen
    follower.observe(BLANK, FRAME.K)
    assert follower.tags == {}


def test_a_held_tag_is_replaced_by_its_new_reading():
    follower = TagCameraPose()
    follower.observe(FRAME.rgb, FRAME.K)
    follower.tags[0] = follower.tags[0] + 50.0
    follower.observe(FRAME.rgb, FRAME.K)
    assert np.allclose(follower.tags[0], detect_tags(FRAME.rgb)[0])
